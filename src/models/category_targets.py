"""Build target-only category annotations on the frozen V1 grid."""

import argparse
from bisect import bisect_left
from collections import Counter, defaultdict
import hashlib
from itertools import groupby, product
import json
from pathlib import Path
import platform

import numpy as np
import pandas as pd

from src.data.mpu_pipeline import DEFAULTS, HEARTBEAT, WIN_S, load_events, sessions, windows as original_windows
from .audit_app_categories import PAPER, VERIFIED, load_mapping, load_raw_participants, raw_value_kind
from .dataset_v1 import LABEL_KINDS, V1_FEATURES, load_v1, sha256_file
from .threshold_exploration import participant_splits


FIRST_APP_S = 10
REPLAY_SEED = 42
COMPONENTS = tuple(LABEL_KINDS)
BASE_COLUMNS = [f"y_next_{kind}" for kind in COMPONENTS]
ALT_COLUMNS = [f"y_next_{kind}_category_v2" for kind in COMPONENTS]
KEYS = ["uuid", "w_start_s"]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def observed_segments(markers, start, end, gaps):
    """Assign only forward within a session, and forget the state at a V1 gap."""
    cursor, state, package = start, "before_app", None
    for stamp, observations in groupby(markers, key=lambda row: row[0]):
        if stamp > cursor:
            yield from clip_at_gap(cursor, stamp, state, package, gaps)
        observations = list(observations)
        if any(sensor == "Screen" for _, sensor, _ in observations):
            state, package = "screen_reset", None
        else:
            values = {None if pd.isna(value) else value for _, _, value in observations}
            if len(values) != 1:
                state, package = "conflicting_app", None
            else:
                value = values.pop()
                state = "system_prefix" if value == "com.android.keyguard" else raw_value_kind(value)
                package = value if state == "package" else None
        cursor = stamp
    if end > cursor:
        yield from clip_at_gap(cursor, end, state, package, gaps)


def clip_at_gap(start, end, kind, package, gaps):
    index = bisect_left(gaps, (start,))
    if index and gaps[index - 1][1] > start:
        yield start, end, "v1_gap", None
    elif index < len(gaps) and gaps[index][0] < end:
        cutoff = gaps[index][0]
        if cutoff > start:
            yield start, cutoff, kind, package
        yield cutoff, end, "v1_gap", None
    else:
        yield start, end, kind, package


def package_group(kind, package, mapping):
    if kind != "package":
        return kind
    row = mapping.get(package)
    if not row or row["verification_status"] not in VERIFIED:
        return "unverified_package"
    if row["proposed_scope"] == "candidate":
        return row["category"]
    return "verified_retained"


def first_app_group(segments, start, mapping):
    for begin, _, kind, package in segments:
        if begin - start > FIRST_APP_S:
            break
        if kind in {"v1_gap", "screen_reset", "conflicting_app"}:
            return kind
        if package is not None:
            return package_group(kind, package, mapping)
    return "no_early_app"


def window_overlaps(start, end, grid_start, size):
    if end <= start:
        return
    i = max(0, int((start - grid_start) // WIN_S))
    while i < size and grid_start + i * WIN_S < end:
        window_start = grid_start + i * WIN_S
        overlap = min(end, window_start + WIN_S) - max(start, window_start)
        if overlap > 0:
            yield i, overlap
        i += 1


def terminal_unlock(events):
    screen = events.loc[events.sensor_id.eq("Screen"), ["ts_s", "Screen_Value"]]
    off = screen.index[screen.Screen_Value.eq("Off")]
    unlocks = screen.loc[screen.Screen_Value.eq("Unlocked"), "ts_s"]
    if len(off):
        unlocks = unlocks.loc[unlocks.index > off[-1]]
    return None if unlocks.empty else float(unlocks.iloc[0])


def calculate_labels(events, closed, grid, valid, mapping):
    """Rebuild three V1 rules, with optional subtraction of verified intervals."""
    start_grid, n = grid[0], len(grid)
    marker_mask = events.sensor_id.eq("App") | (
        events.sensor_id.eq("Screen") & events.Screen_Value.isin(("On", "Unlocked"))
    )
    markers = list(events.loc[marker_mask, ["ts_s", "sensor_id", "App_Value"]].itertuples(index=False, name=None))
    stamps = [row[0] for row in markers]
    gaps = [(float(t), float(t + WIN_S)) for t in grid[~valid]]
    excluded = {r["category"] for r in mapping.values() if r["proposed_scope"] == "candidate"}
    duration_groups = defaultdict(lambda: np.zeros(n))
    start_groups = defaultdict(lambda: np.zeros(n, dtype=np.int64))
    remaining_screen = np.zeros(n)
    long = np.zeros(n, dtype=bool)
    starts = np.zeros(n, dtype=np.int64)
    duration_until = (grid + WIN_S).astype(float)
    rapid_until = duration_until.copy()
    max_session_s = DEFAULTS["max_session_h"] * 3600

    for start, end, good in closed[["start_s", "end_s", "valid"]].itertuples(index=False, name=None):
        if end < start:
            continue
        left, right = bisect_left(stamps, start), bisect_left(stamps, end)
        inside = (r for r in markers[left:right] if r[0] > start or r[1] == "App")
        segments = list(observed_segments(inside, start, end, gaps))
        i = int((start - start_grid) // WIN_S)
        if 0 <= i < n:
            group = first_app_group(segments, start, mapping)
            start_groups[group][i] += 1
            starts[i] += group not in excluded
            # V1 counts starts of closed sessions even when duration exceeds 3 h.
            search_until = min(end, start + FIRST_APP_S)
            quality_until = np.ceil(search_until / WIN_S) * WIN_S
            rapid_until[i] = max(rapid_until[i], end, quality_until)

        # A duration label depends on closure or expiry of V1's 3 h envelope.
        known_end = min(end, start + max_session_s)
        quality_until = np.ceil(known_end / WIN_S) * WIN_S if good else known_end
        for j, _ in window_overlaps(start, known_end, start_grid, n):
            duration_until[j] = max(duration_until[j], quality_until)
        if not good:
            continue

        cursor = start
        for begin, finish, kind, package in segments:
            group = package_group(kind, package, mapping)
            for j, seconds in window_overlaps(begin, finish, start_grid, n):
                duration_groups[group][j] += seconds
            if group in excluded:
                add_remaining(cursor, begin, start_grid, remaining_screen, long)
                cursor = finish
        add_remaining(cursor, end, start_grid, remaining_screen, long)

    hours = (grid % 86400) // 3600
    night = (hours >= DEFAULTS["night_start"]) & (hours < DEFAULTS["night_end"])
    night &= remaining_screen >= DEFAULTS["night_min"] * 60
    rapid = starts >= DEFAULTS["rapid_n"]
    labels = np.column_stack((long, night, rapid, long | night | rapid))
    return labels, duration_groups, start_groups, duration_until, rapid_until


def add_remaining(start, end, grid_start, screen, long):
    prolonged = end - start >= DEFAULTS["long_min"] * 60
    for i, seconds in window_overlaps(start, end, grid_start, len(screen)):
        screen[i] += seconds
        long[i] |= prolonged


def next_labels(labels, valid):
    """Shift on the complete participant grid before restricting usable rows."""
    selected = valid & np.r_[valid[1:], False]
    return selected, labels[np.flatnonzero(selected) + 1]


def read_raw(path, info):
    tz = info.timezone if pd.notna(info.timezone) else 1
    a, b = (pd.to_datetime(info[k], errors="coerce") for k in ("start_date", "last_active"))
    epoch = pd.Timestamp("1970-01-01")
    lo = hi = None
    if pd.notna(a) and pd.notna(b):
        lo = (a - epoch).total_seconds() - 2 * 86400
        hi = (b - epoch).total_seconds() + 2 * 86400
    return load_events(path, tz, lo, hi)[0]


def transition(a, b):
    n00, n01, n10, n11 = map(int, np.bincount(2 * a.astype(int) + b.astype(int), minlength=4))
    n = len(a)
    return {"rows": n, "0_to_0": n00, "0_to_1": n01, "1_to_0": n10, "1_to_1": n11,
            "original_positive": n10 + n11, "original_negative": n00 + n01,
            "alternative_positive": n01 + n11, "alternative_negative": n00 + n10,
            "original_rate": (n10 + n11) / n, "alternative_rate": (n01 + n11) / n,
            "changed_rate": (n01 + n10) / n}


def compare_rows(source, generated, folds):
    enriched = source.merge(generated, on=KEYS, how="left", validate="one_to_one", sort=False)
    require(len(generated) == len(source) and not enriched[ALT_COLUMNS].isna().any().any(),
            "Output must match all frozen V1 keys and have no missing target")
    feature_names = [s.name for s in V1_FEATURES]
    pd.testing.assert_frame_equal(enriched[KEYS + feature_names], source[KEYS + feature_names])
    a, b = (enriched[cols].to_numpy(dtype=np.int8) for cols in (BASE_COLUMNS, ALT_COLUMNS))
    require(np.isin(b, [0, 1]).all() and not (b > a).any(), "Nonbinary target or unexpected 0-to-1")
    np.testing.assert_array_equal(b[:, :3].any(axis=1), b[:, 3])

    def summarize(left, right):
        return {k: transition(left[:, i], right[:, i]) for i, k in enumerate(COMPONENTS)}

    summary = summarize(a, b)
    memberships = enriched.uuid.map(folds).to_numpy()
    by_fold = {str(fold): summarize(a[memberships == fold], b[memberships == fold]) for fold in (1, 2, 3)}
    patterns = ["".join(bits) for bits in product("01", repeat=3)]
    weights = [4, 2, 1]
    old_pattern, new_pattern = a[:, :3] @ weights, b[:, :3] @ weights
    joint = np.bincount(8 * old_pattern + new_pattern, minlength=64).reshape(8, 8)
    intersections = {
        old: {new: int(joint[i, j]) for j, new in enumerate(patterns) if joint[i, j]}
        for i, old in enumerate(patterns)
    }
    participants = []
    for uid, pos in enriched.groupby("uuid", sort=True).indices.items():
        for kind, stats in summarize(a[pos], b[pos]).items():
            participants.append({"uuid": uid, "fold": folds[uid], "component": kind, **stats})
    return summary, by_fold, intersections, pd.DataFrame(participants)


def run(root, dataset, mapping_path, output):
    source, coverage, manifest = load_v1(dataset, Path("src/data/mpu_pipeline.py"))
    final_path = Path("reports/model_refinement_dataset_v1/results.json")
    final = json.loads(final_path.read_text())
    require(manifest == final["data_manifest"] and coverage == final["coverage"], "Final V1 provenance mismatch")
    splits_path = Path("data/processed/model_refinement_dataset_v1/local_details.json")
    saved = json.loads(splits_path.read_text())["splits"]
    test_folds = {}
    for fold, train, validation, test in participant_splits(source):
        stored = saved[fold - 1]
        require(stored["fold"] == fold, "Saved fold order differs")
        for name, indices in (("training", train), ("validation", validation), ("test", test)):
            require(set(source.iloc[indices].uuid) == set(stored[name]), f"{name} fold membership mismatch")
        test_folds.update(dict.fromkeys(stored["test"], fold))

    raw_info, raw_paths = load_raw_participants(root)
    paths = {p.stem: p for p in raw_paths}
    mapping = load_mapping(mapping_path)
    accepted_groups = {r["category"] for r in mapping.values() if r["proposed_scope"] == "candidate"}
    source_grid = pd.read_csv(dataset / "windows.csv.gz", usecols=(
        ["uuid", "w_start_s", "valid", "target_ok", "clean_screen_s", "sessions_started"]
        + [f"lab_{k}" for k in COMPONENTS] + BASE_COLUMNS
    ))
    grids = source_grid[source_grid.uuid.isin(test_folds)].groupby("uuid", sort=True)
    users = sorted(test_folds)
    replay = set(np.random.default_rng(REPLAY_SEED).choice(users, size=5, replace=False))
    raw_digest = hashlib.sha256()
    details = Counter()
    seconds, seconds_users = Counter(), Counter()
    starts, all_starts, start_users = Counter(), Counter(), Counter()
    folds_seconds = defaultdict(Counter)
    candidate_seconds_users = candidate_start_users = 0
    parts = []
    for count, (uid, w) in enumerate(grids, start=1):
        path = paths[uid]
        raw_digest.update(f"{path.name}\t{sha256_file(path)}\n".encode())
        events = read_raw(path, raw_info.loc[uid])
        closed = sessions(events, DEFAULTS["max_session_h"], split_on=DEFAULTS["split_on"])
        grid, valid = w.w_start_s.to_numpy(), w.valid.to_numpy()
        raw_grid = np.arange(np.floor(events.ts_s.min() / WIN_S) * WIN_S,
                             np.ceil(events.ts_s.max() / WIN_S) * WIN_S, WIN_S)
        np.testing.assert_array_equal(raw_grid, grid)
        hb = events.loc[events.sensor_id.isin(HEARTBEAT), "ts_s"].to_numpy()
        hb_i = ((hb - grid[0]) // WIN_S).astype(int)
        np.testing.assert_array_equal(np.bincount(hb_i[hb_i < len(grid)], minlength=len(grid)) > 0, valid)
        base, base_s, base_n, _, _ = calculate_labels(events, closed, grid, valid, {})
        ok, y = next_labels(base, valid)
        np.testing.assert_array_equal(base, w[[f"lab_{k}" for k in COMPONENTS]].to_numpy())
        np.testing.assert_array_equal(ok, w.target_ok.to_numpy())
        np.testing.assert_array_equal(y, w.loc[ok, BASE_COLUMNS].to_numpy())
        np.testing.assert_allclose(sum(base_s.values()), w.clean_screen_s, atol=1e-6, rtol=0)
        np.testing.assert_array_equal(sum(base_n.values()), w.sessions_started)
        alt, s, nt, dur_until, rapid_until = calculate_labels(events, closed, grid, valid, mapping)
        require(not (alt > base).any(), "Unexpected 0-to-1 on participant window grid")
        np.testing.assert_allclose(sum(s.values()), w.clean_screen_s, atol=1e-6, rtol=0)
        np.testing.assert_array_equal(sum(nt.values()), w.sessions_started)
        idx = np.flatnonzero(ok) + 1
        group_s = Counter({k: float(v[idx].sum()) for k, v in s.items() if v[idx].any()})
        group_n = Counter({k: int(v[idx].sum()) for k, v in nt.items() if v[idx].any()})
        seconds.update(group_s)
        seconds_users.update(group_s.keys())
        starts.update(group_n)
        all_starts.update({k: int(v.sum()) for k, v in nt.items()})
        start_users.update(group_n.keys())
        folds_seconds[test_folds[uid]].update(group_s)
        candidate_seconds_users += bool(accepted_groups & group_s.keys())
        candidate_start_users += bool(accepted_groups & group_n.keys())
        part = w.loc[ok, KEYS].copy()
        part[ALT_COLUMNS] = alt[idx].astype(np.int8)
        parts.append(part)
        details["empty_dictionary_grid_rows"] += len(w)
        details["empty_dictionary_model_rows"] += len(idx)
        for kind, observed_until in (("duration", dur_until), ("rapid", rapid_until)):
            lag = observed_until[idx] - grid[idx] - WIN_S
            details[f"{kind}_late_windows"] += int((lag > 0).sum())
            key = f"{kind}_max_observed_delay_s"
            details[key] = max(details[key], float(lag.max()))
        terminal = terminal_unlock(events)
        if terminal is not None:
            target_grid = grid[idx]
            details["terminal_open_candidate_windows"] += int((
                (target_grid < terminal + DEFAULTS["max_session_h"] * 3600)
                & (target_grid + WIN_S > terminal)
            ).sum())
        if uid in replay:
            original = original_windows(events, closed, DEFAULTS)
            np.testing.assert_array_equal(original.w_start_s, grid)
            np.testing.assert_array_equal(original.target_ok, ok)
            np.testing.assert_array_equal(original[[f"lab_{k}" for k in COMPONENTS]], base)
            np.testing.assert_array_equal(original.loc[ok, BASE_COLUMNS], y)
            details["original_pipeline_replay_users"] += 1
            details["original_pipeline_replay_grid_rows"] += len(w)
        if count % 50 == 0 or count == len(users):
            print(f"{count}/{len(users)} participant grids checked", flush=True)

    generated = pd.concat(parts, ignore_index=True)
    require(len(generated) == coverage["selected_rows"], "Unexpected target row count")
    # Validate the serialized labels and compute the comparison from what is delivered.
    output.mkdir(parents=True, exist_ok=False)
    try:
        path = output / "targets.csv.gz"
        generated.to_csv(path, index=False, compression={"method": "gzip", "mtime": 0})
        restored = pd.read_csv(path)
        pd.testing.assert_frame_equal(restored, generated, check_dtype=False)
        overall, by_fold, patterns, per_user = compare_rows(source, restored, test_folds)
        per_user.to_csv(output / "participant_summary.csv", index=False)
        summary = {
            "scope": "category-filtered V1 targets; no feature or model output",
            "first_app_max_seconds": FIRST_APP_S,
            "screen_attribution": "App and Screen boundaries; reset on V1 invalid 30-minute windows; no timeout",
            "dataset_manifest": manifest, "raw_cohort_sha256": raw_digest.hexdigest(),
            "pinfo_sha256": sha256_file(root / "pinfo.csv"), "mapping_sha256": sha256_file(mapping_path),
            "split_sha256": sha256_file(splits_path), "final_report_sha256": sha256_file(final_path),
            "producer_sha256": sha256_file(Path(__file__)), "targets_sha256": sha256_file(path),
            "environment": {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__},
            "replay_seed": REPLAY_SEED, "cohort": coverage, "validation": details,
            "feature_values_and_keys_equal": True, "all_split_memberships_equal": True,
            "labels": overall, "by_fold": by_fold, "component_order_for_patterns": COMPONENTS[:3],
            "pattern_transitions": patterns,
            "target_screen_seconds": seconds, "target_screen_participants": seconds_users,
            "target_screen_seconds_by_fold": folds_seconds,
            "target_start_counts": starts, "all_grid_start_counts": all_starts,
            "target_start_participants": start_users,
            "participants_with_excluded_target_screen": candidate_seconds_users,
            "participants_with_excluded_target_start": candidate_start_users,
        }
        (output / "summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    except Exception as error:
        raise RuntimeError("Output is unverified unless summary.json was written") from error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("src/data/mobile_phone_use"))
    parser.add_argument("--dataset", type=Path, default=Path("data/processed/dataset_v1"))
    parser.add_argument("--mapping", type=Path, default=PAPER / "app_categories_v2.csv")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    allowed = Path("data/processed/paper_experiments/target_definition").resolve()
    if not args.output.resolve().is_relative_to(allowed) or args.output.exists():
        parser.error("Choose a new output directory under the local paper work area")
    run(args.root, args.dataset, args.mapping, args.output)


if __name__ == "__main__":
    main()
