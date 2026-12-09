"""Run the uncertainty-screened MPU main experiment in separate fit/test phases."""

import argparse
from datetime import datetime, timezone
import importlib.metadata
import json
from pathlib import Path
import platform
from tempfile import TemporaryDirectory

import joblib
import numpy as np
import pandas as pd

from .causal_dataset_v1 import ROLES, frozen_memberships, load_dataset
from .dataset_v1 import V1_FEATURES, sha256_file
from .features import prepare_features
from .refinement_exploration import CANDIDATES, causal_rule_scores
from .threshold_exploration import DECISION_GRID, select_decision_threshold
from .tree_models import XGBoostModel

DATA = Path("data/processed/mpu_causal_v1_final")
RUN = "mpu_causal_v1_main_v1"
LOCAL = Path("data/processed/paper_experiments") / RUN
MODELS = Path("models/paper_experiments") / RUN
REPORT = Path("reports/paper_experiments") / RUN
V1_LOCAL = Path("data/processed/model_refinement_dataset_v1")
V1_REPORT = Path("reports/model_refinement_dataset_v1/results.json")
CATEGORY_LOCAL = Path("data/processed/paper_experiments/target_definition/category_v2_xgboost")
CATEGORY_REPORT = Path("reports/paper_experiments/target_definition/category_v2_xgboost/results.json")
PROTOCOL = Path("documents/mpu_causal_v1_main_experiment.md")
KEY = ["uuid", "w_start_ms", "target_start_ms", "target_end_ms"]
FEATURES = [spec.name for spec in V1_FEATURES]
TARGETS = {"base": "y_cert_any", "category_v2": "category_any"}
COUNTS = [(188954, 48977, 118987), (191742, 46153, 119023), (188066, 49944, 118908)]
KINDS = ("long", "night", "rapid", "any")


def read(path):
    return json.loads(path.read_text())


def save(path, value):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write("\n")


def require(flag, message):
    if not flag:
        raise ValueError(message)


def now():
    return datetime.now(timezone.utc).isoformat()


def census(frame):
    return dict(rows=len(frame), participants=int(frame.uuid.nunique()),
                base_positive=int(frame.y_cert_any.sum()),
                category_positive=int(frame.category_any.sum()))


def preflight():
    windows, folds, manifest = load_dataset(DATA)
    stored = frozen_memberships(V1_LOCAL / "local_details.json", CATEGORY_LOCAL / "fold_memberships.json")
    require(folds == stored, "final and historical fold memberships disagree")
    contract = read(DATA / "experiment_scopes.json")
    require(manifest["release"] == "final" and contract["features"] == FEATURES
            and contract["physical_key"] == KEY, "incorrect data release or feature contract")
    category = pd.read_csv(DATA / "category_v2_labels.csv.gz",
                           dtype={f"y_cert_{kind}": "Int8" for kind in KINDS})
    require(len(category) == len(windows), "category grid size differs")
    require(category[KEY + ["target_ok"]].equals(windows[KEY + ["target_ok"]]),
            "category physical keys or eligibility differ")
    source = windows[KEY + ["prediction_local_day", "target_ok", *FEATURES,
                           *[f"y_cert_{kind}" for kind in KINDS]]].copy()
    for kind in KINDS:
        source[f"category_{kind}"] = category[f"y_cert_{kind}"]
    roster = {uid for fold in folds for uid in fold["test"]}
    common = source.loc[source.uuid.isin(roster) & source.target_ok
                        & source.y_cert_any.notna() & source.category_any.notna()].copy()
    require(census(common) == dict(rows=356918, participants=330, base_positive=40425,
                                  category_positive=28690), "unexpected main cohort counts")
    for membership, expected in zip(folds, COUNTS, strict=True):
        for role, n in zip(ROLES, expected, strict=True):
            part = common.loc[common.uuid.isin(membership[role])]
            sums = census(part)
            reported = contract["scopes"]["main_uncertainty_screened"]["folds"][str(membership["fold"])][role]
            require(len(part) == n and set(part.uuid) == set(membership[role])
                    and sums["base_positive"] == reported["base"]["positive"]
                    and sums["category_positive"] == reported["category_v2"]["positive"]
                    and all(part[col].nunique() == 2 for col in TARGETS.values()), "unexpected fold census")
    return common, folds


def fingerprint(frame):
    import hashlib
    keys = pd.util.hash_pandas_object(frame, index=False).to_numpy()
    return hashlib.sha256(keys.tobytes()).hexdigest()


def environment():
    return {"python": platform.python_version(), **{name: importlib.metadata.version(name)
            for name in ("numpy", "pandas", "scikit-learn", "xgboost", "joblib", "matplotlib")}}


def fit_candidate(x, labels, val, val_labels, params, model_dir, name, index):
    model = XGBoostModel(features=V1_FEATURES, **params).fit(x, labels)
    fitted = model.pipeline_.named_steps["imputer"]
    np.testing.assert_allclose(fitted.statistics_, x.median().fillna(0), rtol=0, atol=0)
    np.testing.assert_array_equal(fitted.indicator_.features_, np.flatnonzero(x.isna().any()))
    scores = model.predict_scores(val).astype(float)
    threshold, curve = select_decision_threshold(val_labels, scores)
    model.decision_threshold = threshold
    path = model_dir / f"{name}.joblib"
    joblib.dump(model, path)
    result = dict(index=index, overrides=params, params=model.params, threshold=threshold,
                  validation_f1=max(r["validation_f1"] for r in curve), curve=curve,
                  model=path.name, sha256=sha256_file(path), train_medians=fitted.statistics_.tolist(),
                  missing_indicators=fitted.indicator_.features_.tolist())
    return result, scores


def fit(common, folds):
    require(not LOCAL.exists() and not MODELS.exists() and not REPORT.exists(), "experiment paths already exist")
    history = read(V1_REPORT)
    candidates = CANDIDATES["XGBoost"]
    require(candidates == history["protocol"]["candidates"]["XGBoost"]
            and DECISION_GRID == tuple(history["protocol"]["decision_grid"])
            and XGBoostModel(features=V1_FEATURES).params == history["fixed_parameters"]["XGBoost"],
            "historical XGBoost settings differ")
    require(environment() == history["environment"], "runtime differs from the historical fit environment")
    for root in (LOCAL.parent, MODELS.parent):
        root.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=f".{RUN}-", dir=LOCAL.parent) as lt, \
         TemporaryDirectory(prefix=f".{RUN}-", dir=MODELS.parent) as mt:
        local, model_dir = Path(lt) / RUN, Path(mt) / RUN
        local.mkdir()
        model_dir.mkdir()
        records = []
        for fold in folds:
            fold_id = fold["fold"]
            train = common.loc[common.uuid.isin(fold["training"])]
            val = common.loc[common.uuid.isin(fold["validation"])]
            x, vx = (prepare_features(f, V1_FEATURES) for f in (train, val))
            validation = val[KEY + list(TARGETS.values())].copy()
            base = []
            for index, params in enumerate(candidates):
                name = f"fold_{fold_id}_base_{index + 1}"
                row, scores = fit_candidate(x, train.y_cert_any.astype(int), vx,
                                            val.y_cert_any.astype(int), params, model_dir, name, index)
                validation[name] = scores
                base.append(row)
                print(f"Fit {name} completed", flush=True)
            chosen = max(base, key=lambda r: (r["validation_f1"], -r["index"]))
            name = f"fold_{fold_id}_category_v2"
            category, scores = fit_candidate(x, train.category_any.astype(int), vx, val.category_any.astype(int),
                                             chosen["overrides"], model_dir, name, chosen["index"])
            validation[name] = scores
            file = local / f"fold_{fold_id}_validation.csv.gz"
            validation.to_csv(file, index=False)
            records.append(dict(fold=fold_id, base_candidates=base, base_winner=chosen["index"],
                                category_v2=category, validation_file=file.name,
                                validation_sha256=sha256_file(file),
                                fit_rows=census(train), validation_rows=census(val),
                                fit_input_sha256=fingerprint(train[KEY + FEATURES + list(TARGETS.values())]),
                                validation_input_sha256=fingerprint(val[KEY + FEATURES + list(TARGETS.values())])))
            print(f"Fit {name} completed", flush=True)
        configuration = dict(run=RUN, fits=sum(len(r["base_candidates"]) + 1 for r in records),
                             frozen_utc=now(), dataset_sha256=sha256_file(DATA / "manifest.json"),
                             memberships_sha256=sha256_file(DATA / "fold_memberships.json"),
                             protocol_sha256=sha256_file(PROTOCOL),
                             features=FEATURES, environment=environment(), folds=records,
                             threshold_grid=list(DECISION_GRID), early_stopping=False, refit=False,
                             imputation={"strategy": "median", "add_indicator": True, "keep_empty_features": True})
        require(configuration["fits"] == 12 and len(list(model_dir.glob("*.joblib"))) == 12,
                "incorrect fit count")
        save(local / "selection.json", configuration)
        save(local / "selection_receipt.json", {"sha256": sha256_file(local / "selection.json")})
        require(not MODELS.exists() and not LOCAL.exists(), "experiment paths already exist")
        model_dir.rename(MODELS)
        local.rename(LOCAL)


def verify_selection(common, folds):
    path = LOCAL / "selection.json"
    config = read(path)
    require(sha256_file(path) == read(LOCAL / "selection_receipt.json")["sha256"]
            and config["dataset_sha256"] == sha256_file(DATA / "manifest.json")
            and config["memberships_sha256"] == sha256_file(DATA / "fold_memberships.json")
            and config["features"] == FEATURES and config["fits"] == 12, "frozen selection mismatch")
    for record, fold in zip(config["folds"], folds, strict=True):
        require(record["fold"] == fold["fold"], "frozen fold order differs")
        val = common.loc[common.uuid.isin(fold["validation"])]
        train = common.loc[common.uuid.isin(fold["training"])]
        cols = KEY + FEATURES + list(TARGETS.values())
        require(fingerprint(train[cols]) == record["fit_input_sha256"]
                and fingerprint(val[cols]) == record["validation_input_sha256"], "selection data mismatch")
        path = LOCAL / record["validation_file"]
        require(sha256_file(path) == record["validation_sha256"], "validation scores changed")
        scores = pd.read_csv(path, float_precision="round_trip")
        pd.testing.assert_frame_equal(scores[KEY + list(TARGETS.values())],
                                      val[KEY + list(TARGETS.values())].reset_index(drop=True), check_dtype=False)
        for label, candidate in [*(("y_cert_any", x) for x in record["base_candidates"]),
                                 ("category_any", record["category_v2"])]:
            stem = Path(candidate["model"]).stem
            model_path = MODELS / candidate["model"]
            require(sha256_file(model_path) == candidate["sha256"], "frozen model hash mismatch")
            model = joblib.load(model_path)
            require(model.params == candidate["params"] and model.decision_threshold == candidate["threshold"]
                    and [spec.name for spec in model.features] == FEATURES, "frozen model configuration differs")
            np.testing.assert_allclose(model.pipeline_.named_steps["imputer"].statistics_,
                                       prepare_features(train, V1_FEATURES).median().fillna(0), rtol=0, atol=0)
            np.testing.assert_array_equal(model.predict_scores(val[FEATURES]), scores[stem])
            threshold, curve = select_decision_threshold(scores[label], scores[stem])
            require(threshold == candidate["threshold"] and curve == candidate["curve"], "selection differs")
        best = max(record["base_candidates"], key=lambda r: (r["validation_f1"], -r["index"]))
        require(best["index"] == record["base_winner"]
                and best["overrides"] == record["category_v2"]["overrides"], "shared configuration differs")
    return config


def predict(common, folds, config):
    frames = []
    for record, membership in zip(config["folds"], folds, strict=True):
        test = common.loc[common.uuid.isin(membership["test"])]
        x = test[FEATURES]
        rule = causal_rule_scores(x)
        selected = record["base_candidates"][record["base_winner"]]
        for target, candidate in (("base", selected), ("category_v2", record["category_v2"])):
            model = joblib.load(MODELS / candidate["model"])
            scores = model.predict_scores(x).astype(float)
            for name, score, threshold in (("Rule", rule, 0.0), ("XGBoost", scores, candidate["threshold"])):
                part = test[KEY + ["prediction_local_day"]].copy()
                part["fold"], part["model"], part["target"] = membership["fold"], name, target
                part["score"], part["threshold"] = score, threshold
                part["decision_rule"] = "score > 0" if name == "Rule" else "score >= threshold"
                part["prediction"] = (score > 0 if name == "Rule" else score >= threshold).astype("int8")
                part["y"] = test[TARGETS[target]].astype("int8")
                frames.append(part)
    return pd.concat(frames, ignore_index=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("preflight", "fit", "evaluate"))
    parser.add_argument("--protected", type=Path)
    args = parser.parse_args()
    common, folds = preflight()
    print(census(common), flush=True)
    if args.phase == "fit":
        fit(common, folds)
    elif args.phase == "evaluate":
        from .causal_main_reporting import evaluate
        require(args.protected is not None, "--protected is required for evaluation")
        evaluate(common, folds, args.protected)


if __name__ == "__main__":
    main()
