"""Export and verify the frozen paper experiment predictions without running models."""

from collections import Counter
from contextlib import contextmanager
import fcntl
import hashlib
import hmac
import json
from pathlib import Path
import os
import secrets
import stat
import subprocess
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

from .dataset_v1 import load_v1, sha256_file
from .personalization_data import DAY, FEATURES, HISTORIES, PERSONAL_MINIMUM, WIN_S, require, verify_memberships
from .personalization_experiment import Fit, write_atomic, write_json
from .personalization_metrics import METRICS


PROCESSED = Path("data/processed")
PAPER = PROCESSED / "paper_experiments"
PRIVATE = PAPER / ".prediction_delivery_private"
DELIVERY = PAPER / "prediction_delivery_v1"
V1_DATA = PROCESSED / "dataset_v1"
V1_LOCAL = PROCESSED / "model_refinement_dataset_v1"
V1_MODELS = Path("models/refinement_dataset_v1")
V1_REPORT = Path("reports/model_refinement_dataset_v1/results.json")
CATEGORY = Path("paper_experiments/target_definition/category_v2_xgboost")
CATEGORY_LOCAL = PROCESSED / CATEGORY
CATEGORY_MODELS = Path("models") / CATEGORY
CATEGORY_REPORT = Path("reports") / CATEGORY / "results.json"
TARGETS = CATEGORY_LOCAL.parent / "labels_category_v2"
PERSONAL = Path("paper_experiments/personalization_v1/full-20261206")
PERSONAL_LOCAL = PROCESSED / PERSONAL
PERSONAL_MODELS = Path("models") / PERSONAL
PERSONAL_REPORT = Path("reports") / PERSONAL
KEYS = ["uuid", "w_start_s"]
ARMS = {"general": "General", "personal": "Personal-only", "weighted": "Weighted"}
ELIGIBILITY_FLAGS = dict(zip(ARMS, ("general_available", "personal_only_available",
                                    "weighted_available"), strict=True))
TARGET = "y_next_any"
ALTERNATE = TARGET + "_category_v2"
MAIN_COLUMNS = ["participant_id", "fold", "probability", "y_true"]
PERSONAL_COLUMNS = ["participant_id", "fold", "window_id", "model", "history_days",
                    "probability", "y_true", "threshold", "common_cohort"]
DAY_COLUMNS = ["participant_id", "fold", "n_participant_days"]
ELIGIBILITY_COLUMNS = ["participant_id", "fold", "history_days", *ELIGIBILITY_FLAGS.values(),
                       "common_cohort", "n_test_windows", "personal_only_unavailable_reason",
                       "weighted_unavailable_reason"]
V1_EXPORT = "xgboost_v1_test_predictions.csv"
CATEGORY_EXPORT = "xgboost_category_v2_test_predictions.csv"
PERSONAL_EXPORT = "xgboost_personalization_v1_test_predictions.csv"
MAIN_DAYS = "xgboost_participant_day_counts.csv"
PERSONAL_DAYS = "personalization_participant_day_counts.csv"
ELIGIBILITY = "personalization_participant_eligibility.csv"
FP_DAY = "false_alerts_per_evaluated_participant_local_day"
MAIN_DAY_COUNT = "evaluated_participant_local_days"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def require_hashes(files):
    for path, digest in files.items():
        require(sha256_file(Path(path)) == digest, "A recorded source fingerprint differs")


def snapshot():
    roots = (V1_DATA, V1_LOCAL, V1_MODELS, V1_REPORT.parent, PAPER / "target_definition",
             PERSONAL_LOCAL.parent, PERSONAL_MODELS.parent, PERSONAL_REPORT.parent,
             Path("models/paper_experiments/target_definition"), Path("models/mobile"),
             Path("src/data/mobile_phone_use"))
    paths = [path for root in roots for path in root.rglob("*")
             if path.is_file() and path.name not in {".DS_Store", ".lock"}
             and "__pycache__" not in path.parts]
    paths.extend(map(Path, ("src/data/mpu_pipeline.py", "src/data/Beyond Interruptibility.pdf",
                            "documents/model_refinement_test_submission.pdf", "models/.gitkeep")))
    return {str(path): sha256_file(path) for path in paths}


def check_raw_cohort(roster, sources, expected):
    digest = hashlib.sha256()
    for uid in sorted(roster):
        name = f"{uid}.csv"
        path = str(Path("src/data/mobile_phone_use/data") / name)
        digest.update(f"{name}\t{sources[path]}\n".encode())
    require(digest.hexdigest() == expected, "Frozen raw cohort differs")


def score_table(path):
    rows = pd.read_csv(path, dtype={"score": str})
    binary_scores(rows.y, rows.score)
    return rows


def binary_scores(labels, probabilities):
    scores = probabilities.astype(float)
    require(labels.isin([0, 1]).all() and np.isfinite(scores).all()
            and scores.between(0, 1).all(), "Invalid binary labels or probabilities")
    return scores


def compare(found, recorded):
    """Reconcile counts exactly and rates at floating-point precision, including nulls."""
    if isinstance(found, dict):
        for key, value in found.items():
            compare(value, recorded[key])
    elif isinstance(found, (list, tuple)):
        require(len(found) == len(recorded), "Recorded list lengths differ")
        for value, expected in zip(found, recorded, strict=True):
            compare(value, expected)
    elif isinstance(found, (float, np.floating)):
        require(recorded is not None and abs(found - recorded) <= 1e-12, "Recorded metric differs")
    else:
        require(found == recorded, "Recorded count, definition or selection differs")


def v1_category_sources(source_hashes):
    v1_report = read_json(V1_REPORT)
    category_report = read_json(CATEGORY_REPORT)
    label_summary = read_json(TARGETS / "summary.json")
    table, coverage, manifest = load_v1(V1_DATA, Path("src/data/mpu_pipeline.py"))
    require(coverage == v1_report["coverage"] == label_summary["cohort"]
            and manifest == v1_report["data_manifest"] == label_summary["dataset_manifest"]
            and v1_report["features"] == category_report["features"] == FEATURES,
            "Common modeling rows, features or dataset fingerprints differ")
    details = read_json(V1_LOCAL / "local_details.json")
    membership_path = CATEGORY_LOCAL / "fold_memberships.json"
    require(details["splits"] == read_json(membership_path), "Frozen memberships differ")
    membership = verify_memberships(table, details["splits"])
    folds = {uid: fold for fold, roles in membership.items() for uid in roles["test"]}
    check_raw_cohort(folds, source_hashes, label_summary["raw_cohort_sha256"])

    alternate = pd.read_csv(TARGETS / "targets.csv.gz")
    modeling = table.merge(alternate, on=KEYS, validate="one_to_one", how="outer", indicator=True)
    require(modeling._merge.eq("both").all(), "Category_v2 has missing or foreign window keys")
    pd.testing.assert_frame_equal(modeling.set_index(KEYS)[FEATURES].sort_index(),
                                  table.set_index(KEYS)[FEATURES].sort_index())
    modeling = modeling.assign(fold=modeling.uuid.map(folds)).set_index([*KEYS, "fold"]).sort_index()

    selection_path = CATEGORY_MODELS / "selection.json"
    selection = read_json(selection_path)
    category_test = read_json(CATEGORY_LOCAL / "test_evaluation.json")
    require_hashes({selection_path: category_test["selection_sha256"],
                    membership_path: selection["memberships_sha256"],
                    TARGETS / "targets.csv.gz": selection["sources"]["targets_sha256"],
                    TARGETS / "summary.json": selection["sources"]["label_summary_sha256"]})
    require_hashes(selection["v1_protected_sha256"])
    require(selection["features"] == FEATURES and selection["target"] == ALTERNATE,
            "Category_v2 selection schema differs")
    category_file = CATEGORY_LOCAL / "test_predictions.csv.gz"
    require_hashes({category_file: category_test["test_predictions_sha256"]})
    require(category_report["verification"]["predictions_sha256"] == source_hashes[str(category_file)],
            "Category_v2 published and local prediction fingerprints differ")

    references = {r["fold"]: r for r in v1_report["fold_results"]
                  if r["model"] == "XGBoost" and r["policy"] == "validation_selected"}
    v1_cutoffs = {}
    for fold, statistics in references.items():
        model = read_json(V1_MODELS / f"fold_{fold}" / "xgboost.json")
        search, = (s for s in details["searches"] if s["fold"] == fold and s["model"] == "XGBoost")
        winner = max(search["candidates"], key=lambda r: (r["validation_metrics"]["f1"], -r["candidate"]))
        require(model["features"] == FEATURES and model["target"] == TARGET
                and model["overrides"] == winner["parameters"] == statistics["parameters"]
                and model["decision_threshold"] == winner["threshold"] == statistics["decision_threshold"],
                "V1 model, validation search and reported cutoff disagree")
        v1_cutoffs[fold] = model["decision_threshold"]
    category_cutoffs = {f["fold"]: f["threshold"] for f in selection["folds"]}
    require_hashes({CATEGORY_MODELS / f"fold_{f['fold']}.joblib": f["model_sha256"]
                    for f in selection["folds"]})
    require(v1_cutoffs == {1: .25, 2: .25, 3: .30}
            and category_cutoffs == {1: .30, 2: .30, 3: .25}, "Unexpected frozen cutoffs")

    oof = score_table(V1_LOCAL / "oof_predictions.csv")
    sources = {}
    for label, rows, target, cutoffs in (
        ("v1", oof.loc[oof.model.eq("XGBoost")], TARGET, v1_cutoffs),
        ("category_v2", score_table(category_file), ALTERNATE, category_cutoffs),
    ):
        rows = rows.rename(columns={"participant_id": "uuid"}).set_index(modeling.index.names).sort_index()
        require(rows.index.is_unique and rows.index.equals(modeling.index),
                "An OOF table does not cover every expected external window once")
        np.testing.assert_array_equal(rows.y, modeling[target])
        cutoff = rows.index.get_level_values("fold").map(cutoffs)
        np.testing.assert_array_equal(rows.score.astype(float).ge(cutoff), rows.prediction)
        sources[label] = rows.reset_index()

    original, changed = sources.values()
    transition = np.bincount(2 * original.y + changed.y, minlength=4).tolist()
    require(transition == [320287, 0, 12074, 29894], "Unexpected matched label transitions")
    for fold, expected in {1: (120764, 12652, 8842), 2: (120727, 13907, 9682),
                           3: (120764, 15409, 11370)}.items():
        left, right = original.loc[original.fold.eq(fold)], changed.loc[changed.fold.eq(fold)]
        require((len(left), int(left.y.sum()), int(right.y.sum())) == expected
                and left.uuid.nunique() == 110, "Unexpected main-experiment fold coverage")
    return sources, modeling, folds, (v1_cutoffs, category_cutoffs), {
        "v1": v1_report, "category": category_report, "references": references,
        "evaluation": category_test, "transitions": transition,
    }


def personalization_artifacts(source_hashes):
    work = PERSONAL_LOCAL
    manifest_path = work / "manifest.json"
    manifest = read_json(manifest_path)
    stage = work / "outer"
    outer_manifest = read_json(stage / "manifest.json")
    complete = read_json(stage / "complete.json")
    selection_path = work / "validation/selection.json"
    selection = read_json(selection_path)
    report = read_json(PERSONAL_REPORT / "results.json")
    timing = work / "timing"
    selection_hash = read_json(selection_path.with_suffix(".sha256.json"))["sha256"]
    require_hashes({manifest_path: selection["manifest_sha256"], selection_path: selection_hash,
                    stage / "manifest.json": complete["manifest_sha256"]})
    require_hashes(manifest["preflight"]["protected_files"])
    require_hashes(manifest["sources"]["files"])
    require_hashes({timing / name: sha for name, sha in read_json(timing / "integrity.json").items()})
    require_hashes({selection_path.parent / name: sha for name, sha in selection["validation_files"].items()})
    require_hashes({stage / name: sha for name, sha in complete["prediction_files"].items()})
    require(outer_manifest["run_manifest_sha256"] == selection["manifest_sha256"] == report["fingerprints"]["manifest"]
            and outer_manifest["selection_sha256"] == complete["selection_sha256"] == selection_hash
            == report["fingerprints"]["selection"]
            and complete["manifest_sha256"] == report["fingerprints"]["outer"]
            and sorted(complete["prediction_files"]) == [f"fold_{f}_predictions.csv.gz" for f in (1, 2, 3)]
            and manifest["features"] == FEATURES and manifest["target"] == TARGET
            and manifest["histories"] == list(HISTORIES) and manifest["test_days"] == 7
            and selection["policies"] == report["validation_selection"]
            and manifest["bootstrap"] == report["bootstrap"]
            and (report["bootstrap"]["repeats"], report["bootstrap"]["seed"]) == (10000, 42),
            "Full personalization run, selection or report fingerprints disagree")
    require(manifest["sources"]["raw"] == read_json(TARGETS / "summary.json")["raw_cohort_sha256"],
            "Personalization and Category_v2 refer to different raw cohorts")

    for role, stage_name, tasks, fingerprint in (
        ("validation", "validation", manifest["validation_jobs"], selection["manifest_sha256"]),
        ("test", "outer", outer_manifest["jobs"], complete["manifest_sha256"]),
    ):
        records = work / stage_name / "records"
        require(len(list(records.glob("*/*.json"))) == len(tasks), "Personalization checkpoint count differs")
        for spec in tasks:
            job = Fit(**spec)
            record = read_json(records / f"{job.key}.json")
            require(record["fit"] == spec and record["manifest_sha256"] == fingerprint
                    and record["provenance"]["role"] == role
                    and record["model_sha256"] == source_hashes[str(PERSONAL_MODELS / f"{job.key}.joblib")]
                    and record["scores_sha256"] == source_hashes[
                        str(work / stage_name / "predictions" / f"{job.key}.csv.gz")],
                    "A frozen personalization model or checkpoint differs")
    for fold, general in selection["general"].items():
        key = Fit(int(fold), "general").key
        require(general["model_sha256"] == source_hashes[str(PERSONAL_MODELS / f"{key}.joblib")]
                and general["record_sha256"] == source_hashes[str(work / "validation/records" / f"{key}.json")]
                and general["model_sha256"] != source_hashes[str(V1_MODELS / f"fold_{fold}/xgboost.joblib")],
                "Personalization General lineage disagrees")
    policies = {p["fold"]: p for p in selection["policies"]}
    require([(policies[f]["ratio"], *[policies[f]["thresholds"][arm] for arm in ARMS])
             for f in (1, 2, 3)] == [(.05, .25, .05, .25), (.01, .20, .05, .20), (.01, .20, .05, .20)],
            "Unexpected full personalization selection")
    frames = []
    for fold in (1, 2, 3):
        part = score_table(stage / f"fold_{fold}_predictions.csv.gz")
        require(set(part.fold) == {fold}, "Outer file has a different fold")
        frames.append(part)
    integrity = {"previous_protected_files": len(manifest["preflight"]["protected_files"]),
                 "frozen_personalization_fits": len(manifest["validation_jobs"]) + len(outer_manifest["jobs"])}
    return pd.concat(frames, ignore_index=True), report, policies, outer_manifest["jobs"], integrity


def personalization_coverage(rows, modeling, folds, policies, jobs, report):
    timing = PERSONAL_LOCAL / "timing"
    people = {uid: r["availability"] for uid, r in read_json(timing / "participants.json").items()
              if r["cohort_reason"] is None}
    require(len(people) == report["coverage"] == 163 and people.keys() <= folds.keys(),
            "Unexpected time-eligible roster")
    require(set(rows.days) == set(HISTORIES) and set(rows.arm) == set(ARMS)
            and rows.uuid.map(folds).eq(rows.fold).all() and set(rows.uuid) == people.keys()
            and not rows.duplicated([*KEYS, "days", "arm"]).any(), "Invalid personalization test roster or keys")
    for (fold, arm), part in rows.groupby(["fold", "arm"]):
        policy = policies[fold]
        require(part.threshold.eq(policy["thresholds"][arm]).all()
                and part.score.astype(float).ge(part.threshold).eq(part.prediction).all()
                and (part.ratio.eq(policy["ratio"]).all() if arm == "weighted" else part.ratio.isna().all()),
                "Outer predictions disagree with frozen choices")

    audit = pd.read_csv(timing / "rows.csv.gz", usecols=[*KEYS, "band", "reason",
                                                        "band_start_s", "information_cutoff_s"])
    weeks = audit.loc[audit.band.eq("test") & audit.reason.eq("kept") & audit.uuid.isin(people)]
    require(weeks.information_cutoff_s.sub(weeks.band_start_s).eq(7 * DAY).all()
            and weeks.groupby("uuid").band_start_s.nunique().eq(1).all()
            and not weeks.duplicated(KEYS).any(), "Certified forward test weeks differ")
    windows = weeks[KEYS].assign(fold=weeks.uuid.map(folds)).set_index([*KEYS, "fold"]).sort_index()
    windows[TARGET] = modeling[TARGET].reindex(windows.index)
    require(windows[TARGET].notna().all(), "A certified test window is absent from V1")
    windows = windows.reset_index()
    v1_labels = windows.set_index(KEYS)[TARGET]
    np.testing.assert_array_equal(rows.y, v1_labels.reindex(pd.MultiIndex.from_frame(rows[KEYS])))

    histories = audit.loc[audit.band.str.startswith("history_") & audit.reason.eq("kept") & audit.uuid.isin(people)]
    histories = histories.join(modeling[TARGET].droplevel("fold"), on=KEYS, validate="many_to_one")
    require(histories[TARGET].notna().all(), "A retained personal-history label is absent from V1")
    history_counts = histories.groupby(["uuid", "band"])[TARGET].agg(["size", "nunique"])
    roster = []
    expected_jobs = []
    for uid, by_history in people.items():
        require(set(by_history) == set(map(str, HISTORIES)), "Eligibility audit lacks a history condition")
        common = int(all(reason is None for cell in by_history.values() for reason in cell.values()))
        for days in HISTORIES:
            cell = by_history[str(days)]
            key = (uid, f"history_{days}")
            size, classes = history_counts.loc[key] if key in history_counts.index else (0, 0)
            weighted_reason = "no_samples" if size == 0 else "too_few_samples" if size < PERSONAL_MINIMUM else None
            personal_reason = weighted_reason or ("single_class" if classes == 1 else None)
            require(cell == {"personal": personal_reason, "weighted": weighted_reason},
                    "The recorded reason differs from the retained personal history")
            for arm, reason in cell.items():
                if reason is None:
                    ratio = policies[folds[uid]]["ratio"] if arm == "weighted" else None
                    expected_jobs.append(Fit(folds[uid], arm, uid, days, ratio))
            roster.append({"uuid": uid, "fold": folds[uid], "history_days": days, "general_available": 1,
                           "personal_only_available": int(cell["personal"] is None),
                           "weighted_available": int(cell["weighted"] is None), "common_cohort": common,
                           "personal_only_unavailable_reason": cell["personal"] or "",
                           "weighted_unavailable_reason": cell["weighted"] or ""})
    require(Counter(Fit(**spec) for spec in jobs) == Counter(expected_jobs), "Outer manifest and eligibility differ")
    roster = pd.DataFrame(roster)
    roster["n_test_windows"] = roster.uuid.map(windows.groupby("uuid").size())
    expected_cells = roster.melt(id_vars=["uuid", "fold", "history_days", "n_test_windows"],
                                 value_vars=list(ELIGIBILITY_FLAGS.values()), var_name="availability")
    expected_cells = expected_cells.loc[expected_cells.value.eq(1)].assign(
        arm=lambda f: f.availability.map({v: k for k, v in ELIGIBILITY_FLAGS.items()}))
    cells = ["uuid", "fold", "history_days", "arm"]
    observed = rows.rename(columns={"days": "history_days"}).groupby(cells).size()
    pd.testing.assert_series_equal(observed.sort_index(),
        expected_cells.set_index(cells).n_test_windows.sort_index(), check_names=False)

    general = rows.loc[rows.arm.eq("general")].pivot(index=KEYS, columns="days", values="score")
    require(general.notna().all().all() and general.eq(general[HISTORIES[0]], axis=0).all().all(),
            "General predictions differ across histories")
    common = roster.loc[roster.common_cohort.eq(1), "uuid"].unique()
    common_windows = windows.loc[windows.uuid.isin(common)]
    require((len(rows), len(windows), len(common), len(common_windows)) == (584671, 49947, 124, 38300)
            and int(windows[TARGET].sum()) == 5698
            and len(windows) == report["coverage_audit"]["test_pairs"]
            and len(common_windows) == report["coverage_audit"]["common_three_arm_test_pairs"],
            "Unexpected personalization record, window or common-cohort coverage")
    for days, (n_personal, n_weighted) in zip(HISTORIES, [(124, 160), (157, 163), (162, 163), (163, 163)]):
        cell = roster.loc[roster.history_days.eq(days)]
        require(tuple(cell[list(ELIGIBILITY_FLAGS.values())].sum()) == (163, n_personal, n_weighted),
                "Unexpected availability counts")
        for arm in ("personal", "weighted"):
            reason = "personal_only_unavailable_reason" if arm == "personal" else "weighted_unavailable_reason"
            reasons = cell[reason].replace("", "available").value_counts().to_dict()
            compare(reasons, report["coverage_audit"]["histories"][str(days)][arm])
    return roster, windows


def day_counts(windows):
    return (windows.assign(day=(windows.w_start_s + WIN_S) // DAY)
            .groupby(["uuid", "fold"], as_index=False).day.nunique()
            .rename(columns={"day": "n_participant_days"}))


@contextmanager
def private_workspace():
    PRIVATE.mkdir(mode=0o700, exist_ok=True)
    check_private(PRIVATE)
    lock = PRIVATE / ".lock"
    with os.fdopen(os.open(lock, os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW, 0o600), "w") as handle:
        check_private(lock)
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def check_private(path):
    metadata = path.lstat()
    require(not stat.S_ISLNK(metadata.st_mode) and metadata.st_uid == os.getuid()
            and not metadata.st_mode & 0o077, "A local delivery path is not owner-only")


def pseudonyms(folds, original, personal_windows):
    path = PRIVATE / "pseudonym.key"
    if not path.exists():
        require(not DELIVERY.exists(), "Cannot regenerate existing pseudonyms without the original key")
        write_atomic(path, lambda temp: temp.write_bytes(secrets.token_bytes(32)))
    check_private(path)
    secret = path.read_bytes()
    require(len(secret) == 32, "Invalid pseudonym key")

    def token(domain, uid, stamp=None):
        fields = [domain, uid] if stamp is None else [domain, uid, int(stamp)]
        message = json.dumps(fields, separators=(",", ":")).encode()
        return hmac.digest(secret, message, "sha256").hex()[:32]

    participants = {uid: "P" + token("participant-v1", uid) for uid in folds}
    order = [token("target-comparison-order-v1", uid, stamp)
             for uid, stamp in original[KEYS].itertuples(index=False, name=None)]
    windows = {(uid, stamp): "W" + token("personalization-window-v1", uid, stamp)
               for uid, stamp in personal_windows[KEYS].itertuples(index=False, name=None)}
    require(len(set(participants.values())) == len(folds) == 330
            and len(set(order)) == len(original)
            and len(set(windows.values())) == len(personal_windows), "A pseudonym or private sort key collided")
    return participants, np.argsort(order), windows


def export_tables(main, personal, roster, windows, folds):
    original = main["v1"]
    participants, order, window_ids = pseudonyms(folds, original, windows)

    def anonymize(frame):
        return frame.assign(participant_id=frame.uuid.map(participants))

    def prediction_fields(frame):
        return anonymize(frame).rename(columns={"score": "probability", "y": "y_true"})

    p = prediction_fields(personal).assign(
        window_id=[window_ids[key] for key in personal[KEYS].itertuples(index=False, name=None)],
        model=personal.arm.map(ARMS), history_days=personal.days,
        common_cohort=personal.uuid.map(roster.drop_duplicates("uuid").set_index("uuid").common_cohort))
    main_days = day_counts(original)
    pd.testing.assert_frame_equal(main_days, day_counts(main["category_v2"]))
    require(int(main_days.n_participant_days.sum()) == 8812, "Unexpected V1/Category_v2 day denominator")
    return {
        V1_EXPORT: prediction_fields(original).iloc[order][MAIN_COLUMNS],
        CATEGORY_EXPORT: prediction_fields(main["category_v2"]).iloc[order][MAIN_COLUMNS],
        PERSONAL_EXPORT: p.sort_values(["window_id", "history_days", "model"])[PERSONAL_COLUMNS],
        MAIN_DAYS: anonymize(main_days).sort_values("participant_id")[DAY_COLUMNS],
        PERSONAL_DAYS: anonymize(day_counts(windows)).sort_values("participant_id")[DAY_COLUMNS],
        ELIGIBILITY: anonymize(roster).sort_values(["participant_id", "history_days"])[ELIGIBILITY_COLUMNS],
    }


def reload_tables(directory, expected):
    read = {}
    for name, source in expected.items():
        path = directory / name
        table = pd.read_csv(path, dtype={"probability": str}, keep_default_na=False)
        # With probability read as text this also verifies every source decimal digit.
        pd.testing.assert_frame_equal(table, source.reset_index(drop=True))
        require(table.participant_id.str.fullmatch(r"P[0-9a-f]{32}").all(), "Non-opaque participant ID")
        if "window_id" in table:
            require(table.window_id.str.fullmatch(r"W[0-9a-f]{32}").all(), "Non-opaque window ID")
        if "probability" in table:
            table["score"] = binary_scores(table.y_true, table.probability)
        read[name] = table
    return read


def metrics(frame, days):
    y = frame.y_true.to_numpy(dtype=int)
    decisions = frame.decision.to_numpy(dtype=int)
    tn, fp, fn, tp = (int(n) for n in np.bincount(2 * y + decisions, minlength=4))
    return {
        "rows": len(y), "participant_days": int(days), "positive_rows": tp + fn,
        "tn": tn, "fp": fp, "fn": fn, "tp": tp,
        "ap": float(average_precision_score(y, frame.score)) if tp + fn else None,
        "f1": 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else None,
        "precision": tp / (tp + fp) if tp + fp else None,
        "recall": tp / (tp + fn) if tp + fn else None,
        "false_alarms_per_day": fp / days,
        "single_class_test": not (tn + fp and tp + fn),
    }


def main_metrics(tables, cutoffs, references):
    main_days = tables[MAIN_DAYS]
    denominator = main_days.groupby("fold").n_participant_days.sum()
    left, right = tables[V1_EXPORT], tables[CATEGORY_EXPORT]
    pd.testing.assert_frame_equal(left[["participant_id", "fold"]], right[["participant_id", "fold"]])
    transitions = np.bincount(2 * left.y_true + right.y_true, minlength=4).tolist()
    compare(transitions, references["transitions"])
    results = {}
    for experiment, frame, thresholds in zip(("v1", "category_v2"), (left, right), cutoffs, strict=True):
        frame = frame.assign(decision=frame.score.ge(frame.fold.map(thresholds)))
        rows = {}
        for fold, part in frame.groupby("fold"):
            result = metrics(part, int(denominator[fold]))
            result = {"f1": result["f1"], "precision": result["precision"], "recall": result["recall"],
                      "pr_auc_ap": result["ap"], FP_DAY: result["false_alarms_per_day"],
                      "confusion_matrix": [[result["tn"], result["fp"]], [result["fn"], result["tp"]]],
                      "rows": result["rows"], "positive_rows": result["positive_rows"],
                      "positive_rate": result["positive_rows"] / result["rows"],
                      MAIN_DAY_COUNT: result["participant_days"]}
            published, = (r for r in references["category"]["comparison"]
                          if r["scope"] == str(fold) and r["target"] == experiment)
            compare(result, published)
            compare(thresholds[fold], published["threshold"])
            if experiment == "v1":
                result["roc_auc"] = float(roc_auc_score(part.y_true, part.score))
                compare({k: v for k, v in result.items() if k != "positive_rate"},
                        references["references"][fold]["metrics"]["test"])
            else:
                compare(result, references["evaluation"]["metrics"][str(fold)])
            rows[fold] = result
        mean_fields = ["f1", "precision", "recall", "pr_auc_ap", FP_DAY, "positive_rate",
                       "rows", "positive_rows", MAIN_DAY_COUNT]
        average = {key: float(np.mean([r[key] for r in rows.values()])) for key in mean_fields}
        average["confusion_matrix"] = np.mean([r["confusion_matrix"] for r in rows.values()], axis=0).tolist()
        average["threshold"] = float(np.mean(list(thresholds.values())))
        comparison, = (r for r in references["category"]["comparison"]
                       if r["scope"] == "mean" and r["target"] == experiment)
        compare(average, comparison)
        if experiment == "v1":
            average["roc_auc"] = float(np.mean([r["roc_auc"] for r in rows.values()]))
            reference, = (r for r in references["v1"]["mean_metrics"] if
                          (r["model"], r["policy"], r["split"]) == ("XGBoost", "validation_selected", "test"))
            compare({k: v for k, v in average.items() if k in reference}, reference)
        results[experiment] = {"folds": rows, "equal_fold_mean": average}
    return results, transitions


def nullable_means(values):
    return {name: None if pd.isna(value) else float(value) for name, value in values.mean().items()}


def participant_summaries(predictions, participants, denominators):
    for (days, arm), group in participants.groupby(["days", "arm"]):
        source = predictions.loc[predictions.days.eq(days) & predictions.arm.eq(arm)]
        values = group[list(METRICS)]
        by_fold = values.groupby(group.fold)
        yield {
            "days": int(days), "arm": arm, "participants": len(group),
            "defined": {k: int(v) for k, v in values.count().items()},
            "participant_macro": nullable_means(values),
            "fold_participant_macro": {str(f): nullable_means(v) for f, v in by_fold},
            "equal_fold_macro": nullable_means(by_fold.mean()),
            "pooled": metrics(source, int(denominators.loc[source.participant_id.unique()].sum())),
            "pooled_by_fold": {str(f): metrics(part, int(denominators.loc[part.participant_id.unique()].sum()))
                               for f, part in source.groupby("fold")},
        }


def contrast_terms(contrast):
    if contrast == "change_1_to_14_weighted_minus_general_ap":
        return "ap", [(14, "weighted", 1), (14, "general", -1), (1, "weighted", -1), (1, "general", 1)]
    fields = contrast.split(":")
    if len(fields) == 2:
        arm, metric = fields
        return metric, [(14, arm, 1), (1, arm, -1)]
    days, arms, metric = fields
    pair = arms.split("-")
    return metric, [(int(days), arm, sign) for arm, sign in zip(pair, (1, -1))]


def reconcile_contrasts(participants, recorded):
    pivot = participants.pivot(index=["fold", "participant_id"], columns=["days", "arm"], values=list(METRICS))
    summaries = {}
    for contrast, reference in recorded.items():
        metric, terms = contrast_terms(contrast)
        values = sum(sign * pivot[(metric, days, arm)] for days, arm, sign in terms)
        found = {
            "difference": float(values.mean()) if values.notna().any() else None,
            "paired_participants": int(values.count()),
            "paired_by_fold": {str(f): int(n) for f, n in values.groupby(level="fold").count().items()},
        }
        compare(found, reference)
        summaries[contrast] = {**found, "recorded_ci95": reference["ci95"]}
    return summaries


def personal_metrics(tables, report):
    p = tables[PERSONAL_EXPORT].rename(columns={"history_days": "days"})
    p = p.assign(arm=p.model.map({value: arm for arm, value in ARMS.items()}), decision=p.score.ge(p.threshold))
    roster = tables[ELIGIBILITY]
    counts = tables[PERSONAL_DAYS].set_index("participant_id").n_participant_days
    require(counts.index.is_unique and counts.gt(0).all() and set(counts.index) == set(p.participant_id),
            "Invalid reloaded personalization participants or day counts")
    index = ["fold", "participant_id", "days", "arm"]
    participants = pd.DataFrame([dict(zip(index, key, strict=True), **metrics(part, int(counts[key[1]])))
                                 for key, part in p.groupby(index)])
    people_by_scope = {"all_available": participants}
    reference_scopes = {
        "all_available": report["coverage_summary"],
        "A_common_three_arm": report["three_arm_common_summary"],
        "B_three_arm_per_history": [r for n in HISTORIES for r in report["three_arm_by_history"][str(n)]],
        "C_general_weighted_per_history": report["general_weighted_same_roster"],
    }
    parts = {}
    common = p.loc[p.common_cohort.eq(1)]
    require(common.groupby(["days", "arm"]).window_id.nunique().eq(38300).all(),
            "Reloaded common cohort does not have the same full test weeks")
    parts["all_available"] = p
    parts["A_common_three_arm"] = common
    for name, mask, arms in (
        ("B_three_arm_per_history", roster[list(ELIGIBILITY_FLAGS.values())].all(axis=1), list(ARMS)),
        ("C_general_weighted_per_history", roster[["general_available", "weighted_available"]].all(axis=1),
         ["general", "weighted"]),
    ):
        selected = roster.loc[mask, ["participant_id", "fold", "history_days"]].rename(
            columns={"history_days": "days"})
        parts[name] = p.loc[p.arm.isin(arms)].merge(selected, validate="many_to_one")

    summaries = {}
    for scope, frame in parts.items():
        keys = frame[index].drop_duplicates()
        scoped_people = participants.merge(keys, validate="one_to_one")
        people_by_scope[scope] = scoped_people
        summaries[scope] = list(participant_summaries(frame, scoped_people, counts))
        compare(summaries[scope], reference_scopes[scope])

    source_contrasts = {
        "all_available": report["available_pair_contrasts"],
        "A_common_three_arm": report["three_arm_common_contrasts"],
        **report["per_history_same_roster_contrasts"],
    }
    reconciled = {scope: reconcile_contrasts(people_by_scope[scope], contrasts)
                  for scope, contrasts in source_contrasts.items()}
    reconciled["A_14_minus_1"] = reconcile_contrasts(
        people_by_scope["A_common_three_arm"], report["common_14_minus_1"])
    reconciled["A_metric_intervals"] = reconcile_contrasts(
        people_by_scope["A_common_three_arm"], report["common_metric_intervals"])
    primary = report["primary"]
    require(primary == "14:weighted-general:ap", "Primary contrast changed")
    a = reconciled["A_common_three_arm"][primary]
    c = reconciled["C_general_weighted_per_history"][primary]
    require((a["paired_participants"], c["paired_participants"]) == (124, 160),
            "Unexpected primary or broad paired AP denominator")
    # Cross-check the historical bands against the separate original tabular report.
    saved = pd.read_csv(PERSONAL_REPORT / "comparisons.csv")
    for scope, contrast in (
        ("A_common_three_arm", primary),
        ("A_common_three_arm", "7:weighted-general:ap"),
        ("C_general_weighted_per_history", primary),
    ):
        row, = saved.loc[saved.scope.eq(scope) & saved.contrast.eq(contrast)].to_dict("records")
        ref = reconciled[scope][contrast]
        compare({"difference": ref["difference"], "paired_participants": ref["paired_participants"]}, row)
        compare(ref["recorded_ci95"], json.loads(row["ci95"]))
    return summaries, reconciled


def distribution(frame, *groups):
    if "y_true" not in frame:
        return []
    summary = frame.groupby(list(groups), sort=True).y_true.agg(rows="size", positive="sum").reset_index()
    return summary.assign(negative=summary.rows - summary.positive).to_dict("records")


def inventory(directory, tables):
    receipt = {}
    for name, frame in tables.items():
        path = directory / name
        positive = int(frame.y_true.sum()) if "y_true" in frame else None
        item = {
            "path": str((DELIVERY / name).resolve()), "sha256": sha256_file(path), "bytes": path.stat().st_size,
            "columns": [c for c in frame if c != "score"], "rows": len(frame),
            "participants": frame.participant_id.nunique(),
            "fold_rows": {int(f): int(n) for f, n in frame.groupby("fold").size().items()},
            "fold_participants": frame.groupby("fold").participant_id.nunique().to_dict(),
        }
        if positive is not None:
            item.update(positive=positive, negative=len(frame) - positive, fold_labels=distribution(frame, "fold"))
            unique = frame.drop_duplicates("window_id") if name == PERSONAL_EXPORT else frame
            item["unique_test_windows"] = len(unique)
            item["unique_window_positive"] = int(unique.y_true.sum())
            item["unique_window_negative"] = len(unique) - item["unique_window_positive"]
        if name == PERSONAL_EXPORT:
            item["labels_by_model_and_history"] = distribution(frame, "history_days", "model")
        if name in (MAIN_DAYS, PERSONAL_DAYS):
            item["participant_day_total"] = int(frame.n_participant_days.sum())
            item["participant_days_by_fold"] = frame.groupby("fold").n_participant_days.sum().to_dict()
            item["participants_by_day_count"] = frame.n_participant_days.value_counts().to_dict()
        if name == ELIGIBILITY:
            item["availability_by_history"] = frame.groupby("history_days")[
                list(ELIGIBILITY_FLAGS.values())].sum().to_dict("index")
            item["reasons_by_history"] = {
                int(n): {c: g[c].value_counts().to_dict() for c in frame if c.endswith("_reason")}
                for n, g in frame.groupby("history_days")}
            item["common_participants"] = frame.loc[frame.common_cohort.eq(1)].participant_id.nunique()
        receipt[name] = item
    return receipt


def check_git_paths(paths):
    for path in paths:
        result = subprocess.run(["git", "check-ignore", "-q", "--", str(path)], check=False)
        require(result.returncode == 0, "A delivery or private path is tracked or is not ignored by Git")


def run():
    names = (V1_EXPORT, CATEGORY_EXPORT, PERSONAL_EXPORT, MAIN_DAYS, PERSONAL_DAYS, ELIGIBILITY)
    check_git_paths([*(DELIVERY / name for name in (*names, "README.md")),
                     *(PRIVATE / name for name in ("pseudonym.key", "verification.json", ".lock"))])
    initial = snapshot()
    main, modeling, folds, cutoffs, references = v1_category_sources(initial)
    personal, report, policies, jobs, integrity = personalization_artifacts(initial)
    roster, windows = personalization_coverage(personal, modeling, folds, policies, jobs, report)
    with private_workspace(), TemporaryDirectory(dir=PRIVATE) as working:
        staged = Path(working)
        exports = export_tables(main, personal, roster, windows, folds)
        for name, frame in exports.items():
            frame.to_csv(staged / name, index=False, encoding="utf-8", lineterminator="\n")
        tables = reload_tables(staged, exports)
        aggregate, transitions = main_metrics(tables, cutoffs, references)
        summaries, contrasts = personal_metrics(tables, report)
        artifacts = inventory(staged, tables)
        total = sum(artifacts[name]["rows"] for name in (V1_EXPORT, CATEGORY_EXPORT, PERSONAL_EXPORT))
        require(total == 1309181 and snapshot() == initial, "Delivery row total or source snapshot differs")
        DELIVERY.mkdir(mode=0o700, exist_ok=True)
        check_private(DELIVERY)
        for name in names:
            path = DELIVERY / name
            if path.exists():
                check_private(path)
                require(sha256_file(path) == artifacts[name]["sha256"], "Existing delivery differs")
            else:
                os.replace(staged / name, path)
                check_private(path)
        verified = reload_tables(DELIVERY, exports)
        require(inventory(DELIVERY, verified) == artifacts, "Published delivery differs from staged CSVs")
        write_json(PRIVATE / "verification.json", {
            "files": artifacts, "main_metrics": aggregate, "label_transitions_00_01_10_11": transitions,
            "personalization_summaries": summaries, "personalization_contrasts": contrasts,
            "thresholds": dict(zip(("v1", "category_v2"), cutoffs, strict=True)),
            "personalization_selection": {f: {"ratio": p["ratio"], "thresholds": p["thresholds"]}
                                          for f, p in policies.items()},
            "bootstrap": report["bootstrap"], "integrity": {
                **integrity, "source_files_unchanged": len(initial), "prediction_rows": total,
            },
        })
    print(f"Verified {total:,} prediction records in {DELIVERY}")


if __name__ == "__main__":
    os.umask(0o077)
    run()
