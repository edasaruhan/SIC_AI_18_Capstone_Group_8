"""Build auditable V1 personalization splits from the unchanged event archive."""

from collections import Counter
from dataclasses import dataclass
from pathlib import Path
import hashlib
import json

import numpy as np
import pandas as pd

from src.data.mpu_pipeline import DEFAULTS, LABEL_COLS, NON_APP_PREFIX, TARGET_COLS, WIN_S, sessions, windows

from .audit_app_categories import load_raw_participants
from .category_targets import read_raw, terminal_unlock, window_overlaps
from .dataset_v1 import V1_FEATURES, load_v1, sha256_file
from .threshold_exploration import participant_splits

HISTORIES = (1, 3, 7, 14)
DAY = 86_400
TEST_DAYS = 7
DAILY_MINIMUM = 24
PERSONAL_MINIMUM = 12
SESSION_LIMIT = DEFAULTS["max_session_h"] * 3600
FEATURES = [feature.name for feature in V1_FEATURES]
TARGET = "y_next_any"
HORIZONS = ["long_evidence_s", "night_evidence_s", "rapid_evidence_s"]
KEYS = ["uuid", "w_start_s"]
ROLES = ("training", "validation", "test")
DATASET = Path("data/processed/dataset_v1")
PIPELINE = Path("src/data/mpu_pipeline.py")
RAW = Path("src/data/mobile_phone_use")
V1_REPORT = Path("reports/model_refinement_dataset_v1/results.json")
V1_LOCAL = Path("data/processed/model_refinement_dataset_v1")
PAPER_LOCAL = Path("data/processed/paper_experiments/target_definition")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_json(path):
    return json.loads(path.read_text())


@dataclass
class Participant:
    archive: pd.DataFrame
    history: dict
    test: pd.DataFrame
    exclusions: dict
    row_audit: dict
    reason: str | None


@dataclass
class ExperimentData:
    participants: dict
    memberships: dict
    settings: dict
    sources: dict
    timing: dict

    def general_pool(self, fold):
        ids = self.memberships[fold]["training"]
        return pd.concat([self.participants[uid].archive for uid in ids], ignore_index=True)

    def eligible(self, fold, role):
        return {uid: self.participants[uid] for uid in self.memberships[fold][role]
                if self.participants[uid].reason is None}


def causal_features(table, open_start):
    """Project the still-open screen interval onto each input, without closing it."""
    features = table[FEATURES].copy()
    if open_start is None:
        return features
    start = table.w_start_s.to_numpy()
    overlap = np.maximum(0, np.minimum(start + WIN_S, open_start + SESSION_LIMIT)
                         - np.maximum(start, open_start))
    features["screen_s"] += overlap
    features["longest_run_s"] = np.maximum(features.longest_run_s, overlap)
    features["sessions_started"] += (start <= open_start) & (open_start < start + WIN_S)
    return features


def add_horizons(table, closed, open_start):
    """Attach dependency timestamps to the next-window labels on the full grid.

    The nominal target end is tracked independently so it can equal the fit
    boundary. A dependency event at the boundary is excluded in live splits.
    """
    grid = table.w_start_s.to_numpy()
    size = len(grid)
    duration = np.full(size, -np.inf)
    rapid = duration.copy()
    intervals = list(zip(closed.start_s, closed.end_s))
    if open_start is not None:
        intervals.append((open_start, np.inf))
    for start, end in intervals:
        index = int((start - grid[0]) // WIN_S)
        if 0 <= index < size:
            rapid[index] = max(rapid[index], end)
        expires = min(end, start + SESSION_LIMIT)
        for index, _ in window_overlaps(start, expires, grid[0], size):
            duration[index] = max(duration[index], expires)
    night = np.where(table.is_night, duration, -np.inf)
    evidence = pd.DataFrame(dict(zip(HORIZONS, (duration, night, rapid))))
    next_evidence = evidence.shift(-1, fill_value=np.inf)
    return table.assign(**next_evidence, target_start_s=grid + WIN_S, target_end_s=grid + 2 * WIN_S)


def sync_time(events, closed, band_start):
    """After the first Off, wait for a fully observed next session and an App marker."""
    screen_off = events.sensor_id.eq("Screen") & events.Screen_Value.eq("Off")
    off = events.loc[screen_off & events.ts_s.ge(band_start), "ts_s"]
    if off.empty:
        return np.inf
    end = closed.loc[closed.start_s.gt(off.iloc[0]), "end_s"]
    app = events.sensor_id.eq("App") & ~events.App_Value.astype(str).str.startswith(NON_APP_PREFIX)
    markers = events.loc[app & events.ts_s.ge(band_start), "ts_s"]
    return np.inf if end.empty or markers.empty else max(end.iloc[0], markers.iloc[0])


def certified_band(table, events, closed, start, finish, *, archive=False):
    """Return rows and an audit of disjoint exclusion reasons for this band."""
    within = table.w_start_s.ge(start) & table.w_start_s.lt(finish)
    in_bounds = within & table.target_end_s.le(finish)
    valid = in_bounds & table.target_ok
    latest = table[HORIZONS].max(axis=1)
    in_time = latest.le(finish) if archive else latest.lt(finish)
    known = valid & in_time
    synchronized = table.w_start_s.gt(sync_time(events, closed, start))
    kept = known & synchronized
    counts = {
        "boundary": int((within & ~in_bounds).sum()),
        "missing_heartbeat_pair": int((in_bounds & ~table.target_ok).sum()),
        "unclosed_start": int((valid & np.isposinf(latest)).sum()),
        "late_evidence": int((valid & ~in_time & ~np.isposinf(latest)).sum()),
        "feature_state": int((known & ~synchronized).sum()),
        "kept": int(kept.sum()),
    }
    rows = table.loc[kept].copy().assign(band_start_s=start, information_cutoff_s=finish)
    for col in HORIZONS:
        rows[col] = np.maximum(rows[col], rows.target_end_s)
    reason = np.select(
        [~in_bounds, ~table.target_ok, np.isposinf(latest), ~in_time, ~synchronized],
        ["boundary", "missing_heartbeat_pair", "unclosed_start", "late_evidence", "feature_state"],
        default="kept",
    )
    audit = table.loc[within, ["uuid", "w_start_s", "target_start_s", "target_end_s", *HORIZONS]].copy()
    for col in HORIZONS:
        audit[col] = np.maximum(audit[col], audit.target_end_s)
    audit = audit.assign(band_start_s=start, information_cutoff_s=finish, reason=reason[within])
    return rows, counts, audit


def verify_band(events, rows, start, finish, *, archive=False):
    """Replay an independent V1 reconstruction on the band's event prefix."""
    if rows.empty:
        return
    available = events.ts_s.le(finish) if archive else events.ts_s.lt(finish)
    prefix = events.loc[events.ts_s.ge(start) & available]
    replay = windows(prefix, sessions(prefix), DEFAULTS, t_end=finish)
    features = causal_features(replay, terminal_unlock(prefix)).set_axis(replay.w_start_s)
    stamps = rows.w_start_s
    np.testing.assert_allclose(features.loc[stamps], rows[FEATURES], rtol=0, atol=1e-6)
    observed = replay.set_index("w_start_s").loc[stamps]
    require(observed.target_ok.all(), "Replay lost a certified adjacent pair")
    np.testing.assert_array_equal(observed[TARGET_COLS], rows[TARGET_COLS])


def prepare_participant(uid, events, source=None):
    closed = sessions(events)
    terminal = terminal_unlock(events)
    original = windows(events, closed, DEFAULTS)
    if source is not None:
        columns = ["w_start_s", "valid", "target_ok", *FEATURES, *LABEL_COLS, *TARGET_COLS]
        np.testing.assert_allclose(original[columns].to_numpy(dtype=float),
                                   source[columns].to_numpy(dtype=float), rtol=0, atol=1e-6)
    table = add_horizons(original, closed, terminal)
    table[FEATURES] = causal_features(table, terminal)
    table.insert(0, "uuid", uid)
    first = int(events.ts_s.iloc[0] // DAY + 1) * DAY
    last = float(events.ts_s.iloc[-1])
    fit = first + max(HISTORIES) * DAY
    finish = fit + TEST_DAYS * DAY
    archive, excluded, archive_audit = certified_band(table, events, closed, first, last, archive=True)
    verify_band(events, archive, first, last, archive=True)
    audit = {"archive": excluded}
    empty = table.iloc[:0]
    participant = Participant(archive, {}, empty, audit, {"archive": archive_audit}, None)
    coverage = original.loc[original.valid].groupby(original.w_start_s // DAY).size()
    history_days = range(first // DAY, fit // DAY)
    test_days = range(fit // DAY, finish // DAY)
    if last < finish:
        participant.reason = "insufficient_span"
    elif not coverage.reindex(history_days, fill_value=0).ge(DAILY_MINIMUM).all():
        participant.reason = "history_coverage"
    elif not coverage.reindex(test_days, fill_value=0).ge(DAILY_MINIMUM).all():
        participant.reason = "test_coverage"
    else:
        test, audit["test"], participant.row_audit["test"] = certified_band(table, events, closed, fit, finish)
        prediction_dates = (test.target_start_s // DAY).nunique()
        if prediction_dates != TEST_DAYS:
            participant.reason = "test_pair_day"
        else:
            participant.test = test
            verify_band(events, test, fit, finish)
            earlier = None
            for days in HISTORIES:
                start = fit - days * DAY
                key = f"history_{days}"
                history, audit[key], participant.row_audit[key] = certified_band(table, events, closed, start, fit)
                verify_band(events, history, start, fit)
                if earlier is not None:
                    require(set(earlier.w_start_s) <= set(history.w_start_s), "History is not nested")
                earlier = history
                participant.history[days] = history
    return participant, table, terminal


def model_availability(history):
    if history.empty:
        return "no_samples", "no_samples"
    if len(history) < PERSONAL_MINIMUM:
        return "too_few_samples", "too_few_samples"
    return (None if history[TARGET].nunique() == 2 else "single_class"), None


def verify_memberships(selected, stored):
    rebuilt = {}
    seen = Counter()
    require(len(stored) == 3, "Expected three frozen outer folds")
    for (fold, *indices), saved in zip(participant_splits(selected), stored, strict=True):
        roles = {role: sorted(selected.iloc[idx].uuid.unique()) for role, idx in zip(ROLES, indices)}
        require(saved == {"fold": fold, **roles}, "Frozen fold memberships disagree")
        require([len(roles[role]) for role in ROLES] == [176, 44, 110], "Unexpected role size")
        require(len(set().union(*map(set, roles.values()))) == 330, "Overlapping participants")
        seen.update(roles["test"])
        rebuilt[fold] = roles
    require(len(seen) == 330 and set(seen.values()) == {1}, "Outer test membership is not unique")
    return rebuilt


def load_experiment():
    table, coverage, manifest = load_v1(DATASET, PIPELINE)
    report = read_json(V1_REPORT)
    require(report["data_manifest"] == manifest and report["coverage"] == coverage,
            "Original V1 manifest or coverage differs")
    split_path = V1_LOCAL / "local_details.json"
    details = read_json(split_path)
    paper_folds = PAPER_LOCAL / "category_v2_xgboost/fold_memberships.json"
    require(details["splits"] == read_json(paper_folds), "Prior experiment memberships differ")
    memberships = verify_memberships(table, details["splits"])

    overrides = {}
    artifacts = {}
    for fold in memberships:
        path = Path("models/refinement_dataset_v1") / f"fold_{fold}/xgboost.json"
        meta = read_json(path)
        search, = [row for row in details["searches"] if row["fold"] == fold and row["model"] == "XGBoost"]
        chosen = max(search["candidates"], key=lambda row: (row["validation_metrics"]["f1"], -row["candidate"]))
        require(meta["overrides"] == chosen["parameters"] and meta["decision_threshold"] == chosen["threshold"]
                and meta["features"] == FEATURES and meta["target"] == TARGET, "V1 model provenance differs")
        overrides[fold] = meta["overrides"]
        artifacts[str(path)] = sha256_file(path)
        artifacts[str(path.with_suffix(".joblib"))] = sha256_file(path.with_suffix(".joblib"))

    info, paths = load_raw_participants(RAW)
    grids = pd.read_csv(DATASET / "windows.csv.gz").groupby("uuid", sort=True)
    selected = set(table.uuid)
    participants, timing = {}, Counter()
    raw_digest = hashlib.sha256()
    for path in paths:
        uid = path.stem
        if uid not in selected:
            continue
        raw_digest.update(f"{path.name}\t{sha256_file(path)}\n".encode())
        events = read_raw(path, info.loc[uid])
        participants[uid], grid, terminal = prepare_participant(uid, events, grids.get_group(uid))
        timing["full_grid"] += len(grid)
        timing["target_rows"] += int(grid.target_ok.sum())
        timing["terminal_users"] += terminal is not None
        valid = grid.loc[grid.target_ok]
        for name in ("duration", "rapid"):
            evidence = valid[HORIZONS[0 if name == "duration" else 2]]
            delay = evidence - valid.target_end_s
            timing[f"{name}_late_finite"] += int((np.isfinite(delay) & delay.gt(0)).sum())
            timing[f"{name}_max_delay_s"] = max(timing[f"{name}_max_delay_s"],
                                               float(delay.where(np.isfinite(delay), 0).max()))
        timing["rapid_unclosed"] += int(np.isposinf(valid.rapid_evidence_s).sum())
        if terminal is not None:
            timing["terminal_target_overlaps"] += int((valid.target_start_s.lt(terminal + SESSION_LIMIT)
                                                       & valid.target_end_s.gt(terminal)).sum())
    hashes = {str(path): sha256_file(path) for path in (split_path, paper_folds, V1_REPORT, RAW / "pinfo.csv")}
    prior = read_json(PAPER_LOCAL / "labels_category_v2/summary.json")
    require(raw_digest.hexdigest() == prior["raw_cohort_sha256"], "Raw cohort differs from archived digest")
    return ExperimentData(participants, memberships, overrides,
                          {"v1": manifest, "files": hashes | artifacts, "raw": raw_digest.hexdigest(),
                           "fixed_xgboost": report["fixed_parameters"]["XGBoost"]}, dict(timing))
