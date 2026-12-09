"""Execute the frozen V1 personalization experiment in ordered, resumable phases."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from datetime import datetime, timezone
from functools import partial
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
from time import perf_counter

import joblib
import numpy as np
import pandas as pd

from . import personalization_data as data
from . import personalization_experiment as jobs
from . import personalization_metrics as metrics
from .dataset_v1 import V1_FEATURES, sha256_file
from .tree_models import XGBoostModel

SMOKE = jobs.WORK_ROOT / "smoke-20261206-verified"
PUBLIC = Path("reports/paper_experiments/personalization_v1")
TRAIN_COLUMNS = [*data.KEYS, *data.FEATURES, data.TARGET]
BOOTSTRAP = {"repeats": 10_000, "seed": 42, "interval": "95% percentile (2.5, 97.5)",
             "unit": "participant, sampled with replacement within outer fold"}


def frame_digest(frame, columns):
    indexed = pd.util.hash_pandas_object(frame[columns], index=False).to_numpy()
    return hashlib.sha256(indexed.tobytes()).hexdigest()


def protected_files():
    roots = [
        data.DATASET, data.V1_LOCAL, data.PAPER_LOCAL, data.V1_REPORT.parent,
        Path("reports/paper_experiments/target_definition"),
        Path("models/refinement_dataset_v1"), Path("models/paper_experiments/target_definition"),
        Path("models/mobile/dataset_v1-xgboost-fold-1-v1"),
    ]
    paths = [p for root in roots for p in root.rglob("*")
             if p.is_file() and "__pycache__" not in p.parts and p.name != ".DS_Store"]
    paths.append(Path("models/.gitkeep"))
    return {str(path): sha256_file(path) for path in sorted(paths)}


def preflight(exp, cohort):
    baseline = data.read_json(SMOKE / "smoke_summary.json")
    data.require(sha256_file(SMOKE / "manifest.json") == baseline["manifest_sha256"]
                 and data.read_json(SMOKE / "manifest.json")["sources"] == exp.sources,
                 "The completed smoke run and current data sources differ")
    data.require(cohort == baseline["coverage"], "Recomputed cohort and fit budget differ from smoke audit")
    data.require(len(exp.participants) == 330 and cohort["total_fits"] == 2402,
                 "Unexpected V1 cohort or fit budget")
    return {"coverage": cohort, "protected_files": protected_files(),
            "smoke_manifest_sha256": baseline["manifest_sha256"]}


def configuration(exp, preflight_result, schedule):
    fixed = exp.sources["fixed_xgboost"]
    settings = {str(f): fixed | v for f, v in exp.settings.items()}
    for fold, overrides in exp.settings.items():
        data.require(XGBoostModel(features=V1_FEATURES, **overrides).params == settings[str(fold)],
                     "XGBoost settings differ from the V1 model")
    paths = [Path(__file__), Path(jobs.__file__), Path(data.__file__), Path(metrics.__file__)]
    paths.extend(Path("src/models") / name for name in (
        "tree_models.py", "features.py", "baselines.py", "dataset_v1.py", "audit_app_categories.py",
        "category_targets.py", "category_target_experiment.py", "threshold_exploration.py"))
    return {
        "mode": "full_v1", "target": data.TARGET, "features": data.FEATURES, "archive": "historical",
        "histories": list(data.HISTORIES), "test_days": data.TEST_DAYS, "daily_minimum": data.DAILY_MINIMUM,
        "personal_minimum": data.PERSONAL_MINIMUM, "ratios": list(metrics.RATIOS),
        "threshold_grid": list(metrics.DECISION_GRID), "bootstrap": BOOTSTRAP,
        "sources": exp.sources, "preflight": preflight_result, "settings": settings,
        "producer": {str(path): sha256_file(path) for path in paths},
        "software": {p: importlib.metadata.version(p) for p in
                     ("numpy", "pandas", "scikit-learn", "xgboost", "joblib")},
        "python": platform.python_version(),
        "validation_jobs": [asdict(job) for tasks in schedule.values() for job in tasks],
    }


def schedule_for(exp, role, policies=None):
    result = {}
    for fold in exp.memberships:
        if role == "validation":
            result[fold] = [jobs.Fit(fold, "general"),
                            *jobs.fit_schedule(fold, exp.eligible(fold, role), metrics.RATIOS)]
        else:
            result[fold] = list(jobs.fit_schedule(fold, exp.eligible(fold, role), (policies[fold]["ratio"],)))
    return result


def check_history(person, cutoff, days):
    if "w_start_ms" in person:
        data.require(person.information_cutoff_s.eq(cutoff).all()
                     and person.w_start_ms.ge(person.band_start_ms).all()
                     and person.w_start_ms.gt(person.state_ready_ms).all()
                     and person.target_end_ms.le(person.band_finish_ms).all()
                     and person.evidence_any_ms.lt(person.band_finish_ms).all()
                     and set(person.band) == {f"history_{days}"} and not person.duplicated(data.KEYS).any(),
                     "An unavailable or duplicate causal personal row reached fit")
        return
    data.require(person.band_start_s.eq(cutoff - days * data.DAY).all()
                 and person.information_cutoff_s.eq(cutoff).all()
                 and person.w_start_s.ge(cutoff - days * data.DAY).all()
                 and person.target_end_s.le(cutoff).all()
                 and person[data.HORIZONS].le(cutoff).all().all()
                 and not person.duplicated(data.KEYS).any(),
                 "An unavailable or duplicate personal row reached fit")


def run_one(job, *, exp, pool, pool_hash, people, role, work, models, fingerprint):
    membership = exp.memberships[job.fold]
    participant = people.get(job.uid)
    person = None
    person_hash = None
    if participant is not None:
        history = participant.history[job.days]
        cutoff = participant.test.band_start_s.iloc[0]
        check_history(history, cutoff, job.days)
        person = history[TRAIN_COLUMNS]
        person_hash = frame_digest(person, TRAIN_COLUMNS)
    weeks = {job.uid: participant} if participant is not None else people
    data.require(set(weeks) <= set(membership[role]) and
                 not set(weeks) & set(membership["training"]), "Scoring crossed a frozen split")
    checkpoint = work / "records" / f"{job.key}.json"
    existed = checkpoint.exists()
    record, scores = jobs.run_fit(job, pool, person, membership, weeks, exp.settings[job.fold],
                                   work, models, fingerprint, role=role,
                                   allow_missing_members=exp.sources.get("causal_band_subset", False),
                                   provenance={"role": role,
                                               "general_rows_sha256": pool_hash if job.arm != "personal" else None,
                                               "personal_rows_sha256": person_hash})
    return record, scores, existed


def score_batches(exp, fold, role, schedule, work, models, fingerprint, workers):
    pool = exp.general_pool(fold)[TRAIN_COLUMNS]
    pool_hash = frame_digest(pool, TRAIN_COLUMNS)
    people = exp.eligible(fold, role)
    fit = partial(run_one, exp=exp, pool=pool, pool_hash=pool_hash, people=people,
                  role=role, work=work, models=models, fingerprint=fingerprint)
    frames, entries = [], []
    with ThreadPoolExecutor(max_workers=workers) as executor:
        for index, (record, flags, reused) in enumerate(executor.map(fit, schedule), 1):
            entries.append({"record": record, "reused": reused})
            if record["fit"]["arm"] == "general":
                frames.extend(flags.assign(days=n) for n in data.HISTORIES)
            else:
                frames.append(flags)
            if index % 50 == 0 or index == len(schedule):
                print(f"{role} fold {fold}: {index}/{len(schedule)} completed fits", flush=True)
    return frames, entries, pool_hash


def fit_inventory(entries):
    return {
        "fits": len(entries), "resumed": sum(i["reused"] for i in entries),
        "new": sum(not i["reused"] for i in entries),
        "fit_seconds": sum(i["record"]["fit_seconds"] for i in entries),
        "peak_rss_bytes": max((i["record"]["process_peak_rss_bytes"] for i in entries), default=0),
        "model_bytes": sum(i["record"]["model_bytes"] for i in entries),
        "by_arm": dict(Counter(i["record"]["fit"]["arm"] for i in entries)),
    }


def save_scores(path, scores):
    jobs.write_atomic(path, lambda tmp: scores.to_csv(tmp, index=False, float_format="%.17g",
                      compression={"method": "gzip", "mtime": 0}))


def frozen_policy(path, fingerprint, manifest):
    receipt = data.read_json(path.with_name("selection.sha256.json"))
    data.require(receipt["sha256"] == sha256_file(path), "Frozen validation policy hash differs")
    freeze = data.read_json(path)
    data.require(freeze["manifest_sha256"] == fingerprint, "Selection belongs to a different run")
    policies = {p["fold"]: p for p in freeze["policies"]}
    data.require(set(policies) == {1, 2, 3}, "Selections for all three folds must precede outer work")
    for key, expected in freeze["validation_files"].items():
        data.require(sha256_file(path.parent / key) == expected, "Frozen validation evidence differs")
    data.require(freeze["inventory"]["fits"] == len(manifest["validation_jobs"]), "Incomplete inner fits")
    return freeze, policies, receipt["sha256"]


def validate(exp, schedule, work, models, fingerprint, workers):
    began = perf_counter()
    stage = work / "validation"
    policies, entries, general, evidence = [], [], {}, {}
    for fold, tasks in schedule.items():
        frames, records, pool_hash = score_batches(exp, fold, "validation", tasks, stage,
                                                   models, fingerprint, workers)
        predictions = pd.concat(frames, ignore_index=True)
        fold_file = f"fold_{fold}_scores.csv.gz"
        save_scores(stage / fold_file, predictions)
        evidence[fold_file] = sha256_file(stage / fold_file)
        policy = metrics.select_policy(predictions, exp.memberships[fold]["validation"], fold)
        data.require(policy["ratio"] is not None and all(v is not None for v in policy["thresholds"].values()),
                     "Inner validation cannot define every fold policy")
        kept = predictions.loc[~predictions.arm.eq("weighted") | predictions.ratio.eq(policy["ratio"])]
        metrics.validate_prediction_keys(kept, {(fold, uid): p.test
                                                 for uid, p in exp.eligible(fold, "validation").items()})
        policies.append(policy)
        entries.extend(records)
        general_record = next(row["record"] for row in records if row["record"]["fit"]["arm"] == "general")
        general[str(fold)] = {"pool_sha256": pool_hash, "model_sha256": general_record["model_sha256"],
                              "record_sha256": sha256_file(stage / "records" / f"{jobs.Fit(fold, 'general').key}.json")}
    path = stage / "selection.json"
    envelope = {"manifest_sha256": fingerprint, "policies": policies,
                "general": general, "validation_files": evidence, "inventory": fit_inventory(entries),
                "wall_seconds": perf_counter() - began, "frozen_utc": datetime.now(timezone.utc).isoformat()}
    jobs.write_json(path, envelope)
    jobs.write_json(path.with_name("selection.sha256.json"), {"sha256": sha256_file(path)})
    print("Full inner validation frozen for all three folds", flush=True)


def outer(exp, freeze, policies, work, models, fingerprint, selection_hash, workers):
    began = perf_counter()
    stage = work / "outer"
    schedule = schedule_for(exp, "test", policies)
    config = {"run_manifest_sha256": fingerprint, "selection_sha256": selection_hash,
              "jobs": [asdict(job) for tasks in schedule.values() for job in tasks]}
    stage.mkdir(exist_ok=True)
    outer_manifest = jobs.open_manifest(stage, config)
    entries, evidence = [], {}
    for fold, tasks in schedule.items():
        kept = freeze["general"][str(fold)]
        pool = exp.general_pool(fold)[TRAIN_COLUMNS]
        model_path = models / f"{jobs.Fit(fold, 'general').key}.joblib"
        record_path = work / "validation/records" / f"{jobs.Fit(fold, 'general').key}.json"
        data.require(frame_digest(pool, TRAIN_COLUMNS) == kept["pool_sha256"]
                     and sha256_file(model_path) == kept["model_sha256"]
                     and sha256_file(record_path) == kept["record_sha256"],
                     "General pool, record or model differs from the frozen inner phase")
        main = joblib.load(model_path)
        base = pd.concat([jobs.score_week(main, fold, uid, p.test, data.HISTORIES[0], "general")
                          for uid, p in exp.eligible(fold, "test").items()], ignore_index=True)
        frames, records, pool_hash = score_batches(exp, fold, "test", tasks, stage,
                                                   models, outer_manifest, workers)
        data.require(pool_hash == kept["pool_sha256"], "Weighted pool differs from General")
        predictions = pd.concat([*(base.assign(days=n) for n in data.HISTORIES), *frames], ignore_index=True)
        predictions["threshold"] = predictions.arm.map(policies[fold]["thresholds"])
        predictions["prediction"] = predictions.score.ge(predictions.threshold).astype(int)
        file = f"fold_{fold}_predictions.csv.gz"
        save_scores(stage / file, predictions)
        evidence[file] = sha256_file(stage / file)
        entries.extend(records)
    result = {"manifest_sha256": outer_manifest, "selection_sha256": selection_hash,
              "prediction_files": evidence, "inventory": fit_inventory(entries),
              "general_reused_for_outer": 3, "wall_seconds": perf_counter() - began}
    jobs.write_json(stage / "complete.json", result)


def prepare_audit(exp, work):
    path = work / "timing" / "integrity.json"
    files = (path.with_name("rows.csv.gz"), path.with_name("participants.json"))
    if path.exists():
        data.require(data.read_json(path) == {p.name: sha256_file(p) for p in files}, "Timing audit hash differs")
    else:
        jobs.write_split_audit(exp, work)
        jobs.write_json(path, {p.name: sha256_file(p) for p in files})


def run(phase, name, workers, exp, cohort, audit_seconds):
    work, models = jobs.WORK_ROOT / name, jobs.MODEL_ROOT / name
    schedule = schedule_for(exp, "validation")
    audit = preflight(exp, cohort)
    config = configuration(exp, audit, schedule)
    with jobs.exclusive_run(work):
        data.require((work / "manifest.json").exists() or not models.exists(), "Orphan model directory")
        fingerprint = jobs.open_manifest(work, config)
        prepare_audit(exp, work)
        source_check = work / "preflight.json"
        if not source_check.exists():
            jobs.write_json(source_check, {"manifest_sha256": fingerprint, "source_audit_seconds": audit_seconds,
                                           "workers": workers, "coverage": cohort})
        selection = work / "validation/selection.json"
        if phase in ("full", "validate") and not selection.with_name("selection.sha256.json").exists():
            data.require(not (work / "outer").exists(), "Outer stage exists before frozen validation")
            validate(exp, schedule, work, models, fingerprint, workers)
        freeze, policies, selection_hash = frozen_policy(selection, fingerprint, config)
        if phase in ("full", "outer") and not (work / "outer/complete.json").exists():
            outer(exp, freeze, policies, work, models, fingerprint, selection_hash, workers)
        if phase in ("full", "report"):
            from .personalization_report import publish

            publish(exp, freeze, policies, selection_hash, work, models, PUBLIC / name, BOOTSTRAP)
        data.require(protected_files() == audit["protected_files"], "An earlier experiment changed")
