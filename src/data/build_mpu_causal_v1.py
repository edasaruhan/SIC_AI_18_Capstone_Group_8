"""Build a new MPU preprocessing package. This command never fits a model."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd

from src.models import causal_dataset_v1 as adapters
from src.models.audit_app_categories import load_mapping
from src.models.dataset_v1 import sha256_file
from src.models.personalization_data import HISTORIES, PERSONAL_MINIMUM

from . import mpu_causal_v1 as causal

ROOT = Path("src/data/mobile_phone_use")
LEGACY = Path("data/processed/dataset_v1")
INITIAL = Path("data/processed/mpu_causal_v1")
OUTPUT = Path("data/processed/mpu_causal_v1_final")
RELEASE = "final"
OLD_PERSONAL = Path("data/processed/paper_experiments/personalization_v1/full-20261206/timing/participants.json")
V1_DETAILS = Path("data/processed/model_refinement_dataset_v1/local_details.json")
CATEGORY_FOLDS = Path("data/processed/paper_experiments/target_definition/category_v2_xgboost/fold_memberships.json")
MAPPING = Path("reports/paper_experiments/target_definition/app_categories_v2.csv")
INVENTORY = "participant_inventory.csv"
PROTECTED = (ROOT, Path("data/processed"), Path("models"), Path("reports"),
             Path("documents"), Path("src/data/mpu_pipeline.py"))


def participant_job(job):
    path, info, original_member, mapping = job
    archive = causal.read_archive(path, info)
    windows, sessions, verified = causal.build_windows(archive, int(info.timezone) + 1,
                                                       verify=original_member)
    uid = path.stem
    windows.insert(0, "uuid", uid)
    session_table = pd.DataFrame([asdict(session) for session in sessions])
    session_table["observed_until_ms"] = archive.reliable[-1]
    session_table["available_at"] = session_table.available_at.astype("Int64")
    session_table["estimated_end"] = session_table.estimated_end.astype("Int64")
    session_table.loc[session_table.reason.eq("open"), "estimated_end"] = pd.NA
    session_table.insert(0, "uuid", uid)
    base = adapters.category_frame(windows, adapters.category_labels(archive, windows, sessions, {}))
    for prefix in ("lab", "cert", "y_next", "y_cert", "uncertain", "y_uncertain"):
        for k in causal.KINDS:
            col = f"{prefix}_{k}"
            if not base[col].equals(windows[col]):
                raise ValueError(f"empty category mapping diverged in {col}")
    alt = adapters.category_frame(windows, adapters.category_labels(archive, windows, sessions, mapping))
    for k in causal.KINDS:
        if (alt[f"lab_{k}"] > windows[f"lab_{k}"]).any():
            raise ValueError("Category_v2 created a new operational positive")
    days = windows.groupby("local_day").agg(valid=("valid", "sum"),
                                            starts=("sessions_started", "sum"))
    active = int((days.valid.ge(12) & days.starts.gt(0)).sum())
    daily_starts = float(days.loc[days.valid.ge(24), "starts"].mean())
    valid = int(windows.valid.sum())
    starts = windows.sessions_started.to_numpy()
    inventory = dict(uuid=uid, historical_cohort=original_member, eligible_new=bool(
        any(m.screen is not None for m in archive.markers) and valid / 48 >= 7 and active >= 7
        and daily_starts >= 1),
        raw_first_reliable_ms=int(archive.reliable[0]), raw_last_reliable_ms=int(archive.reliable[-1]),
        usable_half_hours_equivalent_days=valid / 48, active_days=active, mean_daily_starts=daily_starts,
        starts=int(starts.sum()), full_grid=len(windows), valid_windows=valid,
        target_rows=int(windows.target_ok.sum()), prefix_verified=verified,
        **archive.diagnostics)
    personal = []
    if original_member:
        general = adapters.personalization_archive(windows, session_table, int(archive.reliable[-1]))
        if not general.empty:
            personal.append(personal_keys(general, "archive"))
    for policy, calendar in PERSONAL_POLICIES:
        bands, reason = adapters.personalization_bands(windows, session_table, policy=policy,
                                                      calendar_policy=calendar)
        prefix = f"personal_{policy}_{calendar}"
        inventory[f"{prefix}_status"] = reason or "ready"
        if bands is not None:
            histories, test = bands
            inventory[f"{prefix}_test_rows"] = len(test)
            for days, history in histories.items():
                inventory[f"{prefix}_history_{days}_rows"] = len(history)
            if original_member and (policy, calendar) == ("certified", "carry"):
                personal.append(personal_keys(test, "test"))
                personal.extend(personal_keys(history, f"history_{days}")
                                for days, history in histories.items() if not history.empty)
    return windows, session_table, alt, inventory, personal


def personal_keys(frame, band):
    columns = ["uuid", "w_start_ms", "band_start_ms", "band_finish_ms", "state_ready_ms"]
    return frame[columns].assign(band=band)


def mask_counts(windows):
    target = windows.target_ok
    uncertainty = windows[[f"y_uncertain_{k}" for k in causal.KINDS]].sum().to_dict()
    return dict(
        people=int(windows.uuid.nunique()), windows=len(windows),
        valid=int(windows.valid.sum()), adjacent_valid=int(windows.adjacent_valid.sum()),
        targets=int(target.sum()), positives=int(windows.y_next_any.sum()),
        input_target_days=int(windows.loc[target, ["uuid", "prediction_local_day"]].drop_duplicates().shape[0]),
        beyond_archive=int((~windows.target_within_archive).sum()),
        beyond_archive_adjacent_valid=int((windows.adjacent_valid & ~windows.target_within_archive).sum()),
        clock_status=windows.clock_status.value_counts().to_dict(),
        uncertain_clock=int(windows.clock_uncertain.sum()),
        offset_transition=int(windows.clock_transition.sum()),
        target_clock_uncertain=int((target & windows.groupby("uuid").clock_uncertain.shift(-1, fill_value=False)).sum()),
        target_input_clock_uncertain=int((target & windows.clock_uncertain).sum()),
        uncertified_targets=uncertainty, operational_pending_evidence=int((target & windows.evidence_any_ms.isna()).sum()),
        missing_app=int(windows.missing_app.sum()), screen_conflicts=int(windows.screen_conflicts.sum()))


def transition(left, right):
    x = left.to_numpy(dtype=int)
    y = right.to_numpy(dtype=int)
    return dict(zip(("0_to_0", "0_to_1", "1_to_0", "1_to_1"),
                    map(int, np.bincount(2 * x + y, minlength=4))))


def compare(windows, legacy, timezone):
    legacy = legacy.copy()
    legacy["w_start_ms"] = (legacy.w_start_s - (legacy.uuid.map(timezone) + 1) * 3600) * 1000
    if legacy.duplicated(["uuid", "w_start_ms"]).any():
        raise ValueError("old physical keys are not unique")
    joined = legacy.merge(windows, on=["uuid", "w_start_ms"], suffixes=("_old", "_new"),
                          validate="one_to_one")
    old_ok = joined.target_ok_old
    both = joined.loc[old_ok & joined.target_ok_new].copy()
    changes = {k: int((~np.isclose(both[f"{k}_old"], both[f"{k}_new"], rtol=0, atol=1e-6)).sum())
               for k in causal.FEATURES}
    clock_only = {}
    session_only = {}
    merged = joined.sort_values(["uuid", "w_start_ms"])
    # Use physical target keys to guard against shifts across any missing row.
    future = merged[["uuid", "w_start_ms", "hour_new", "clean_screen_s_old",
                     *[f"session_only_lab_{k}" for k in causal.KINDS]]].copy()
    future["target_start_ms"] = future.pop("w_start_ms")
    both = both.merge(future, on=["uuid", "target_start_ms"], suffixes=("", "_target"),
                      validate="one_to_one")
    if len(both) != int((old_ok & joined.target_ok_new).sum()):
        raise ValueError("a paired input lost its physical target")
    night = both.hour_new_target.lt(5) & both.clean_screen_s_old_target.ge(300)
    clock_any = night | both.y_next_long_old.eq(1) | both.y_next_rapid_old.eq(1)
    clock_only["night"] = transition(both.y_next_night_old, night)
    clock_only["any"] = transition(both.y_next_any_old, clock_any)
    for k in causal.KINDS:
        session_only[k] = transition(both[f"y_next_{k}_old"], both[f"session_only_lab_{k}_target"])
    return dict(
        old_grid=len(legacy), new_grid=len(windows), grid_intersection=len(joined),
        old_grid_only=len(legacy) - len(joined), new_grid_only=len(windows) - len(joined),
        old_target=int(legacy.target_ok.sum()), new_target=int(windows.target_ok.sum()),
        target_intersection=len(both), old_target_only=int(legacy.target_ok.sum()) - len(both),
        new_target_only=int(windows.target_ok.sum()) - len(both),
        old_targets_beyond_new_archive=int((joined.target_ok_old & ~joined.target_within_archive).sum()),
        local_input_day_changed=int((both.local_day != both.w_start_s // 86400).sum()),
        local_prediction_day_changed=int((both.prediction_local_day != (both.w_start_s + 1800) // 86400).sum()),
        local_offset_changed=int((both.local_offset_h != (both.w_start_s * 1000 - both.w_start_ms) // causal.HOUR).sum()),
        feature_changes=changes, old_switch_total=int(both.app_switches_old.sum()),
        new_switch_total=int(both.app_switches_new.sum()), app_skip_only_total=int(both.app_skip_only.sum()),
        app_skip_only_changed=int(both.app_switches_old.ne(both.app_skip_only).sum()),
        transitions={k: transition(both[f"y_next_{k}_old"], both[f"y_next_{k}_new"])
                     for k in causal.KINDS}, clock_only_transitions=clock_only,
        session_only_transitions=session_only,
        additional_clock_or_label_uncertainty=int((both.clock_uncertain | both.y_uncertain_any).sum()))


def closure_summary(sessions):
    result = {}
    for reason, group in sessions.groupby("reason"):
        d = (group.estimated_end - group.start).dropna().to_numpy(dtype="int64") / 1000
        result[reason] = dict(count=len(group), measured=len(d), zero=int(np.sum(d == 0)),
                              over_three_hours=int(np.sum(d > 10800)),
                              duration_s=dict(zip(("p10", "p50", "p90", "p95", "p99", "max"),
                                                  map(float, np.percentile(d, [10, 50, 90, 95, 99, 100]))))
                              if len(d) else {})
    return result


def dump(value, path):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n")


def source_manifest(paths):
    return {str(p): sha256_file(p) for p in paths}


PERSONAL_POLICIES = (("operational", "confirmed"), ("certified", "confirmed"),
                     ("operational", "retained"), ("certified", "retained"),
                     ("operational", "carry"), ("certified", "carry"))


def protected_paths():
    editable = {Path("documents/model_development_plan.md"), Path("documents/mpu_causal_v1.md")}
    for root in PROTECTED:
        for path in sorted(root.rglob("*") if root.is_dir() else [root]):
            if path.is_file() and OUTPUT.name not in path.parts and path not in editable:
                yield path


def summarize_labels(frame):
    return {"participants": int(frame.uuid.nunique()), "rows": len(frame),
            "participant_days": adapters.participant_days(frame),
            **{name: {"positive": int(frame[col].sum()), "negative": int(frame[col].eq(0).sum())}
               for name, col in (("base", "y"), ("category_v2", "y_category"))}}


def experiment_scopes(windows, category, folds):
    scopes = {}
    for name, policy in (("main_uncertainty_screened", "certified"),
                         ("sensitivity_operational", "operational")):
        counts = {}
        tests = []
        for membership in folds:
            cells = {}
            for role in adapters.ROLES:
                group = adapters.comparison_rows(windows, category, membership, role, policy=policy)
                if set(group.uuid) != set(membership[role]):
                    raise ValueError(f"lost a frozen participant in {name} / {role}")
                cells[role] = summarize_labels(group)
                if role == "test":
                    tests.append(group)
            counts[str(membership["fold"])] = cells
        scopes[name] = {"adapter_policy": policy, "folds": counts, "outer_union": summarize_labels(pd.concat(tests))}
    return scopes


def personalization_report(keys, windows, folds, selected, temporal_history):
    labels = windows[["uuid", "w_start_ms", "target_end_ms", "evidence_any_ms",
                      "prediction_local_day", "y_cert_any"]]
    rows = keys.merge(labels, on=["uuid", "w_start_ms"], how="left", validate="many_to_one")
    archive = rows.band.eq("archive")
    if (rows.duplicated(["uuid", "w_start_ms", "band"]).any() or rows.y_cert_any.isna().any()
            or rows.evidence_any_ms.isna().any() or rows.target_end_ms.gt(rows.band_finish_ms).any()
            or rows.evidence_any_ms.gt(rows.band_finish_ms).any()
            or (rows.evidence_any_ms.eq(rows.band_finish_ms) & ~archive).any()
            or rows.w_start_ms.lt(rows.band_start_ms).any()
            or rows.w_start_ms.le(rows.state_ready_ms).any()):
        raise ValueError("personalization keys are not unique, eligible and observable at the cut")
    test = rows[rows.band.eq("test")]
    ready = set(test.uuid)
    if ready != set(selected.loc[selected.personal_certified_carry_status.eq("ready"), "uuid"]):
        raise ValueError("personalization test membership disagrees with inventory")

    def size(frame):
        return {"people": int(frame.uuid.nunique()), "rows": len(frame),
                "participant_days": adapters.participant_days(frame),
                "positives": int(frame.y_cert_any.sum())}

    common = set(ready)
    history_stats, trainable = {}, {}
    for days in HISTORIES:
        history = rows[rows.band.eq(f"history_{days}")]
        group = history.groupby("uuid").y_cert_any.agg(["size", "nunique"])
        weighted = set(group.index[group["size"].ge(PERSONAL_MINIMUM)])
        personal = weighted & set(group.index[group["nunique"].eq(2)])
        common &= personal
        trainable[days] = (weighted, personal)
        history_stats[str(days)] = {
            "history": size(history), "general_test": size(test),
            "weighted_test": size(test[test.uuid.isin(weighted)]),
            "personal_only_test": size(test[test.uuid.isin(personal)]),
        }
    personal_folds = {}
    for fold in folds:
        pool = rows[archive & rows.uuid.isin(fold["training"])]
        if pool.y_cert_any.nunique() != 2:
            raise ValueError("a frozen general development pool lacks a target class")
        cells = {"general_training_archive": size(pool)}
        for role in ("validation", "test"):
            ids = set(fold[role]) & ready
            cells[role] = {
                "time_eligible": len(ids), "common_four_histories_three_arms": len(ids & common),
                "history_arms": {str(days): {"general": len(ids), "weighted": len(ids & w),
                                            "personal_only": len(ids & p)}
                                 for days, (w, p) in trainable.items()},
            }
        personal_folds[str(fold["fold"])] = cells
    return {"general_training_archive": size(rows[archive]), "time_eligible": size(test),
            "common_four_histories_three_arms": size(test[test.uuid.isin(common)]),
            "previous_time_eligible": len(temporal_history), "historical_overlap": len(ready & temporal_history),
            "historical_only": len(temporal_history - ready), "final_only": len(ready - temporal_history),
            "history": history_stats, "folds": personal_folds}


def check_initial(windows, sessions, category, folds):
    nullable = {col: str(series.dtype) for col, series in windows.items()
                if str(series.dtype) in {"Int8", "Int64"}}
    initial = pd.read_csv(INITIAL / "windows.csv.gz", dtype=nullable)
    same = initial.columns.drop("app_switches")
    pd.testing.assert_frame_equal(initial[same], windows[same], check_dtype=False)
    if not np.array_equal(initial.app_switches, windows.app_session_limited):
        raise ValueError("initial session-limited counter changed")
    for name, table in (("sessions", sessions), ("category_v2_labels", category)):
        dtype = {col: str(series.dtype) for col, series in table.items()
                 if str(series.dtype) in {"Int8", "Int64"}}
        pd.testing.assert_frame_equal(pd.read_csv(INITIAL / f"{name}.csv.gz", dtype=dtype), table,
                                      check_dtype=False)
    if json.loads((INITIAL / "fold_memberships.json").read_text()) != folds:
        raise ValueError("initial causal folds changed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--initial-source-patch", type=Path,
                        help="optional reverse patch documenting the original causal implementation")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--integrity-before", type=Path)
    mode.add_argument("--snapshot", type=Path, help="record protected file hashes without preparing data")
    args = parser.parse_args()
    if args.snapshot is not None:
        with args.snapshot.open("x", encoding="utf-8") as stream:
            json.dump(source_manifest(protected_paths()), stream, indent=2, sort_keys=True)
        return
    if args.output.exists():
        raise FileExistsError(args.output)
    source = json.loads(args.integrity_before.read_text())
    meta_path = ROOT / "pinfo.csv"
    windows_path = LEGACY / "windows.csv.gz"
    paths = sorted((ROOT / "data").glob("*.csv"))
    required = [meta_path, windows_path, LEGACY / INVENTORY, V1_DETAILS, CATEGORY_FOLDS, MAPPING,
                OLD_PERSONAL, *sorted(INITIAL.iterdir()), *paths]
    if not all(str(p) in source for p in required):
        raise ValueError("integrity snapshot does not cover the historical inputs")
    if source_manifest(required) != {str(p): source[str(p)] for p in required}:
        raise ValueError("an input disagrees with the initial integrity snapshot")
    info = pd.read_csv(meta_path).set_index("uuid")
    if len(paths) != 342 or set(info.index) != {path.stem for path in paths}:
        raise ValueError("expected the complete 342-participant raw archive")
    folds = adapters.frozen_memberships(V1_DETAILS, CATEGORY_FOLDS)
    roster = {uid for fold in folds for uid in fold["test"]}
    inventory = pd.read_csv(LEGACY / INVENTORY)
    if roster != set(inventory.loc[inventory.usable_for_modeling, "uuid"]):
        raise ValueError("the historic inventory disagrees with frozen folds")
    mapping = load_mapping(MAPPING)
    jobs = [(path, info.loc[path.stem], path.stem in roster, mapping) for path in paths]
    with ProcessPoolExecutor(max_workers=args.jobs) as executor:
        results = []
        for i, r in enumerate(executor.map(participant_job, jobs), 1):
            results.append(r)
            if i % 25 == 0 or i == len(jobs):
                print(f"Prepared {i}/{len(jobs)} participants", flush=True)
    window_parts, session_parts, alt_parts, inventories, personal_parts = zip(*results)
    windows = adapters.validate_windows(pd.concat(window_parts, ignore_index=True))
    sessions = pd.concat(session_parts, ignore_index=True)
    alt = pd.concat(alt_parts, ignore_index=True)
    new_inventory = pd.DataFrame(inventories)
    check_initial(windows, sessions, alt, folds)
    personal = pd.concat([band for parts in personal_parts for band in parts], ignore_index=True)
    history = json.loads(OLD_PERSONAL.read_text())
    temporal_history = {uid for uid, person in history.items() if person["cohort_reason"] is None}
    legacy = pd.read_csv(windows_path)
    new_selected = set(new_inventory.loc[new_inventory.eligible_new, "uuid"])
    summary = {
        "version": causal.VERSION,
        "release": RELEASE,
        "new_eligible": len(new_selected),
        "historical_eligible": len(roster),
        "removed_by_new_eligibility": len(roster - new_selected),
        "added_by_new_eligibility": len(new_selected - roster),
        "diagnostics": {k: int(new_inventory[k].sum()) for k in
                        ("raw_rows", "retained_rows", "reliable_rows", "excluded_rows",
                         "duplicates_removed", "missing_app_rows", "raw_reversals_gt30m_all",
                         "raw_reversals_gt30m_reliable", "missing_or_bad_local", "prefix_verified")},
        "empty_category_mapping_parity_people": len(results),
        "empty_category_mapping_parity_windows": len(windows),
        "scopes": {},
    }
    for name, included in (("all_342", set(info.index)), ("fixed_330", roster)):
        w = windows.loc[windows.uuid.isin(included)]
        a = alt.loc[alt.uuid.isin(included)]
        s = sessions.loc[sessions.uuid.isin(included)]
        old = legacy.loc[legacy.uuid.isin(included)]
        if name == "fixed_330":
            if int(new_inventory.loc[new_inventory.historical_cohort, "prefix_verified"].sum()) != len(w):
                raise ValueError("not all fixed-cohort physical windows passed prefix verification")
        ok = w.target_ok
        sc = mask_counts(w)
        sc["sessions"] = closure_summary(s)
        sc["comparison"] = compare(w, old, info.timezone)
        target = w.target_ok
        sc["app_policy_comparison"] = {
            "final": int(w.loc[target, "app_switches"].sum()),
            "initial_session_limited": int(w.loc[target, "app_session_limited"].sum()),
            "initial_skip_only_source_order": int(w.loc[target, "app_skip_only"].sum()),
            "changed_since_initial": int((target & w.app_switches.ne(w.app_session_limited)).sum()),
            "different_from_skip_only_source_order": int((target & w.app_switches.ne(w.app_skip_only)).sum()),
        }
        sc["calendar_policy_status"] = w.calendar_policy_status.value_counts().to_dict()
        sc["calendar_age_hours_p50_p95_max"] = (w.calendar_offset_age_ms.dropna() / causal.HOUR).quantile(
            [0.5, 0.95, 1]).tolist()
        sc["category_v2"] = {
            "targets": int(ok.sum()),
            "transitions": {k: transition(w.loc[ok, f"y_next_{k}"], a.loc[ok, f"y_next_{k}"])
                            for k in causal.KINDS},
            "uncertified": int(a.y_uncertain_any.sum()),
        }
        dates = w.groupby("uuid").local_day.unique()
        sc["local_date_gaps"] = sum(int(np.sum(np.diff(np.sort(day)) > 1)) for day in dates)
        sc["local_date_backsteps"] = int(w.groupby("uuid").local_day.diff().lt(0).sum())
        sc["input_fallback_with_target"] = int((ok & w.clock_status.isin(["fallback", "initial_pending"])).sum())
        sc["candidate_session_uncertainty"] = int((w.y_uncertain_long | w.y_uncertain_rapid).sum())
        participants = new_inventory.loc[new_inventory.uuid.isin(included)]
        sc["personalization_diagnostic"] = {}
        for policy, calendar in PERSONAL_POLICIES:
            prefix = f"personal_{policy}_{calendar}"
            status = f"{prefix}_status"
            sc["personalization_diagnostic"][f"{policy}_{calendar}"] = {
                "people": participants[status].value_counts().to_dict(),
                "rows": {k.removeprefix(f"{prefix}_"): int(participants[k].sum())
                         for k in participants if k.startswith(f"{prefix}_") and k.endswith("_rows")}}
        summary["scopes"][name] = sc
    scopes = experiment_scopes(windows, alt, folds)
    summary["experiment_scopes"] = scopes
    summary["personalization_screened_carry"] = personalization_report(
        personal, windows, folds, new_inventory.loc[new_inventory.historical_cohort], temporal_history)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".mpu-causal-build-", dir=args.output.parent) as directory:
        stage = Path(directory) / causal.VERSION
        stage.mkdir()
        tables = {"windows.csv.gz": windows, "sessions.csv.gz": sessions,
                  "category_v2_labels.csv.gz": alt, INVENTORY: new_inventory,
                  "personalization_rows.csv.gz": personal}
        for name, frame in tables.items():
            frame.to_csv(stage / name, index=False)
        dump(summary, stage / "summary.json")
        dump(folds, stage / "fold_memberships.json")
        dump({"release": RELEASE, "features": list(causal.FEATURES),
              "physical_key": ["uuid", "w_start_ms", "target_start_ms", "target_end_ms"],
              "shared_inputs": "windows.csv.gz", "alternative_targets": "category_v2_labels.csv.gz",
              "memberships": "fold_memberships.json", "scopes": scopes,
              "personalization": {"row_keys": "personalization_rows.csv.gz", "label": "y_cert_any",
                                  "calendar_policy": "carry", "history_days": list(HISTORIES),
                                  "minimum_examples": PERSONAL_MINIMUM}},
             stage / "experiment_scopes.json")
        if args.initial_source_patch is not None:
            shutil.copyfile(args.initial_source_patch, stage / "initial_source.reverse.patch")
        integrity = source_manifest(map(Path, source))
        mismatches = [p for p, digest in integrity.items() if digest != source[p]]
        if mismatches:
            raise ValueError(f"protected artefacts changed: {mismatches[:5]}")
        dump({"protected_files": len(source), "changed": len(mismatches),
              "inventory_sha256": sha256_file(args.integrity_before)}, stage / "integrity.json")
        code = (Path(__file__), Path(causal.__file__), Path(adapters.__file__),
                Path("src/models/category_targets.py"), Path("src/data/mpu_pipeline.py"))
        dump({"version": causal.VERSION, "release": RELEASE,
              "inputs": {**{str(p): source[str(p)] for p in required},
                                                    **source_manifest(code)},
              "outputs": {p.name: sha256_file(p) for p in stage.iterdir()}}, stage / "manifest.json")
        if args.output.exists():
            raise FileExistsError(args.output)
        stage.rename(args.output)
    print(f"Published {args.output} after hash, category parity and prefix checks", flush=True)


if __name__ == "__main__":
    main()
