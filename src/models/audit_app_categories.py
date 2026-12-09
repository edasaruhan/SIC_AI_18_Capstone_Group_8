"""Measure App event and foreground coverage of the frozen V1 target windows."""

import argparse
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
import csv
import hashlib
from itertools import groupby
import json
from pathlib import Path
import re

import numpy as np
import pandas as pd

from src.data.mpu_pipeline import WIN_S, find_files, load_events, sessions
from .dataset_v1 import load_v1, sha256_file


PAPER = Path("reports/paper_experiments/target_definition")
PACKAGE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)+")
PREFIX_KIND = {"+": "launcher", "=": "keyboard", "-": "system_prefix"}
CANDIDATE_CATEGORIES = {"messaging", "navigation_transit", "music_podcast"}
VERIFIED = {"verified_official", "verified_historical"}
HOLD_S = 300


def raw_value_kind(value):
    if pd.isna(value) or value == "":
        return "blank"
    if value[0] in PREFIX_KIND:
        return PREFIX_KIND[value[0]]
    return "package" if PACKAGE.fullmatch(value) else "non_package"


def load_mapping(path):
    with path.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    mapping = {row["package_name"]: row for row in rows}
    if not rows or len(mapping) != len(rows):
        raise ValueError("Missing or duplicate package mappings")
    for package, row in mapping.items():
        status, scope = row["verification_status"], row["proposed_scope"]
        if not PACKAGE.fullmatch(package) or scope not in {"candidate", "review", "keep"}:
            raise ValueError(f"Invalid mapping for {package}")
        if status in VERIFIED:
            if not row["app_name"] or not row["source_url"].startswith("https://"):
                raise ValueError(f"Missing verification evidence for {package}")
        elif status != "unverified" or row["app_name"] or scope != "review":
            raise ValueError(f"An unverified mapping needs a blank name and review status: {package}")
        if scope == "candidate" and row["category"] not in CANDIDATE_CATEGORIES:
            raise ValueError(f"Invalid candidate category for {package}")
    return mapping


def foreground_intervals(events, start, end):
    """Every instant in a V1 session has one package state or an uncertainty reason."""
    cursor, kind, package = start, "before_foreground", None
    for stamp, group in groupby(events, key=lambda row: row[0]):
        if stamp > cursor:
            yield cursor, stamp, kind, package
        observations = list(group)
        if any(sensor == "Screen" for _, sensor, _ in observations):
            kind, package = "screen_reset", None
        else:
            values = {None if pd.isna(value) else value for _, _, value in observations}
            if len(values) > 1:
                kind, package = "conflicting_app", None
            else:
                value = values.pop()
                kind = raw_value_kind(value)
                package = value if kind == "package" else None
        cursor = stamp
    if end > cursor:
        yield cursor, end, kind, package


def target_screen_coverage(events, screen_sessions, target_starts):
    relevant = events.sensor_id.eq("App") | (
        events.sensor_id.eq("Screen") & events.Screen_Value.isin(("On", "Unlocked"))
    )
    markers = list(events.loc[relevant, ["ts_s", "sensor_id", "App_Value"]].itertuples(index=False, name=None))
    times = [event[0] for event in markers]
    totals = [0.0] * len(target_starts)
    uncapped, capped, unresolved = Counter(), Counter(), Counter()
    target_windows_with_package = [set(), set()]

    for start, end in screen_sessions[["start_s", "end_s"]].itertuples(index=False, name=None):
        first = bisect_right(target_starts, start - WIN_S)
        stop = bisect_left(target_starts, end, lo=first)
        if stop == first:
            continue
        left, right = bisect_left(times, start), bisect_left(times, end)
        # The opening unlock establishes the V1 session. Only later screen
        # markers reset attribution when the screen boundary may be missing.
        inside = (row for row in markers[left:right] if row[0] > start or row[1] == "App")
        for idx in range(first, stop):
            window = target_starts[idx]
            totals[idx] += max(0.0, min(end, window + WIN_S) - max(start, window))
        for begin, finish, kind, package in foreground_intervals(inside, start, end):
            idx = bisect_right(target_starts, begin - WIN_S, lo=first, hi=stop)
            while idx < stop and target_starts[idx] < finish:
                lo = max(begin, target_starts[idx])
                hi = min(finish, target_starts[idx] + WIN_S)
                if package:
                    known_hi = min(hi, begin + HOLD_S)
                    uncapped[package] += hi - lo
                    target_windows_with_package[0].add(idx)
                    if known_hi > lo:
                        capped[package] += known_hi - lo
                        target_windows_with_package[1].add(idx)
                    if hi > max(lo, known_hi):
                        unresolved["hold_expired"] += hi - max(lo, known_hi)
                else:
                    unresolved[kind] += hi - lo
                idx += 1
    return totals, uncapped, capped, unresolved, tuple(map(len, target_windows_with_package))


def load_raw_participants(root):
    pinfo = pd.read_csv(root / "pinfo.csv").set_index("uuid")
    files = find_files(root)
    if not pinfo.index.is_unique or set(pinfo.index) != {path.stem for path in files}:
        raise ValueError("Raw participant files do not match pinfo")
    return pinfo, files


def measure(root, dataset, final_report, split_file, mapping_file):
    mapping = load_mapping(mapping_file)
    table, v1_coverage, manifest = load_v1(dataset, Path("src/data/mpu_pipeline.py"))
    report = json.loads(final_report.read_text())
    if manifest != report["data_manifest"] or v1_coverage != report["coverage"]:
        raise ValueError("V1 provenance differs from the final report")
    # Read the original next-window screen denominator from the frozen grid.
    clean = pd.read_csv(dataset / "windows.csv.gz", usecols=["uuid", "w_start_s", "clean_screen_s"])
    clean = clean.set_index(["uuid", "w_start_s"]).clean_screen_s
    if not clean.index.is_unique:
        raise ValueError("V1 window keys must be unique")
    participants = set(table.uuid)
    fold_by_user = {}
    for split in json.loads(split_file.read_text())["splits"]:
        fit, valid, test = (set(split[key]) for key in ("training", "validation", "test"))
        if fit & valid or fit & test or valid & test or fold_by_user.keys() & test:
            raise ValueError("Overlapping split members")
        if (fit | valid | test) != participants or tuple(map(len, (fit, valid, test))) != (176, 44, 110):
            raise ValueError("Split coverage differs from the frozen V1 cohort")
        fold_by_user.update(dict.fromkeys(test, split["fold"]))
    if Counter(fold_by_user.values()) != {1: 110, 2: 110, 3: 110}:
        raise ValueError("Unexpected outer split coverage")

    targets = {uid: sorted(group.w_start_s + WIN_S) for uid, group in table.groupby("uuid")}
    pinfo, files = load_raw_participants(root)
    schema = None
    raw_hash = hashlib.sha256()
    raw_counts, raw_users, screen_values = Counter(), Counter(), Counter()
    package_time = [Counter(), Counter()]
    package_time_users = [Counter(), Counter()]
    candidate_packages = {key for key, row in mapping.items() if row["proposed_scope"] == "candidate"}
    unresolved = Counter()
    by_group = defaultdict(Counter)
    by_fold = defaultdict(Counter)
    total_screen_s, max_window_delta = 0.0, 0.0
    files_with_app = candidate_raw_participants = 0

    def group_name(package):
        row = mapping.get(package)
        if not row or row["verification_status"] not in VERIFIED:
            return "unverified_package"
        return row["category"]

    for path in files:
        uid = path.stem
        raw_hash.update(f"{path.name}\t{sha256_file(path)}\n".encode())
        with path.open(encoding="utf-8-sig", newline="") as stream:
            header = next(csv.reader(stream))
        if schema is None:
            schema = header
        if header != schema:
            raise ValueError("Raw files have different schemas")
        raw = pd.read_csv(path, usecols=["sensor_id", "App_Value", "Screen_Value"], keep_default_na=False)
        counts = raw.loc[raw.sensor_id.eq("App"), "App_Value"].value_counts().to_dict()
        files_with_app += bool(counts)
        candidate_raw_participants += bool(candidate_packages & counts.keys())
        raw_counts.update(counts)
        raw_users.update(counts.keys())
        screen_values.update(raw.loc[raw.sensor_id.eq("Screen"), "Screen_Value"].value_counts().to_dict())
        groups = Counter()
        for value, count in counts.items():
            if raw_value_kind(value) == "package":
                groups[group_name(value)] += count
        for name, count in groups.items():
            by_group[name].update({"raw_events": count, "raw_participants": 1})
        if uid not in targets:
            continue
        info = pinfo.loc[uid]
        tz = info.timezone if pd.notna(info.timezone) else 1
        start = pd.to_datetime(info.start_date, errors="coerce")
        end = pd.to_datetime(info.last_active, errors="coerce")
        if pd.notna(start) and pd.notna(end):
            lo = (start - pd.Timestamp("1970-01-01")).total_seconds() - 172800
            hi = (end - pd.Timestamp("1970-01-01")).total_seconds() + 172800
        else:
            lo = hi = None
        events, _, _ = load_events(path, tz, lo, hi)
        windows = targets[uid]
        ss = sessions(events, max_session_h=3.0, split_on=0)
        ordered = events[["ts_s", "sensor_id", "App_Value", "Screen_Value"]]
        totals, event_to_event, limited, missing, covered = target_screen_coverage(
            ordered, ss.loc[ss.valid], windows
        )
        expected = clean.loc[(uid, windows)].to_numpy()
        delta = float(np.max(np.abs(np.asarray(totals) - expected)))
        if delta > 1e-6 or not np.isclose(sum(totals), limited.total() + missing.total(), rtol=0, atol=1e-6):
            raise ValueError("Screen attribution does not partition the frozen V1 denominator")
        max_window_delta = max(max_window_delta, delta)
        total_screen_s += sum(totals)
        unresolved.update(missing)
        fold = by_fold[fold_by_user[uid]]
        fold.update({"target_windows": len(windows), "clean_screen_s": sum(totals)})
        for i, (name, duration) in enumerate((("event_to_event", event_to_event), ("cap_300s", limited))):
            package_time[i].update(duration)
            package_time_users[i].update(duration.keys())
            fold.update({f"{name}_package_s": duration.total(), f"{name}_covered_windows": covered[i]})
            groups = Counter()
            candidates_s = 0.0
            for package, seconds in duration.items():
                groups[group_name(package)] += seconds
                if mapping.get(package, {}).get("proposed_scope") == "candidate":
                    candidates_s += seconds
            for group, seconds in groups.items():
                by_group[group].update({f"{name}_s": seconds, f"{name}_participants": 1})
            fold.update({f"{name}_candidate_s": candidates_s, f"{name}_candidate_participants": int(candidates_s > 0)})

    shapes = defaultdict(Counter)
    for value, count in raw_counts.items():
        shapes[raw_value_kind(value)].update({"events": count, "distinct_values": 1})
    packages = sorted(value for value in raw_counts if raw_value_kind(value) == "package")
    if set(mapping) - set(packages):
        raise ValueError("Mapping contains package names absent from raw App events")
    summary = {
        "dataset_manifest": manifest,
        "raw_collection_sha256": raw_hash.hexdigest(),
        "pinfo_sha256": sha256_file(root / "pinfo.csv"),
        "mapping_sha256": sha256_file(mapping_file),
        "audit_code_sha256": sha256_file(Path(__file__)),
        "split_sha256": sha256_file(split_file),
        "final_report_sha256": sha256_file(final_report),
        "raw_schema": schema,
        "raw_files": len(files), "files_with_app": files_with_app,
        "raw_screen_values": dict(screen_values),
        "raw_app_value_shapes": shapes,
        "cohort": v1_coverage,
        "max_target_window_clean_screen_delta_s": max_window_delta,
        "target_window_clean_screen_s": total_screen_s,
        "candidate_packages": len(candidate_packages),
        "candidate_raw_events": sum(raw_counts[p] for p in candidate_packages),
        "candidate_raw_participants": candidate_raw_participants,
        "verified_packages": sum(row["verification_status"] in VERIFIED for row in mapping.values()),
        "verified_package_raw_events": sum(raw_counts[p] for p in mapping if mapping[p]["verification_status"] in VERIFIED),
        "package_screen_s": {"event_to_event": package_time[0].total(), "cap_300s": package_time[1].total()},
        "unresolved_cap_300s": dict(unresolved),
        "categories": by_group,
        "by_outer_fold": by_fold,
    }
    rows = [
        (p, raw_counts[p], raw_users[p], group_name(p), package_time[0][p],
         package_time_users[0][p], package_time[1][p], package_time_users[1][p])
        for p in sorted(packages, key=lambda p: (-raw_counts[p], p))
    ]
    return summary, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("src/data/mobile_phone_use"))
    parser.add_argument("--dataset", type=Path, default=Path("data/processed/dataset_v1"))
    parser.add_argument("--mapping", type=Path, default=PAPER / "app_categories_v1.csv")
    parser.add_argument("--output", type=Path, required=True, help="New directory under the ignored paper work area")
    args = parser.parse_args()
    allowed = Path("data/processed/paper_experiments/target_definition").resolve()
    if not args.output.resolve().is_relative_to(allowed) or args.output.exists():
        parser.error("Choose an unused output path within the local paper work area")
    summary, rows = measure(
        args.root, args.dataset, Path("reports/model_refinement_dataset_v1/results.json"),
        Path("data/processed/model_refinement_dataset_v1/local_details.json"), args.mapping,
    )
    args.output.mkdir(parents=True, exist_ok=False)
    (args.output / "coverage.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    with (args.output / "package_inventory.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("package_name", "raw_events", "raw_participants", "category",
                         "event_to_event_s", "event_to_event_participants", "cap_300s_s", "cap_300s_participants"))
        writer.writerows(rows)
    print(f"Coverage and {len(rows)} package rows written to {args.output}")


if __name__ == "__main__":
    main()
