"""Audit V1 personalization or run a bounded, inner-validation-only smoke test."""

import argparse
from collections import Counter
from contextlib import contextmanager
from dataclasses import asdict, dataclass
import fcntl
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import re
import resource
from tempfile import NamedTemporaryFile
from time import perf_counter

import joblib
import numpy as np
import pandas as pd

from . import personalization_data as data
from . import personalization_metrics as evaluation
from .dataset_v1 import sha256_file, V1_FEATURES
from .tree_models import XGBoostModel

WORK_ROOT = Path("data/processed/paper_experiments/personalization_v1")
MODEL_ROOT = Path("models/paper_experiments/personalization_v1")
SMOKE_USERS = 2


@dataclass(frozen=True)
class Fit:
    fold: int
    arm: str
    uid: str | None = None
    days: int | None = None
    ratio: float | None = None

    @property
    def key(self):
        return f"fold_{self.fold}/{self.arm}_{self.uid or 'pool'}_{self.days or 0}_{self.ratio or 0:g}"


def fit_schedule(fold, participants, ratios):
    """Generate only trainable participant jobs for a frozen population."""
    for uid, participant in sorted(participants.items()):
        for days in data.HISTORIES:
            personal_reason, weighted_reason = data.model_availability(participant.history[days])
            if personal_reason is None:
                yield Fit(fold, "personal", uid, days)
            if weighted_reason is None:
                for ratio in ratios:
                    yield Fit(fold, "weighted", uid, days, ratio)


def fit_inputs(job, pool, person, membership, role, *, allow_missing_members=False):
    """Enforce both participant provenance and sample-weight index identity."""
    owners, eligible = set(pool.uuid), set(membership["training"])
    unchanged = owners <= eligible if allow_missing_members else owners == eligible
    data.require(bool(owners) and unchanged
                 and not pool.duplicated(data.KEYS).any(), "General pool is not the frozen training cohort")
    if job.arm == "general":
        data.require(job.uid is None and person is None, "General may only use the general pool")
        return pool, None
    data.require(role in ("validation", "test") and job.uid in membership[role]
                 and person is not None and set(person.uuid) == {job.uid}
                 and job.uid not in set(pool.uuid), "Personal history belongs to a different participant or role")
    data.require(job.arm in ("personal", "weighted"), "Unknown personal model arm")
    personal_reason, weighted_reason = data.model_availability(person)
    reason = weighted_reason if job.arm == "weighted" else personal_reason
    data.require(reason is None, f"Personal history is unavailable: {reason}")
    if job.arm == "personal":
        return person, None
    ratio = job.ratio
    data.require(ratio in evaluation.RATIOS, "Undeclared sample-weight ratio")
    train = pd.concat((pool, person), ignore_index=True)
    general_weight = 1 / (1 + ratio)
    weights = pd.Series(np.r_[np.full(len(pool), general_weight),
                              np.full(len(person), ratio * len(pool) * general_weight / len(person))],
                        index=train.index)
    data.require(weights.index.equals(train.index) and train.iloc[:len(pool)].equals(pool.reset_index(drop=True))
                 and train.iloc[len(pool):].reset_index(drop=True).equals(person.reset_index(drop=True)),
                 "Weighted row order differs")
    np.testing.assert_allclose([weights.sum(), weights.iloc[len(pool):].sum() / weights.iloc[:len(pool)].sum()],
                               [len(pool), ratio], rtol=1e-12, atol=0)
    return train, weights


def cohort_report(exp):
    counts = Counter(p.reason or "eligible" for p in exp.participants.values())
    people = [p for p in exp.participants.values() if p.reason is None]
    common = [p for p in people if all(data.model_availability(p.history[n])[0] is None
                                      for n in data.HISTORIES)]
    folds = {}
    for fold in exp.memberships:
        result = {"general_fits": 1, "general_rows": len(exp.general_pool(fold)), "roles": {}}
        for role, ratios in (("validation", evaluation.RATIOS), ("test", (None,))):
            eligible = exp.eligible(fold, role)
            # Count with a placeholder for the one externally applied frozen ratio.
            jobs = list(fit_schedule(fold, eligible, ratios))
            by_days = {}
            for days in data.HISTORIES:
                cell = [job for job in jobs if job.days == days]
                by_days[str(days)] = {
                    "personal": sum(job.arm == "personal" for job in cell),
                    "weighted_by_ratio": {str(r): sum(job.arm == "weighted" and job.ratio == r for job in cell)
                                          for r in ratios},
                }
            result["roles"][role] = {"eligible": len(eligible), "fits": len(jobs), "by_days": by_days}
        result["total_fits"] = 1 + sum(role["fits"] for role in result["roles"].values())
        folds[str(fold)] = result
    return {
        "eligibility": dict(counts), "timing": exp.timing, "test_pairs": sum(len(p.test) for p in people),
        "common_three_arm_users": len(common), "common_three_arm_test_pairs": sum(len(p.test) for p in common),
        "exclusions_by_band": {band: dict(sum((Counter(p.exclusions.get(band, {})) for p in people), Counter()))
                               for band in ("test", *(f"history_{n}" for n in data.HISTORIES))},
        "histories": {str(n): {"rows": sum(len(p.history[n]) for p in people),
                               "personal": dict(Counter(data.model_availability(p.history[n])[0] or "available"
                                                        for p in people)),
                               "weighted": dict(Counter(data.model_availability(p.history[n])[1] or "available"
                                                        for p in people))}
                      for n in data.HISTORIES},
        "folds": folds, "total_fits": sum(fold["total_fits"] for fold in folds.values()),
    }


def score_week(model, fold, uid, week, days, arm, ratio=None):
    data.require(not week.empty and set(week.uuid) == {uid}, "Score the intended participant's week only")
    scores = model.predict_scores(week[data.FEATURES]).astype(float)
    frame = pd.DataFrame({"fold": fold, "uuid": uid, "days": days, "arm": arm, "ratio": ratio,
                         "w_start_s": week.w_start_s.to_numpy(), "y": week[data.TARGET].astype(int).to_numpy(),
                         "score": scores})
    if "w_start_ms" in week:
        for key in ("w_start_ms", "target_start_ms", "target_end_ms", "prediction_local_day"):
            frame[key] = week[key].to_numpy()
    return frame


def comparison_reports(exp, predictions):
    """Summarize each comparison on a declared roster, including the primary AP."""
    roster = {(f, uid): p for f in exp.memberships for uid, p in exp.eligible(f, "test").items()}
    expected = {key: p.test for key, p in roster.items()}
    evaluation.validate_prediction_keys(predictions, expected)
    observed = set(predictions[["fold", "uuid", "days", "arm"]].itertuples(index=False, name=None))
    declared = {(fold, uid, n, arm) for (fold, uid), p in roster.items() for n in data.HISTORIES
                for arm, reason in zip(evaluation.ARMS, (None, *data.model_availability(p.history[n])))
                if reason is None}
    data.require(observed == declared, "Outer prediction coverage differs from the frozen roster")
    participants, summaries = evaluation.summarize_predictions(predictions)
    common = {key for key, p in roster.items() if all(data.model_availability(p.history[n])[0] is None
                                                    for n in data.HISTORIES)}
    participant_keys = pd.MultiIndex.from_frame(predictions[["fold", "uuid"]])
    common_rows = predictions.loc[participant_keys.isin(common)]
    common_metrics, common_summary = evaluation.summarize_predictions(common_rows)
    contrasts = {f"{n}:{arm}-{reference}:{metric}": (metric, [(n, arm, 1), (n, reference, -1)])
                 for n in data.HISTORIES for metric in evaluation.METRICS
                 for arm, reference in (("weighted", "general"), ("personal", "general"), ("weighted", "personal"))}
    contrasts["change_1_to_14_weighted_minus_general_ap"] = (
        "ap", [(14, "weighted", 1), (14, "general", -1), (1, "weighted", -1), (1, "general", 1)])
    by_history = {}
    for n in data.HISTORIES:
        keys = {key for key, p in roster.items() if data.model_availability(p.history[n])[0] is None}
        rows = predictions.loc[predictions.days.eq(n) & participant_keys.isin(keys)]
        by_history[str(n)] = evaluation.summarize_predictions(rows)[1]
    return {"coverage": len(roster), "coverage_summary": summaries, "three_arm_by_history": by_history,
            "three_arm_common_summary": common_summary,
            "three_arm_common_contrasts": evaluation.paired_intervals(common_metrics, contrasts),
            "available_pair_contrasts": evaluation.paired_intervals(participants, contrasts),
            "primary": "14:weighted-general:ap"}


def write_atomic(path, writer):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, prefix=f".{path.name}.", delete=False) as handle:
        temp = Path(handle.name)
    try:
        writer(temp)
        with temp.open("rb") as handle:
            os.fsync(handle.fileno())
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def write_json(path, value):
    write_atomic(path, lambda tmp: tmp.write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n"))


@contextmanager
def exclusive_run(work):
    work.mkdir(parents=True, exist_ok=True)
    with (work / ".lock").open("a+b") as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise ValueError("Another process already owns this run") from error
        yield


def open_manifest(work, config):
    path = work / "manifest.json"
    if path.exists():
        data.require(data.read_json(path) == config, "Resume refused: configuration or source hashes changed")
    else:
        data.require(not any(p.name != ".lock" for p in work.iterdir()), "Run contents exist without a manifest")
        write_json(path, config)
    return sha256_file(path)


def write_split_audit(exp, work):
    """Retain row times and reasons locally, with no features or label values."""
    bands = [rows.assign(band=band) for p in exp.participants.values() for band, rows in p.row_audit.items()]
    audit = pd.concat(bands, ignore_index=True)
    write_atomic(work / "timing" / "rows.csv.gz", lambda tmp: audit.to_csv(
        tmp, index=False, compression={"method": "gzip", "mtime": 0}))
    exclusions = {uid: {"cohort_reason": p.reason, "bands": p.exclusions,
                        "availability": {n: dict(zip(("personal", "weighted"), data.model_availability(h)))
                                         for n, h in p.history.items()}}
                  for uid, p in exp.participants.items()}
    write_json(work / "timing" / "participants.json", exclusions)


def run_fit(job, pool, person, membership, weeks, settings, work, models, fingerprint,
            *, role="validation", provenance=None, allow_missing_members=False):
    data.require(role in ("validation", "test") and set(weeks) <= set(membership.get(role, weeks)),
                 "Scoring participants are outside the declared role")
    record_path = work / "records" / f"{job.key}.json"
    model_path = models / f"{job.key}.joblib"
    score_path = work / "predictions" / f"{job.key}.csv.gz"
    if record_path.exists():
        record = data.read_json(record_path)
        data.require(record["manifest_sha256"] == fingerprint and record["fit"] == asdict(job)
                     and record.get("provenance") == provenance
                     and sha256_file(model_path) == record["model_sha256"]
                     and sha256_file(score_path) == record["scores_sha256"], "Checkpoint integrity check failed")
        return record, pd.read_csv(score_path, converters={"score": float})
    started = perf_counter()
    train, weights = fit_inputs(job, pool, person, membership, role, allow_missing_members=allow_missing_members)
    prepared = perf_counter()
    model = XGBoostModel(features=V1_FEATURES, **settings)
    model.fit(train[data.FEATURES], train[data.TARGET].astype(int), sample_weight=weights)
    if allow_missing_members:
        imputer = model.pipeline_.named_steps["imputer"]
        frame = train[data.FEATURES]
        np.testing.assert_allclose(imputer.statistics_, frame.median().fillna(0), atol=0, rtol=0)
        np.testing.assert_array_equal(imputer.indicator_.features_, np.flatnonzero(frame.isna().any()))
    fitted = perf_counter()
    score_parts = []
    for uid, p in weeks.items():
        days = (data.HISTORIES[0],) if job.arm == "general" else (job.days,)
        for n in days:
            score_parts.append(score_week(model, job.fold, uid, p.test, n, job.arm, job.ratio))
    scores = pd.concat(score_parts, ignore_index=True)
    scored = perf_counter()
    write_atomic(model_path, lambda tmp: joblib.dump(model, tmp))
    restored = joblib.load(model_path)
    for uid, p in weeks.items():
        np.testing.assert_array_equal(restored.predict_scores(p.test[data.FEATURES]), scores.loc[scores.uuid.eq(uid), "score"])
    write_atomic(score_path, lambda tmp: scores.to_csv(tmp, index=False, float_format="%.17g",
                                                      compression={"method": "gzip", "mtime": 0}))
    record = {
        "fit": asdict(job), "manifest_sha256": fingerprint, "model_sha256": sha256_file(model_path),
        "scores_sha256": sha256_file(score_path), "rows": len(train),
        "general_rows": len(pool) if job.arm != "personal" else 0,
        "personal_rows": len(person) if person is not None else 0,
        "prepare_seconds": prepared - started, "fit_seconds": fitted - prepared, "score_seconds": scored - fitted,
        "checkpoint_seconds": perf_counter() - scored, "model_bytes": model_path.stat().st_size,
        "prediction_bytes": score_path.stat().st_size,
        "process_peak_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        * (1 if platform.system() == "Darwin" else 1024),
    }
    if provenance is not None:
        record["provenance"] = provenance
    write_json(record_path, record)
    return record, scores


def smoke(exp, cohort, work, models, audit_seconds):
    validation = {}
    for fold in exp.memberships:
        eligible = exp.eligible(fold, "validation")
        validation[fold] = dict(list((uid, p) for uid, p in eligible.items()
                                     if all(data.model_availability(p.history[n])[0] is None
                                            for n in data.HISTORIES))[:SMOKE_USERS])
        data.require(len(validation[fold]) == SMOKE_USERS, "Not enough predefined inner participants")
    fixed = exp.sources["fixed_xgboost"]
    for overrides in exp.settings.values():
        data.require(XGBoostModel(features=V1_FEATURES, **overrides).params == fixed | overrides,
                     "Current XGBoost defaults differ from original V1 settings")
    schedule = {fold: [Fit(fold, "general"), *fit_schedule(fold, people, evaluation.RATIOS)]
                for fold, people in validation.items()}
    config = {
        "mode": "inner_validation_smoke", "target": data.TARGET, "features": data.FEATURES,
        "archive": "historical", "sources": exp.sources,
        "software": {package: importlib.metadata.version(package)
                     for package in ("numpy", "pandas", "scikit-learn", "xgboost", "joblib")},
        "python": platform.python_version(), "settings": {str(k): fixed | v for k, v in exp.settings.items()},
        "producer": {str(path): sha256_file(path) for path in (Path(__file__), Path(data.__file__),
                     Path(evaluation.__file__), Path("src/models/tree_models.py"),
                     Path("src/models/features.py"), Path("src/models/baselines.py"),
                     Path("src/models/category_targets.py"), Path("src/models/category_target_experiment.py"),
                     Path("src/models/threshold_exploration.py"))},
        "jobs": [asdict(job) for jobs in schedule.values() for job in jobs],
        "threshold_grid": list(evaluation.DECISION_GRID), "daily_minimum": data.DAILY_MINIMUM,
        "personal_minimum": data.PERSONAL_MINIMUM, "histories": list(data.HISTORIES), "test_days": data.TEST_DAYS,
    }
    selections, records = [], []
    with exclusive_run(work):
        data.require((work / "manifest.json").exists() or not models.exists(),
                     "Model directory already exists without a matching run")
        fingerprint = open_manifest(work, config)
        audit_path = work / "timing" / "integrity.json"
        audit_files = [work / "timing" / name for name in ("rows.csv.gz", "participants.json")]
        if audit_path.exists():
            data.require(data.read_json(audit_path) == {p.name: sha256_file(p) for p in audit_files},
                         "Timing checkpoint integrity check failed")
        else:
            write_split_audit(exp, work)
            write_json(audit_path, {p.name: sha256_file(p) for p in audit_files})
        for fold, people in validation.items():
            pool = exp.general_pool(fold)
            parts = []
            for job in schedule[fold]:
                participant = people.get(job.uid)
                person = participant.history[job.days] if participant is not None else None
                weeks = {job.uid: participant} if participant is not None else people
                record, scores = run_fit(job, pool, person, exp.memberships[fold], weeks,
                                         exp.settings[fold], work, models, fingerprint)
                records.append(record)
                if job.arm == "general":
                    parts.extend(scores.assign(days=n) for n in data.HISTORIES)
                else:
                    parts.append(scores)
            all_scores = pd.concat(parts, ignore_index=True)
            policies = evaluation.select_policy(all_scores, exp.memberships[fold]["validation"], fold)
            data.require(policies["ratio"] is not None and all(v is not None for v in policies["thresholds"].values()),
                         "Small validation sample did not define every selection")
            chosen = all_scores.loc[~all_scores.arm.eq("weighted") | all_scores.ratio.eq(policies["ratio"])].copy()
            chosen["prediction"] = (chosen.score >= chosen.arm.map(policies["thresholds"])).astype(int)
            evaluation.validate_prediction_keys(chosen, {(fold, uid): p.test for uid, p in people.items()})
            selections.append(policies)
            print(f"Fold {fold}: {len(schedule[fold])} fits verified on inner-only smoke sample", flush=True)
        summary = {"manifest_sha256": fingerprint, "coverage": cohort, "recorded_fits": len(records),
                   "source_audit_seconds": audit_seconds,
                   "timing_checkpoint_sha256": sha256_file(audit_path),
                   "smoke_users_by_fold": {str(f): len(p) for f, p in validation.items()},
                   "selection": selections, "measurements": cost_summary(records, cohort)}
        write_json(work / "smoke_summary.json", summary)
    return summary["measurements"]


def cost_summary(records, cohort):
    elapsed = ("prepare_seconds", "fit_seconds", "score_seconds", "checkpoint_seconds")
    sample = pd.DataFrame([r | r["fit"] for r in records])
    sample["measured_seconds"] = sample[list(elapsed)].sum(axis=1)
    seconds, upper, model_bytes, prediction_bytes = 0., 0., 0, 0
    for fold, result in cohort["folds"].items():
        general = sample.loc[sample.fold.eq(int(fold)) & sample.arm.eq("general")].iloc[0]
        seconds += general.measured_seconds
        upper += general.measured_seconds
        model_bytes += general.model_bytes
        validation_users = result["roles"]["validation"]["eligible"]
        test_users = result["roles"]["test"]["eligible"]
        prediction_bytes += general.prediction_bytes * (validation_users + test_users) / SMOKE_USERS
        for role in result["roles"].values():
            for days, counts in role["by_days"].items():
                for arm, count in (("personal", counts["personal"]), ("weighted", sum(counts["weighted_by_ratio"].values()))):
                    measured = sample.loc[sample.fold.eq(int(fold)) & sample.days.eq(int(days)) & sample.arm.eq(arm)]
                    seconds += count * measured.measured_seconds.median()
                    upper += count * measured.measured_seconds.max()
                    model_bytes += count * measured.model_bytes.median()
                    prediction_bytes += count * measured.prediction_bytes.median()
    return {
        "total_fit_seconds": float(sample.fit_seconds.sum()),
        "by_arm": {arm: {"fits": len(part), "fit_seconds": float(part.fit_seconds.sum()),
                         "min_fit_seconds": float(part.fit_seconds.min()), "max_fit_seconds": float(part.fit_seconds.max())}
                   for arm, part in sample.groupby("arm")},
        "total_recorded_seconds": float(sample.measured_seconds.sum()),
        "peak_process_rss_bytes": int(sample.process_peak_rss_bytes.max()),
        "smoke_model_bytes": int(sample.model_bytes.sum()), "smoke_prediction_bytes": int(sample.prediction_bytes.sum()),
        "estimate_serial_seconds": float(seconds), "estimate_serial_slow_sample_seconds": float(upper),
        "estimate_model_bytes": int(model_bytes),
        "estimate_prediction_bytes": int(prediction_bytes),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("audit", "smoke", "validate", "outer", "report", "full"))
    parser.add_argument("--run-name")
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()
    if args.phase != "audit" and not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]*", args.run_name or ""):
        parser.error("this phase requires a simple --run-name")
    if args.workers < 1:
        parser.error("--workers must be positive")
    start = perf_counter()
    exp = data.load_experiment()
    cohort = cohort_report(exp)
    audit_seconds = perf_counter() - start
    print(f"Source audit: {audit_seconds:.2f}s", flush=True)
    if args.phase == "audit":
        print(json.dumps(cohort, indent=2))
    elif args.phase == "smoke":
        print(json.dumps(smoke(exp, cohort, WORK_ROOT / args.run_name, MODEL_ROOT / args.run_name, audit_seconds), indent=2))
    else:
        from .personalization_full import run

        run(args.phase, args.run_name, args.workers, exp, cohort, audit_seconds)


if __name__ == "__main__":
    main()
