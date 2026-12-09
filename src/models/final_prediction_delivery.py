"""Assemble and verify the final local prediction handoff from frozen OOF artifacts."""
import hashlib
import hmac
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, confusion_matrix, f1_score

from src.data.build_mpu_causal_v1 import PROTECTED

from . import causal_main_experiment as main
from . import prediction_delivery as prior
from .causal_dataset_v1 import frozen_memberships
from .causal_main_reporting import historical
from .dataset_v1 import sha256_file
from .participant_bootstrap import METRICS, ap_kernel, condition_draws
from .personalization_report import check_primary

VERSION = "prediction_delivery_final_v1"
OUTPUT = prior.PAPER / VERSION
REPORT = Path("reports/paper_experiments")
PROTOCOL = Path("documents/mpu_final_bootstrap_protocol.md")
RUNS = {"main": "mpu_causal_v1_main_v1", "operational": "mpu_causal_v1_operational_v1",
        "personalization": "mpu_causal_v1_personalization_v1"}
KEY = main.KEY
INDEX = ["participant_id", "fold", "window_id"]
TARGETS = ("base", "category_v2")
DAYS = (1, 3, 7, 14)
MAIN_FILES = {target: f"xgboost_final_{target}_test_predictions.csv" for target in TARGETS}
PERSONAL_FILE = "xgboost_final_personalization_test_predictions.csv"
HISTORICAL_PAIRED = "complementary/historical_xgboost_paired.csv.gz"
require = prior.require
read_json = prior.read_json


def snapshot():
    editable = {Path("documents/model_development_plan.md"), Path("documents/mpu_final_results.md")}
    paths = {p for root in PROTECTED for p in (root.rglob("*") if root.is_dir() else [root])
             if p.is_file() and not p.is_symlink() and p not in editable
             and VERSION not in p.parts and p.name != ".lock" and "__pycache__" not in p.parts
             and (prior.PRIVATE not in p.parents or p.parent == prior.PRIVATE)}
    return {str(p): sha256_file(p) for p in sorted(paths)}


def verify_sources(protected):
    recorded = {}
    for role, run in RUNS.items():
        local = prior.PAPER / run
        report = REPORT / run
        manifest = (local / "output_manifest.json" if role == "personalization" else report / "manifest.json")
        metadata = read_json(manifest)
        for kind, directory in (("local", local), ("models", Path("models/paper_experiments") / run),
                                ("report", report)):
            for name, digest in metadata[kind].items():
                require(protected[str(directory / name)] == digest, f"{role} {kind} manifest mismatch")
        recorded[role] = protected[str(manifest)]
    manifest = main.DATA / "manifest.json"
    for name, digest in read_json(manifest)["outputs"].items():
        require(protected[str(main.DATA / name)] == digest, "Final data manifest mismatch")
    recorded["data"] = protected[str(manifest)]
    old_receipt = read_json(prior.PRIVATE / "verification.json")
    for name, item in old_receipt["files"].items():
        require(protected[str(prior.DELIVERY / name)] == item["sha256"], "Old delivery checksum differs")
    return recorded


def read_predictions(path):
    rows = pd.read_csv(path, dtype={"score": str}, float_precision="round_trip").rename(
        columns={"score": "score_text"})
    rows["score"] = prior.binary_scores(rows.y, rows.score_text)
    require(rows.prediction.isin([0, 1]).all(), "Invalid frozen binary predictions")
    return rows


def dataset(folds):
    columns = KEY + ["prediction_local_day", "target_ok", "y_next_any", "y_cert_any"]
    base = pd.read_csv(main.DATA / "windows.csv.gz", usecols=columns)
    alternate = pd.read_csv(main.DATA / "category_v2_labels.csv.gz",
                            usecols=KEY + ["target_ok", "y_next_any", "y_cert_any"])
    pd.testing.assert_frame_equal(base[KEY + ["target_ok"]], alternate[KEY + ["target_ok"]])
    base[["category_operational", "category_screened"]] = alternate[["y_next_any", "y_cert_any"]]
    owners = {uid: record["fold"] for record in folds for uid in record["test"]}
    base["fold"] = base.uuid.map(owners)
    eligible = base.loc[base.target_ok & base.fold.notna()].copy()
    eligible["fold"] = eligible.fold.astype(int)
    mask = eligible.y_cert_any.notna() & eligible.category_screened.notna()
    screened = eligible.loc[mask]
    require(len(eligible) == 361950 and len(screened) == 356918, "Unexpected final physical scope")
    np.testing.assert_array_equal(screened.y_cert_any, screened.y_next_any)
    np.testing.assert_array_equal(screened.category_screened, screened.category_operational)
    return eligible, screened


def selections():
    fitted, configurations = {}, []
    for role in ("main", "operational"):
        directory = prior.PAPER / RUNS[role]
        path = directory / "selection.json"
        selection = read_json(path)
        require(sha256_file(path) == read_json(directory / "selection_receipt.json")["sha256"],
                f"{role} selection receipt mismatch")
        require(selection["features"] == main.FEATURES, "Frozen model feature order differs")
        require(selection["fits"] == (12 if role == "main" else 6), "Unexpected fit inventory")
        if role == "operational":
            require(selection["main_selection_sha256"] == sha256_file(
                prior.PAPER / RUNS["main"] / "selection.json"), "Sensitivity selection lineage differs")
        for entry in selection["folds"]:
            for target in TARGETS:
                candidate = (entry["base_candidates"][entry["base_winner"]]
                             if role == "main" and target == "base" else entry[target])
                f = entry["fold"]
                fitted[role, target, f] = candidate
                if role == "operational" or target == "category_v2":
                    require(candidate["params"] == fitted["main", "base", f]["params"],
                            "Matched hyperparameters differ")
                configurations.append(dict(scope=role, target=target, model="XGBoost", fold=f,
                                           threshold=candidate["threshold"], ratio="", **candidate["params"]))
    personal = read_json(prior.PAPER / RUNS["personalization"] / "validation/selection.json")
    personal_manifest = read_json(prior.PAPER / RUNS["personalization"] / "manifest.json")
    require(personal_manifest["features"] == main.FEATURES, "Personalization feature order differs")
    cutoffs = {(entry["fold"], arm): threshold for entry in personal["policies"]
               for arm, threshold in entry["thresholds"].items()}
    for entry in personal["policies"]:
        f = entry["fold"]
        require(personal_manifest["settings"][str(f)] == fitted["main", "base", f]["params"],
                "Personalization settings differ from the recorded main selection")
        for arm, threshold in entry["thresholds"].items():
            configurations.append(dict(scope="personalization", target="base", model=prior.ARMS[arm],
                                       fold=f, threshold=threshold,
                                       ratio=str(entry["ratio"]) if arm == "weighted" else "",
                                       **fitted["main", "base", f]["params"]))
    require(personal["inventory"]["fits"] == 1131, "Unexpected validation fit inventory")
    return fitted, cutoffs, pd.DataFrame(configurations)


def check_predictions(frame, expected, fitted, policy, target_columns, positives, person_days):
    require(not frame.duplicated(KEY + ["target", "model"]).any(), "OOF prediction duplicated")
    require(len(frame) == 4 * len(expected), "OOF count differs")
    if "primary" in frame:
        require(frame.loc[frame.primary, KEY].drop_duplicates().shape[0] == 356918,
                "Primary scope flag differs")
    for (target, model), rows in frame.groupby(["target", "model"]):
        joined = rows.merge(expected[KEY + ["fold", "prediction_local_day", target_columns[target]]],
                            on=KEY + ["fold", "prediction_local_day"], validate="one_to_one")
        require(len(joined) == len(expected) and joined.y.sum() == positives[target]
                and len(rows[["uuid", "prediction_local_day"]].drop_duplicates()) == person_days,
                "OOF keys, fold, local days or target census differ")
        np.testing.assert_array_equal(joined.y, joined[target_columns[target]])
        if model == "Rule":
            np.testing.assert_array_equal(rows.prediction, rows.score.gt(0))
            require(rows.score.isin([0, 1/3, 2/3, 1]).all(), "Invalid rule score")
        else:
            require(model == "XGBoost", "Unexpected model condition")
            for fold, subset in rows.groupby("fold"):
                cutoff = fitted[policy, target, fold]["threshold"]
                require(subset.threshold.eq(cutoff).all(), "OOF cutoff differs")
                np.testing.assert_array_equal(subset.prediction, subset.score.to_numpy(np.float32) >= cutoff)
    for _, rows in frame.loc[frame.model.eq("Rule")].groupby("fold"):
        left, right = (rows.loc[rows.target.eq(t)].set_index(KEY).sort_index() for t in TARGETS)
        pd.testing.assert_frame_equal(left[["score", "prediction"]], right[["score", "prediction"]])


def aliases(owners, keys, old):
    # Reuse the private participant identity implementation and its original secret.
    empty = pd.DataFrame(columns=prior.KEYS)
    ids, _, _ = prior.pseudonyms(owners, empty, empty)
    key = prior.PRIVATE / "pseudonym.key"
    prior.check_private(key)
    secret = key.read_bytes()
    legacy_export = pd.read_csv(prior.DELIVERY / prior.V1_EXPORT, usecols=prior.MAIN_COLUMNS)
    old_base = old.loc[old.target.eq("base") & old.model.eq("XGBoost")]
    census = old_base.assign(participant_id=old_base.uuid.map(ids)).groupby(["participant_id", "fold"])
    pd.testing.assert_frame_equal(census.agg(n=("y", "size"), positive=("y", "sum")),
                                  legacy_export.groupby(["participant_id", "fold"]).agg(
                                      n=("y_true", "size"), positive=("y_true", "sum")))
    # This token contains the same physical key across final runs and has no time ordering.
    tokens = {}
    for physical in keys[KEY].itertuples(index=False, name=None):
        message = json.dumps(["final-physical-window-v1", *physical], separators=(",", ":")).encode()
        tokens[physical] = "W" + hmac.digest(secret, message, "sha256").hex()[:32]
    require(len(set(tokens.values())) == len(keys), "Opaque physical key collision")
    return ids, tokens


def anonymize(frame, ids, windows):
    vector = [windows[key] for key in frame[KEY].itertuples(index=False, name=None)]
    aliases = frame.uuid.map(ids)
    require(aliases.notna().all(), "Unexpected participant in delivery")
    return frame.assign(participant_id=aliases, window_id=vector)


def person_counts(frame):
    return (frame[["participant_id", "fold", "prediction_local_day"]].drop_duplicates()
            .groupby(["participant_id", "fold"]).size().rename("n_participant_days").reset_index())


def personal_data(data, ids, tokens, cutoffs):
    location = prior.PAPER / RUNS["personalization"]
    report = read_json(REPORT / RUNS["personalization"] / "results.json")
    parts = [read_predictions(location / "outer" / f"fold_{f}_predictions.csv.gz") for f in (1, 2, 3)]
    frame = pd.concat(parts, ignore_index=True)
    require(len(frame) == 573085 and not frame.duplicated(KEY + ["days", "arm"]).any(),
            "Personalization OOF inventory differs")
    test = pd.read_csv(location / "timing/rows.csv.gz", usecols=["uuid", "w_start_ms", "band"])
    history = test.loc[test.band.str.startswith("history_")].groupby(["uuid", "band"]).size().to_dict()
    expected_test = test.loc[test.band.eq("test"), ["uuid", "w_start_ms"]]
    basis = data.merge(expected_test, on=["uuid", "w_start_ms"], validate="one_to_one")
    require(len(basis) == len(expected_test) == 48998 and basis.uuid.nunique() == 162
            and basis.y_cert_any.notna().all(), "Personalization test band differs")
    identity = KEY + ["fold", "prediction_local_day"]
    joined = frame.merge(basis[identity + ["y_cert_any"]], on=identity, validate="many_to_one")
    require(len(joined) == len(frame), "Personalization has out-of-band rows")
    np.testing.assert_array_equal(joined.y, joined.y_cert_any)
    available = read_json(location / "timing/participants.json")
    covered = frame[["uuid", "arm", "days"]].drop_duplicates()
    common = set(covered.groupby("uuid").size().loc[lambda n: n.eq(12)].index)
    require(len(common) == 122, "Personalization common roster mismatch")
    frame = anonymize(frame, ids, tokens)
    frame["common_cohort"] = frame.uuid.isin(common).astype(int)
    all_test = anonymize(basis, ids, tokens)
    days = person_counts(all_test)
    require(days.n_participant_days.sum() == 1134
            and days.loc[days.participant_id.isin(ids[u] for u in common), "n_participant_days"].sum() == 854
            and frame.loc[frame.common_cohort.eq(1), "window_id"].nunique() == 37132,
            "Personalization days or common-window counts differ")
    weeks = all_test.groupby("uuid").window_id.agg(set)
    eligibility = []
    fold_by_person = basis.drop_duplicates("uuid").set_index("uuid").fold
    groups = frame.groupby(["uuid", "days", "arm"]).window_id.agg(set).to_dict()
    for uid in sorted(weeks.index):
        for n in DAYS:
            reasons = available[uid]["availability"][str(n)]
            flags = {arm: (arm == "general" or reasons[arm] is None) for arm in prior.ARMS}
            for arm, eligible in flags.items():
                expect = weeks[uid] if eligible else set()
                require(groups.get((uid, n, arm), set()) == expect, "Personal test-week or eligibility mismatch")
            eligibility.append(dict(participant_id=ids[uid], fold=fold_by_person[uid], history_days=n,
                                    general_available=int(flags["general"]),
                                    personal_only_available=int(flags["personal"]),
                                    weighted_available=int(flags["weighted"]),
                                    common_cohort=int(uid in common), n_test_windows=len(weeks[uid]),
                                    n_personal_training_rows=history.get((uid, f"history_{n}"), 0),
                                    personal_only_unavailable_reason=reasons["personal"] or "",
                                    weighted_unavailable_reason=reasons["weighted"] or ""))
    for (fold, arm), rows in frame.groupby(["fold", "arm"]):
        cutoff = cutoffs[fold, arm]
        require(rows.threshold.eq(cutoff).all(), "Frozen personalization cutoff differs")
        np.testing.assert_array_equal(rows.prediction, rows.score.to_numpy(np.float32) >= cutoff)
    general = frame.loc[frame.arm.eq("general")].groupby("window_id").score.agg(["size", "nunique"])
    require(general["size"].eq(4).all() and general["nunique"].eq(1).all(),
            "General score changes across histories")
    validation = read_json(location / "validation/selection.json")["inventory"]["fits"]
    outer = read_json(location / "outer/complete.json")["inventory"]["fits"]
    require(validation + outer == 2377 and outer == 1246, "Personalization fit count differs")
    return frame, days, pd.DataFrame(eligibility).sort_values(["participant_id", "history_days"]), report


def exported_forecasts(rows, *, include_rule=False):
    if include_rule:
        columns = INDEX + ["target", "rule_score", "prediction", "y_true"]
        return rows.rename(columns={"score_text": "rule_score", "y": "y_true"})[columns]
    return rows.rename(columns={"score_text": "probability", "y": "y_true"})


def csv(directory, name, table):
    path = directory / name
    path.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(path, index=False, lineterminator="\n",
                 compression={"method": "gzip", "mtime": 0} if path.suffix == ".gz" else None)
    return path


def reload(directory, tables):
    output = {}
    for name, frame in tables.items():
        types = {col: str for col in ("probability", "rule_score", "ratio") if col in frame}
        restored = pd.read_csv(directory / name, dtype=types, float_precision="round_trip",
                               keep_default_na=False)
        pd.testing.assert_frame_equal(frame.fillna("").reset_index(drop=True), restored,
                                      check_dtype=False, check_exact=True)
        allowed = restored.columns.str.contains(
            r"(?:^uuid$|(?:^|_)timestamp(?:$|_)|(?:^|_)ms$|^w_start|app_value|source_id)", regex=True)
        require(not any(allowed), "Internal physical key or identifier in export")
        if "participant_id" in restored:
            require(restored.participant_id.str.fullmatch("P[0-9a-f]{32}").all(),
                    "Raw participant identifier in export")
        if "window_id" in restored:
            require(restored.window_id.str.fullmatch("W[0-9a-f]{32}").all(),
                    "Invalid opaque window identifier")
        output[name] = restored
    return output


def historical_paired(old, current, ids, opaque):
    records = {
        "base": {r["fold"]: r["decision_threshold"] for r in read_json(prior.V1_REPORT)["fold_results"]
                 if r["model"] == "XGBoost" and r["policy"] == "validation_selected"},
        "category_v2": {int(r["scope"]): r["threshold"] for r in read_json(prior.CATEGORY_REPORT)["comparison"]
                        if r["target"] == "category_v2" and r["scope"] != "mean"},
    }
    match = KEY + ["fold", "target"]
    previous = old.loc[old.model.eq("XGBoost"), match + ["score", "prediction", "y"]]
    keys = current.loc[current.model.eq("XGBoost"), match + ["y"]].rename(columns={"y": "y_true_new"})
    paired = previous.merge(keys, on=match, validate="one_to_one")
    require(len(paired) == 2 * 356918, "Incomplete historical paired OOF delivery")
    paired = anonymize(paired, ids, opaque)
    paired["threshold"] = [records[target][fold] for target, fold in zip(paired.target, paired.fold)]
    np.testing.assert_array_equal(paired.prediction, paired.score.to_numpy(np.float32)
                                  >= paired.threshold.to_numpy(np.float32))
    paired["probability"] = [repr(float(score)) for score in paired.score]
    paired = paired.rename(columns={"y": "y_true_historical"})
    return paired.sort_values(["window_id", "target"])[
        INDEX + ["target", "probability", "threshold", "prediction", "y_true_historical", "y_true_new"]]


def tables_for_delivery(main_rows, operational, fixed, personal, days, eligibility, configs):
    tables = {}
    main_index = None
    for target in TARGETS:
        primary = main_rows.loc[main_rows.target.eq(target) & main_rows.model.eq("XGBoost")]
        primary = primary.sort_values("window_id")
        paired = primary[INDEX].reset_index(drop=True)
        if main_index is not None:
            pd.testing.assert_frame_equal(main_index, paired)
        main_index = paired
        tables[MAIN_FILES[target]] = exported_forecasts(primary)[prior.MAIN_COLUMNS]
        for scope, frame in (("operational", operational), ("fixed_main", fixed)):
            rows = frame.loc[frame.target.eq(target) & frame.model.eq("XGBoost")].sort_values("window_id")
            tables[f"{scope}/xgboost_{scope}_{target}_test_predictions.csv"] = exported_forecasts(rows)[
                INDEX + ["probability", "y_true", "threshold", "prediction", "primary"]]
    tables["complementary/main_window_index.csv"] = main_index.assign(
        row_number=np.arange(1, len(main_index) + 1))[["row_number", *INDEX]]
    for scope, rows in (("main", main_rows), ("operational", operational)):
        rows = rows.loc[rows.model.eq("Rule")].sort_values(["window_id", "target"])
        tables[f"complementary/{scope}_rule_based.csv"] = exported_forecasts(rows, include_rule=True)
    person_days = pd.concat([person_counts(main_rows).assign(scope="main"),
                             person_counts(operational).assign(scope="operational"),
                             days.assign(scope="personalization")], ignore_index=True)
    tables["complementary/person_day_counts.csv"] = person_days[
        ["scope", "participant_id", "fold", "n_participant_days"]]
    tables["complementary/personalization_eligibility.csv"] = eligibility
    tables["complementary/selected_settings.csv"] = configs
    rows = personal.sort_values(["window_id", "days", "arm"])
    rows = rows.assign(model=rows.arm.map(prior.ARMS)).rename(columns={"days": "history_days"})
    tables[PERSONAL_FILE] = exported_forecasts(rows)[prior.PERSONAL_COLUMNS]
    return tables


def evaluated_metrics(table, days, *, personalized=False):
    scores = table["rule_score" if "rule_score" in table else "probability"].astype(float)
    y, prediction = table.y_true.to_numpy(), table.prediction.to_numpy()
    tn, fp, fn, tp = map(int, confusion_matrix(y, prediction, labels=[0, 1]).ravel())
    val = dict(f1=f1_score(y, prediction, zero_division=0), tp=tp, tn=tn, fp=fp, fn=fn,
               ap=average_precision_score(y, scores) if y.any() else np.nan,
               fp_per_participant_day=fp / days, windows=len(table), participant_days=int(days))
    if personalized and (2 * tp + fp + fn == 0):
        val["f1"] = np.nan
    return val


def recorded_metric_checks(exported, configs, historical_natural):
    """Recalculate final fold metrics from the package with sklearn and recorded day counts."""
    conditions = []
    days = exported["complementary/person_day_counts.csv"]
    for scope in ("main", "operational", "fixed_main"):
        resolution = {
            "main": (RUNS["main"], "natural", "final"),
            "operational": (RUNS["operational"], "operational_natural", "sensitivity"),
            "fixed_main": (RUNS["operational"], "operational_extended", "main_fixed"),
        }
        run, source_scope, version = resolution[scope]
        stored = pd.read_csv(REPORT / run / "fold_metrics.csv", float_precision="round_trip")
        stored = stored.loc[stored.scope.eq(source_scope) & stored.version.eq(version)]
        day_totals = days.loc[days.scope.eq("main" if scope == "main" else "operational")].groupby(
            "fold").n_participant_days.sum()
        rule_scope = scope if scope != "fixed_main" else "operational"
        rule = exported[f"complementary/{rule_scope}_rule_based.csv"]
        for target in TARGETS:
            rows = (exported[MAIN_FILES[target]].copy() if scope == "main" else
                    exported[f"{scope}/xgboost_{scope}_{target}_test_predictions.csv"])
            if scope == "main":
                cutoff = configs.loc[configs.scope.eq(scope) & configs.target.eq(target)].set_index("fold").threshold
                rows["prediction"] = rows.probability.astype(float).to_numpy(np.float32) >= rows.fold.map(
                    cutoff).to_numpy(np.float32)
            for model, frame in (("XGBoost", rows), ("Rule", rule.loc[rule.target.eq(target)])):
                for fold, part in frame.groupby("fold"):
                    found = evaluated_metrics(part, day_totals[fold])
                    reference = stored.loc[stored.fold.eq(fold) & stored.target.eq(target)
                                           & stored.model.eq(model)].iloc[0].to_dict()
                    prior.compare(found, reference)
                    conditions.append(dict(scope=scope, fold=fold, target=target, model=model,
                                           participants=part.participant_id.nunique(),
                                           positive=int(part.y_true.sum()), negative=int(part.y_true.eq(0).sum()),
                                           **found))
    for row in historical_natural.to_dict("records"):
        valid = {k: row[k] for k in ("fold", "target", "model", "participants", "windows",
                                     "participant_days", "f1", "ap", "fp_per_participant_day",
                                     "tp", "tn", "fp", "fn")}
        conditions.append(dict(scope="historical", positive=row["tp"] + row["fn"],
                               negative=row["tn"] + row["fp"], **valid))
    return pd.DataFrame(conditions)


def personal_summary(exported, personal, report):
    table = exported[PERSONAL_FILE].copy()
    table["prediction"] = (table.probability.astype(float).to_numpy(np.float32)
                           >= table.threshold.to_numpy(np.float32))
    days = exported["complementary/person_day_counts.csv"].loc[lambda x: x.scope.eq("personalization")]
    denominator = days.set_index("participant_id").n_participant_days
    items = []
    for (uid, fold, n, arm), group in table.groupby(["participant_id", "fold", "history_days", "model"]):
        items.append(dict(participant_id=uid, fold=fold, history_days=n, model=arm,
                          common_cohort=int(group.common_cohort.iloc[0]),
                          **evaluated_metrics(group, denominator[uid], personalized=True)))
    persons = pd.DataFrame(items)
    common = persons.loc[persons.common_cohort.eq(1)]
    reference = { (entry["days"], prior.ARMS[entry["arm"]]): entry
                  for entry in report["three_arm_common_summary"] }
    for key, part in common.groupby(["history_days", "model"]):
        entry = reference[key]
        means = part[list(METRICS)].mean()
        averages = entry["participant_macro"]
        prior.compare(dict(ap=means.ap, f1=means.f1, false_alarms_per_day=means.fp_per_participant_day),
                      averages)
        require(part.participant_id.nunique() == entry["participants"], "Common report denominator differs")
    signature = report["three_arm_common_contrasts"][report["primary"]]
    common_source = personal.loc[personal.common_cohort.eq(1)]
    check_primary(common_source, signature, report["bootstrap"])
    # Use the preserved original within-fold order locally. The order itself is private.
    private_order = personal[["uuid", "participant_id"]].drop_duplicates().set_index("participant_id").uuid
    joint = (common.loc[common.history_days.eq(14)].pivot(index=["fold", "participant_id"],
                   columns="model", values="ap").reset_index())
    joint["difference"] = joint.Weighted - joint.General
    joint["source_order"] = joint.participant_id.map(private_order)
    rng = np.random.default_rng(42)
    draws = []
    for _, part in joint.sort_values(["fold", "source_order"]).groupby("fold"):
        values = part.difference.to_numpy()
        draws.append(values[rng.integers(len(values), size=(10000, len(values)))])
    series = np.nanmean(np.concatenate(draws, axis=1), axis=1)
    np.testing.assert_allclose(np.percentile(series, [2.5, 97.5]), signature["ci95"], rtol=0, atol=1e-12)
    np.testing.assert_allclose(joint.difference.mean(), signature["difference"], rtol=0, atol=1e-12)
    return persons, series


def bootstrap_conditions(current, operational, old, ids):
    # Keep benchmark data limited to the columns used by the statistic.
    columns = ["fold", "participant_id", "y", "score", "prediction", "prediction_local_day"]
    choices, pairs = {}, []
    for scope, frame in (("main", current), ("operational", operational)):
        for (target, model), part in frame.groupby(["target", "model"]):
            choices[f"{scope}/{target}/{model}"] = part[columns]
        for target in TARGETS:
            pairs.append((scope, "XGBoost - Rule", target, f"{scope}/{target}/XGBoost", f"{scope}/{target}/Rule"))
        for model in ("XGBoost", "Rule"):
            pairs.append((scope, "Category_v2 - base", model,
                          f"{scope}/category_v2/{model}", f"{scope}/base/{model}"))
    current_xgb = current.loc[current.model.eq("XGBoost")]
    op_primary = operational.loc[operational.primary & operational.model.eq("XGBoost")]
    historical_keys = old.loc[old.model.eq("XGBoost"), KEY + ["fold", "target", "score", "prediction"]]
    history = historical_keys.merge(current_xgb[KEY + ["fold", "target", "y", "prediction_local_day"]],
                                    on=KEY + ["fold", "target"], validate="one_to_one")
    history["participant_id"] = history.uuid.map(ids)
    require(len(history) == len(current_xgb), "Incomplete historical common physical match")
    for target in TARGETS:
        part = op_primary.loc[op_primary.target.eq(target)]
        frozen = current_xgb.loc[current_xgb.target.eq(target)]
        pd.testing.assert_frame_equal(
            part.set_index(KEY)[["fold", "y", "prediction_local_day"]].sort_index(),
            frozen.set_index(KEY)[["fold", "y", "prediction_local_day"]].sort_index())
        choices[f"operational_common/{target}"] = part[columns]
        choices[f"historical_common_new_label/{target}"] = history.loc[history.target.eq(target), columns]
        pairs.extend([
            ("main_common", "Operational - main XGBoost", target,
             f"operational_common/{target}", f"main/{target}/XGBoost"),
            ("historical_common_new_label", "Final - historical XGBoost", target,
             f"main/{target}/XGBoost", f"historical_common_new_label/{target}"),
        ])
    return choices, pairs


def bootstrap(directory, conditions, pairs, folds, ids, fold_measures):
    rosters = {fold["fold"]: sorted(ids[uid] for uid in fold["test"]) for fold in folds}
    kernel = ap_kernel(directory)
    point_and_draws = condition_draws(conditions, rosters, kernel)
    for name, values in point_and_draws.items():
        scope, target, *model = name.split("/")
        if scope in {"main", "operational"}:
            reference = fold_measures.loc[fold_measures.scope.eq(scope) & fold_measures.target.eq(target)
                                          & fold_measures.model.eq(model[0])]
            np.testing.assert_allclose(values[0], reference[list(METRICS)].mean().to_numpy(),
                                       rtol=0, atol=1e-12)
    intervals, draws = [], {}
    for scope, contrast, condition, left, right in pairs:
        counts = conditions[left]
        data = point_and_draws[left] - point_and_draws[right]
        for col, metric in enumerate(METRICS):
            point, series = data[0, col], data[1:, col]
            finite = np.isfinite(series)
            low, high = np.percentile(series[finite], [2.5, 97.5])
            intervals.append(dict(scope=scope, contrast=contrast, condition=condition, metric=metric,
                                  difference=point, ci_low=low, ci_high=high, undefined_draws=int((~finite).sum()),
                                  participants=counts.participant_id.nunique(), windows=len(counts)))
            draws[f"{scope}|{contrast}|{condition}|{metric}"] = series
    return pd.DataFrame(intervals), pd.DataFrame(draws)


def public_tables(directory, folds, intervals):
    counts = ["participants", "windows", "participant_days", "positive", "negative"]
    natural = folds.loc[~folds.scope.eq("fixed_main")]
    groups = ["scope", "target", "model"]
    summary = natural.groupby(groups)[list(METRICS)].mean().join(natural.groupby(groups)[counts].sum())
    csv(directory, "results/natural_scope_metrics.csv", summary.reset_index())
    csv(directory, "results/fold_metrics.csv", folds)
    csv(directory, "results/participant_bootstrap_intervals.csv", intervals)
    sources = {
        "historical_physical_comparisons.csv": (RUNS["main"], "mean_metrics.csv"),
        "historical_label_transitions.csv": (RUNS["main"], "label_transitions.csv"),
        "operational_scope_metrics.csv": (RUNS["operational"], "mean_metrics.csv"),
        "operational_scope_differences.csv": (RUNS["operational"], "scope_differences.csv"),
        "operational_category_transitions.csv": (RUNS["operational"], "category_transitions.csv"),
        "operational_added_windows.csv": (RUNS["operational"], "added_windows.csv"),
        "operational_exclusion_reasons.csv": (RUNS["operational"], "exclusion_reasons.csv"),
        "personalization_metrics.csv": (RUNS["personalization"], "metrics.csv"),
        "personalization_contrasts.csv": (RUNS["personalization"], "comparisons.csv"),
        "personalization_historical_natural.csv": (RUNS["personalization"], "historical_natural_comparison.csv"),
        "personalization_historical_physical.csv": (RUNS["personalization"], "historical_physical_comparison.csv"),
        "personalization_general_weighted_curve.csv": (RUNS["personalization"], "fixed_general_weighted_curve.csv"),
    }
    for out, (run, source) in sources.items():
        path = directory / "results" / out
        if out == "historical_physical_comparisons.csv":
            frame = pd.read_csv(REPORT / run / source, float_precision="round_trip")
            csv(directory, "results/" + out, frame.loc[frame.scope.ne("natural")])
        else:
            path.write_bytes((REPORT / run / source).read_bytes())


def file_hashes(directory):
    return {str(path.relative_to(directory)): sha256_file(path)
            for path in sorted(directory.rglob("*")) if path.is_file() and path.name != "SHA256SUMS"}


def run():
    require(not OUTPUT.exists(), "Delivery version already exists; preserve the existing artifact")
    prior.check_git_paths([OUTPUT / "README.md"])
    with prior.private_workspace(), TemporaryDirectory(dir=prior.PRIVATE) as work:
        temp = Path(work)
        directory = temp / VERSION
        directory.mkdir(mode=0o700)
        before = snapshot()
        receipts = verify_sources(before)
        print(f"Verified source manifests across {len(before):,} protected files", flush=True)
        config, cutoffs, configs = selections()
        folds = read_json(main.DATA / "fold_memberships.json")
        require(folds == frozen_memberships(prior.V1_LOCAL / "local_details.json",
                                            prior.CATEGORY_LOCAL / "fold_memberships.json"),
                "Frozen membership mismatch")
        owners = {uid: fold["fold"] for fold in folds for uid in fold["test"]}
        eligible, screened = dataset(folds)
        old, previous_folds = historical(folds)
        ids, opaque = aliases(owners, eligible, old)
        materials = []
        for scope, source, base, kind, labels, day_count in (
                ("main", "test_predictions.csv.gz", screened, "main",
                 {"base": 40425, "category_v2": 28690}, 8781),
                ("operational", "test_predictions.csv.gz", eligible, "operational",
                 {"base": 42061, "category_v2": 30016}, 8807),
                ("operational", "fixed_main_predictions.csv.gz", eligible, "main",
                 {"base": 42061, "category_v2": 30016}, 8807)):
            rows = read_predictions(prior.PAPER / RUNS[scope] / source)
            labels_columns = ({"base": "y_cert_any", "category_v2": "category_screened"}
                              if scope == "main" else {"base": "y_next_any", "category_v2": "category_operational"})
            check_predictions(rows, base, config, kind, labels_columns, labels, day_count)
            if "primary" in rows:
                flags = rows[KEY].merge(screened[KEY].assign(expected=True), on=KEY, how="left",
                                        validate="many_to_one").expected.eq(True)
                np.testing.assert_array_equal(rows.primary, flags)
            materials.append(anonymize(rows, ids, opaque))
        current, operational, fixed = materials
        pd.testing.assert_frame_equal(current.reset_index(drop=True), fixed.loc[fixed.primary].drop(
            columns="primary").reset_index(drop=True), check_dtype=False)
        personal, days, eligibility, personal_report = personal_data(eligible, ids, opaque, cutoffs)
        tables = tables_for_delivery(current, operational, fixed, personal, days, eligibility, configs)
        tables[HISTORICAL_PAIRED] = historical_paired(old, current, ids, opaque)
        for name, table in tables.items():
            csv(directory, name, table)
        disk = reload(directory, tables)
        require(sum(len(disk[name]) for name in [*MAIN_FILES.values(), PERSONAL_FILE]) == 1286921,
                "Unexpected primary delivery row total")
        fold_measures = recorded_metric_checks(disk, configs, previous_folds)
        personal_metrics, personal_draws = personal_summary(disk, personal, personal_report)
        csv(directory, "complementary/personalization_participant_metrics.csv", personal_metrics)
        paired = disk[HISTORICAL_PAIRED]
        day_counts = disk["complementary/person_day_counts.csv"]
        days_by_fold = day_counts.loc[day_counts.scope.eq("main")].groupby("fold").n_participant_days.sum()
        reference = pd.read_csv(REPORT / RUNS["main"] / "fold_metrics.csv", float_precision="round_trip")
        reference = reference.loc[reference.version.eq("historical") & reference.model.eq("XGBoost")]
        for metric_scope, label in (("common_own_label", "y_true_historical"),
                                    ("common_new_label", "y_true_new")):
            for (target, fold), group in paired.groupby(["target", "fold"]):
                found = evaluated_metrics(group.rename(columns={label: "y_true"}), days_by_fold[fold])
                record = reference.loc[reference.scope.eq(metric_scope) & reference.target.eq(target)
                                       & reference.fold.eq(fold)].iloc[0].to_dict()
                prior.compare(found, record)
        print("Delivery rows and independent metrics verified; running the paired bootstrap", flush=True)
        conditions, pairs = bootstrap_conditions(current, operational, old, ids)
        intervals, draws = bootstrap(temp, conditions, pairs, folds, ids, fold_measures)
        public_tables(directory, fold_measures, intervals)
        csv(directory, "results/bootstrap_draws.csv.gz",
            draws.assign(personalization_primary_14d_weighted_minus_general_ap=personal_draws))
        (directory / "bootstrap_protocol.md").write_bytes(PROTOCOL.read_bytes())
        (directory / "README.md").write_bytes(
            Path("documents/mpu_final_delivery_readme.md").read_bytes())
        receipt = dict(version=VERSION, training_executed=0, fit_inventory=dict(
            main=12, operational=6, personalization=2377, total=2395),
            protected_files=len(before), unchanged=(before == snapshot()), source_manifest_sha256=receipts,
            bootstrap_protocol_sha256=before[str(PROTOCOL)], export_source_sha256=sha256_file(Path(__file__)),
            probability_decimal_text_preserved=True, previous_participant_aliases_verified=330,
            bootstrap_intervals=len(intervals), bootstrap_repeats=len(draws),
            primary_personalization=personal_report["three_arm_common_contrasts"][personal_report["primary"]])
        require(receipt["unchanged"], "Protected historical artifact changed")
        (directory / "verification.json").write_text(json.dumps(receipt, indent=2) + "\n")
        hashes = file_hashes(directory)
        (directory / "SHA256SUMS").write_text("".join(f"{digest}  {path}\n" for path, digest in hashes.items()))
        require(hashes == file_hashes(directory), "Local handoff hash mismatch")
        os.rename(directory, OUTPUT)
        prior.check_private(OUTPUT)
        require(hashes == file_hashes(OUTPUT), "Final handoff hash mismatch after publication")
        print(json.dumps(receipt, indent=2), flush=True)


if __name__ == "__main__":
    run()
