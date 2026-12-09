"""Read-only adapters for source preparation mpu_causal_v1.

Training remains the responsibility of the experiment entry points. Historical
loaders and experiment commands continue to consume their original inputs.
"""

import json
from bisect import bisect_left
from pathlib import Path

import numpy as np
import pandas as pd

from src.data import mpu_causal_v1 as causal

from .category_targets import first_app_group, observed_segments, package_group
from .dataset_v1 import V1_FEATURES, sha256_file
from .features import prepare_features
from .personalization_data import DAILY_MINIMUM, HISTORIES, TEST_DAYS

ROLES = ("training", "validation", "test")


def frozen_memberships(v1_details, category_manifest):
    left = json.loads(Path(v1_details).read_text())["splits"]
    right = json.loads(Path(category_manifest).read_text())
    if left != right or [fold["fold"] for fold in left] != [1, 2, 3]:
        raise ValueError("historical membership records disagree")
    roster = set().union(*(set(left[0][role]) for role in ROLES))
    held_out = []
    for fold in left:
        ids = [set(fold[role]) for role in ROLES]
        if ([len(fold[role]) for role in ROLES] != [176, 44, 110]
                or [len(group) for group in ids] != [176, 44, 110]
                or set().union(*ids) != roster or len(roster) != 330):
            raise ValueError("frozen participant roles are incomplete or overlap")
        held_out.extend(fold["test"])
    if len(set(held_out)) != 330:
        raise ValueError("participants must occur in exactly one outer test fold")
    return left


def validate_windows(frame):
    grid = frame.w_start_ms
    groups = frame.groupby("uuid", sort=False)
    if (frame.empty or grid.mod(causal.WINDOW).ne(0).any()
            or frame.duplicated(["uuid", "w_start_ms"]).any()
            or groups.w_start_ms.diff().dropna().ne(causal.WINDOW).any()):
        raise ValueError("invalid physical grid")
    adj = frame.valid & groups.valid.shift(-1, fill_value=False)
    if (not adj.equals(frame.adjacent_valid)
            or not (adj & frame.target_within_archive).equals(frame.target_ok)
            or not frame.target_start_ms.eq(grid + causal.WINDOW).all()
            or not frame.target_end_ms.eq(grid + 2 * causal.WINDOW).all()):
        raise ValueError("invalid window coverage or target boundaries")
    day, hour, dow = causal.day_hour(grid, frame.local_offset_h)
    if not (frame.local_day.eq(day) & frame.hour.eq(hour) & frame.dow.eq(dow)).all():
        raise ValueError("the calendar projection disagrees with the physical grid")
    end_day, _, _ = causal.day_hour(grid + causal.WINDOW, frame.prediction_offset_h)
    if not frame.prediction_local_day.eq(end_day).all():
        raise ValueError("invalid participant-day accounting")
    if tuple(spec.name for spec in V1_FEATURES) != causal.FEATURES:
        raise ValueError("historical seven-input contract disagrees")
    prepare_features(frame, V1_FEATURES)
    for kind in causal.KINDS:
        for label, target in (("lab", "y_next"), ("cert", "y_cert")):
            expected = groups[f"{label}_{kind}"].shift(-1).where(frame.target_ok).astype("Int8")
            if not expected.equals(frame[f"{target}_{kind}"].astype("Int8")):
                raise ValueError(f"target alignment mismatch: {target}_{kind}")
        unclear = frame[f"y_uncertain_{kind}"]
        if not unclear.eq(frame.target_ok & frame[f"y_cert_{kind}"].isna()).all():
            raise ValueError(f"uncertainty mismatch: {kind}")
        evidence = frame[f"evidence_{kind}_ms"]
        if ((evidence.notna() & ~frame.target_ok).any()
                or (evidence.notna() & evidence.lt(frame.target_end_ms)).any()):
            raise ValueError(f"invalid evidence time: {kind}")
    return frame


def load_dataset(root):
    root = Path(root)
    manifest = json.loads((root / "manifest.json").read_text())
    if manifest["version"] != causal.VERSION:
        raise ValueError("unexpected preprocessing version")
    for name, digest in manifest["outputs"].items():
        if sha256_file(root / name) != digest:
            raise ValueError(f"invalid dataset checksum: {name}")
    dtype = {f"{prefix}_{k}": "Int8" for prefix in ("cert", "y_next", "y_cert") for k in causal.KINDS}
    dtype.update({f"evidence_{k}_ms": "Int64" for k in causal.KINDS})
    dtype.update(first_off_ms="Int64", first_known_app_ms="Int64")
    dtype.update(calendar_offset_age_ms="Int64", prediction_calendar_offset_age_ms="Int64")
    windows = validate_windows(pd.read_csv(root / "windows.csv.gz", dtype=dtype))
    folds = json.loads((root / "fold_memberships.json").read_text())
    return windows, folds, manifest


def model_rows(windows, membership, role, *, policy):
    """Explicit target policy, with physical keys and prediction-local day intact."""
    if role not in ROLES or policy not in {"operational", "certified"}:
        raise ValueError("a known role and explicit label policy are required")
    rows = windows.loc[windows.uuid.isin(membership[role]) & windows.target_ok].copy()
    target = "y_cert_any" if policy == "certified" else "y_next_any"
    if policy == "certified":
        rows = rows.loc[rows[target].notna()]
    rows["y"] = rows[target].astype(int)
    rows["participant_id"] = rows.uuid
    return rows


def participant_days(rows):
    return len(rows[["uuid", "prediction_local_day"]].drop_duplicates())


def comparison_rows(windows, category, membership, role, *, policy):
    """Both target definitions receive the exact same rows and feature matrix."""
    base = model_rows(windows, membership, role, policy=policy)
    target = "y_cert_any" if policy == "certified" else "y_next_any"
    keys = ["uuid", "w_start_ms", "target_start_ms", "target_end_ms"]
    base = base.merge(category[keys + [target]].rename(columns={target: "y_category"}),
                      on=keys, how="left", validate="one_to_one", indicator=True)
    if not base.pop("_merge").eq("both").all():
        raise ValueError("category and base do not share the same physical keys")
    if policy == "certified":
        base = base.loc[base.y_category.notna()].copy()
    if base.y_category.isna().any():
        raise ValueError("the alternate target is missing on an operational pair")
    base["y_category"] = base.y_category.astype(int)
    return base


def local_day_edges(windows, *, calendar_policy):
    """A day is usable as a boundary only at an observed local-date transition."""
    statuses = {"confirmed": {"confirmed"}, "retained": {"confirmed", "revalidating"}}
    day = windows.local_day.to_numpy()
    if calendar_policy == "carry":
        clear = windows.calendar_policy_status.isin({"confirmed", "carried", "same_candidate"}).to_numpy()
    else:
        clear = windows.clock_status.isin(statuses[calendar_policy]).to_numpy()
    grid = windows.w_start_ms.to_numpy()
    # Use only the state recorded right before midnight. Quality occurring
    # inside the following half hour cannot decide whether this edge existed.
    edge = np.r_[False, np.diff(day) == 1] & clear
    edge &= (grid + windows.local_offset_h.to_numpy() * causal.HOUR) % causal.DAY == 0
    if calendar_policy == "carry":
        # Preserve the boundary already observable on that date if a later
        # clock regime makes the same midnight appear again.
        edges = {}
        for date, stamp in zip(day[edge], grid[edge]):
            edges.setdefault(date, stamp)
        return edges
    repeated = pd.Series(day[edge]).duplicated(keep=False).to_numpy()
    return dict(zip(day[edge][~repeated], grid[edge][~repeated]))


def personalization_band(rows, start_ms, finish_ms, *, policy, state_ready_ms, archive=False):
    """Filter a physical band using a caller-verified causal state warm-up.

    The input rows already carry the common producer's open-session features.
    No legacy terminal-oturum patch is applied here. Missing evidence is pending.
    """
    if start_ms >= finish_ms or state_ready_ms < start_ms:
        raise ValueError("invalid personalization band")
    name = {"operational": "y_next_any", "certified": "y_cert_any"}[policy]
    known = rows.evidence_any_ms
    available = known.le(finish_ms) if archive else known.lt(finish_ms)
    keep = (rows.w_start_ms.ge(start_ms) & rows.w_start_ms.gt(state_ready_ms)
            & rows.target_end_ms.le(finish_ms) & rows.target_ok & available.fillna(False)
            & rows[name].notna())
    return rows.loc[keep].copy().assign(band_start_ms=start_ms, band_finish_ms=finish_ms,
                                       state_ready_ms=state_ready_ms)


def observed_band(windows, sessions, start, end, *, policy, archive=False):
    within = windows.w_start_ms.ge(start) & windows.w_start_ms.lt(end)
    off = windows.loc[within, "first_off_ms"].min()
    app = windows.loc[within, "first_known_app_ms"].min()
    if pd.isna(off) or pd.isna(app):
        return windows.iloc[0:0].copy()
    next_end = sessions.loc[sessions.start.gt(off) & sessions.reason.eq("off"), "available_at"].min()
    if pd.isna(next_end):
        return windows.iloc[0:0].copy()
    return personalization_band(windows, start, end, policy=policy,
                                state_ready_ms=int(max(next_end, app)), archive=archive)


def personalization_archive(windows, sessions, last):
    """Development participant pool with synchronized state and mature labels."""
    first = int(windows.local_day.iloc[0]) + 1
    start = local_day_edges(windows, calendar_policy="carry").get(first)
    if start is None or start >= last:
        return windows.iloc[0:0].copy()
    return observed_band(windows, sessions, start, last, policy="certified", archive=True)


def personalization_bands(windows, sessions, *, policy, calendar_policy):
    """Map the established 14 + 7 protocol onto verified local-day boundaries."""
    edges = local_day_edges(windows, calendar_policy=calendar_policy)
    first = int(windows.local_day.iloc[0]) + 1
    fit = first + max(HISTORIES)
    finish = fit + TEST_DAYS
    dates = range(first, finish + 1)
    if (not all(day in edges for day in dates)
            or any(edges[day] >= edges[day + 1] for day in range(first, finish))):
        return None, "missing_clear_day_edge"
    coverage = windows.loc[windows.valid].groupby("local_day").size()
    if not coverage.reindex(range(first, finish), fill_value=0).ge(DAILY_MINIMUM).all():
        return None, "daily_coverage"

    test = observed_band(windows, sessions, edges[fit], edges[finish], policy=policy)
    if set(test.prediction_local_day) != set(range(fit, finish)):
        return None, "test_day_not_covered"
    histories = {n: observed_band(windows, sessions, edges[fit - n], edges[fit], policy=policy)
                 for n in HISTORIES}
    keys = [set(history.w_start_ms) for history in histories.values()]
    if any(not a <= b for a, b in zip(keys, keys[1:])):
        raise ValueError("physical history bands are not nested")
    return (histories, test), None


def category_labels(archive, windows, sessions, mapping):
    """Use the existing Category_v2 attribution logic on versioned intervals."""
    grid = windows.w_start_ms.to_numpy()
    starts = set(s.start for s in sessions)
    markers = []
    for marker in archive.markers:
        if marker.screen is not None:
            # A start marker provides an initial reset, but a single bundled
            # known App at that start can be used as the opening package.
            if marker.time not in starts or marker.screen != "Unlocked":
                markers.append((marker.time / 1000, "Screen", None))
        markers.extend((marker.time / 1000, "App", package or None)
                       for package in marker.packages)
    stamps = [row[0] for row in markers]
    gaps = [(int(t) / 1000, int(t + causal.WINDOW) / 1000) for t in grid[~windows.valid]]
    excluded = {item["category"] for item in mapping.values()
                if item["proposed_scope"] == "candidate"}

    def transform(session, stop):
        begin = session.start / 1000
        end = stop / 1000
        segment = list(observed_segments(markers[bisect_left(stamps, begin):bisect_left(stamps, end)],
                                         begin, end, gaps))
        group = first_app_group(segment, begin, mapping)
        cursor = session.start
        kept = []
        for a, b, kind, package in segment:
            if package_group(kind, package, mapping) in excluded:
                kept.append((cursor, round(a * 1000)))
                cursor = round(b * 1000)
        kept.append((cursor, stop))
        # Category gap attribution may depend on heartbeat anywhere in the
        # intersecting window. First-app search can also extend past a start's
        # window boundary while it is deciding the rapid component.
        search_end = min(stop, session.start + 10_000)
        quality_end = ((search_end + causal.WINDOW - 1) // causal.WINDOW) * causal.WINDOW
        duration_quality_end = ((stop + causal.WINDOW - 1) // causal.WINDOW) * causal.WINDOW
        return kept, group not in excluded, quality_end, duration_quality_end

    conflicts = [marker.time for marker in archive.markers if marker.screen == "conflict"]
    return causal.target_windows(grid, windows.hour.to_numpy(), windows.clock_uncertain.to_numpy(),
                                 sessions, conflicts, transform)


def category_frame(windows, labels):
    columns = ["uuid", "w_start_ms", "target_start_ms", "target_end_ms", "target_ok"]
    result = windows[columns].copy()
    causal.attach_targets(result, labels)
    return result
