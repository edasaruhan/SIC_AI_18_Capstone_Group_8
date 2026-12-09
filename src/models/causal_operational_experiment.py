"""Fit/evaluate the frozen-configuration operational-label sensitivity run."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

import joblib
import numpy as np
import pandas as pd

from . import causal_main_experiment as main
from .causal_dataset_v1 import load_dataset
from .dataset_v1 import V1_FEATURES, sha256_file
from .features import prepare_features

RUN = "mpu_causal_v1_operational_v1"
LOCAL = main.LOCAL.parent / RUN
MODELS = main.MODELS.parent / RUN
REPORT = main.REPORT.parent / RUN
PROTOCOL = Path("documents/mpu_causal_v1_operational_sensitivity.md")
LABELS = {"base": "y_next_any", "category_v2": "category_any"}
COUNTS = [(191505, 49781, 120664), (194356, 46969, 120625), (190607, 50682, 120661)]
SIZE = 361950
KEY = main.KEY
FEATURES = main.FEATURES
require = main.require


def check_main_artifacts():
    artifacts = main.read(main.REPORT / "manifest.json")
    for group, root in (("report", main.REPORT), ("local", main.LOCAL), ("models", main.MODELS)):
        for name, digest in artifacts[group].items():
            require(sha256_file(root / name) == digest, f"main artifact changed: {name}")
    selection = main.read(main.LOCAL / "selection.json")
    require(sha256_file(main.LOCAL / "selection.json")
            == main.read(main.LOCAL / "selection_receipt.json")["sha256"]
            and selection["dataset_sha256"] == sha256_file(main.DATA / "manifest.json")
            and selection["memberships_sha256"] == sha256_file(main.DATA / "fold_memberships.json")
            and selection["features"] == FEATURES and selection["fits"] == 12
            and selection["threshold_grid"] == list(main.DECISION_GRID)
            and selection["environment"] == main.environment(), "main selection or runtime differs")
    return selection


def preflight():
    primary, folds = main.preflight()
    windows, stored, _ = load_dataset(main.DATA)
    require(folds == stored, "frozen roles disagree")
    category = pd.read_csv(main.DATA / "category_v2_labels.csv.gz",
                           dtype={f"{prefix}_{kind}": "Int8" for kind in main.KINDS
                                  for prefix in ("y_next", "y_cert")})
    require(category[KEY + ["target_ok"]].equals(windows[KEY + ["target_ok"]]), "category keys differ")
    roster = {u for fold in folds for u in fold["test"]}
    keep = windows.uuid.isin(roster) & windows.target_ok
    op = windows.loc[keep, KEY + ["prediction_local_day", "y_cert_any", *FEATURES,
                                 *[f"y_next_{k}" for k in main.KINDS]]].copy()
    for kind in main.KINDS:
        op[f"category_{kind}"] = category.loc[keep, f"y_next_{kind}"]
    op["category_screened"] = category.loc[keep, "y_cert_any"]
    require(len(op) == SIZE and op.uuid.nunique() == 330
            and int(op.y_next_any.sum()) == 42061 and int(op.category_any.sum()) == 30016
            and op[list(LABELS.values())].notna().all().all(), "unexpected operational census")
    op["primary"] = op.y_cert_any.notna() & op.category_screened.notna()
    matched = op.loc[op.primary, KEY + FEATURES + ["prediction_local_day", *LABELS.values()]]
    source = primary.rename(columns={"y_cert_any": "y_next_any"})
    pd.testing.assert_frame_equal(matched.reset_index(drop=True),
                                  source[matched.columns].reset_index(drop=True), check_exact=True)
    contract = main.read(main.DATA / "experiment_scopes.json")["scopes"]["sensitivity_operational"]["folds"]
    for fold, counts in zip(folds, COUNTS, strict=True):
        for role, amount in zip(main.ROLES, counts, strict=True):
            part = op.loc[op.uuid.isin(fold[role])]
            recorded = contract[str(fold["fold"])][role]
            require(len(part) == amount and set(part.uuid) == set(fold[role])
                    and int(part.y_next_any.sum()) == recorded["base"]["positive"]
                    and int(part.category_any.sum()) == recorded["category_v2"]["positive"], "incorrect fold census")
    old = pd.read_csv("data/processed/dataset_v1/windows.csv.gz", usecols=["uuid", "w_start_s", "target_ok"])
    old = old.loc[old.target_ok & old.uuid.isin(roster)].copy()
    shifts = pd.read_csv("src/data/mobile_phone_use/pinfo.csv").set_index("uuid").timezone.fillna(1) + 1
    old["w_start_ms"] = (old.w_start_s - old.uuid.map(shifts) * 3600) * 1000
    old = old.merge(windows[["uuid", "w_start_ms", "target_within_archive", "target_ok"]],
                    on=["uuid", "w_start_ms"], suffixes=("_old", ""), validate="one_to_one")
    require(len(old) == 362255 and int((~old.target_ok).sum()) == 305
            and (~old.loc[~old.target_ok, "target_within_archive"]).all(), "recording-end exclusion differs")

    added = op.loc[~op.primary]
    counts = []
    for name, mask in (
        ("base_only_uncertain", added.y_cert_any.isna() & added.category_screened.notna()),
        ("category_only_uncertain", added.y_cert_any.notna() & added.category_screened.isna()),
        ("both_uncertain", added.y_cert_any.isna() & added.category_screened.isna()),
    ):
        subset = added.loc[mask]
        counts.append(dict(reason=name, rows=len(subset), people=int(subset.uuid.nunique()),
                           base_positive=int(subset.y_next_any.sum()), category_positive=int(subset.category_any.sum())))
    require(sum(r["rows"] for r in counts) == 5032, "unexpected additional coverage")
    return op, folds, counts


def fit(op, folds, source):
    require(not any(path.exists() for path in (LOCAL, MODELS, REPORT)), "sensitivity outputs already exist")
    with TemporaryDirectory(prefix=f".{RUN}-", dir=LOCAL.parent) as ldir, \
         TemporaryDirectory(prefix=f".{RUN}-", dir=MODELS.parent) as mdir:
        local, models = Path(ldir) / RUN, Path(mdir) / RUN
        local.mkdir()
        models.mkdir()
        records = []
        for fold, previous in zip(folds, source["folds"], strict=True):
            number = fold["fold"]
            require(number == previous["fold"], "main selection order differs")
            selected = previous["base_candidates"][previous["base_winner"]]
            require(selected["overrides"] == previous["category_v2"]["overrides"]
                    == {"max_depth": 5, "n_estimators": 150}, "unexpected frozen configuration")
            training, validation = (op.loc[op.uuid.isin(fold[role])] for role in ("training", "validation"))
            x, vx = (prepare_features(frame, V1_FEATURES) for frame in (training, validation))
            labels = list(LABELS.values())
            evidence = validation[KEY + labels].copy()
            entry = {"fold": number}
            for target, label in LABELS.items():
                name = f"fold_{number}_{target}"
                result, scores = main.fit_candidate(x, training[label].astype(int), vx,
                    validation[label].astype(int), selected["overrides"], models, name, selected["index"])
                historical = selected if target == "base" else previous["category_v2"]
                require(result["params"] == historical["params"], "fit settings differ from main")
                entry[target] = result
                evidence[name] = scores
                print(f"Fit {name} completed", flush=True)
            file = local / f"fold_{number}_validation.csv.gz"
            evidence.to_csv(file, index=False)
            columns = KEY + FEATURES + labels
            entry.update(validation_file=file.name, validation_sha256=sha256_file(file),
                         fit_input_sha256=main.fingerprint(training[columns]),
                         validation_input_sha256=main.fingerprint(validation[columns]))
            records.append(entry)
        require(len(list(models.glob("*.joblib"))) == 6, "unexpected fit count")
        main.save(local / "selection.json", dict(run=RUN, fits=6, frozen_utc=main.now(), folds=records,
                  main_selection_sha256=sha256_file(main.LOCAL / "selection.json"),
                  dataset_sha256=sha256_file(main.DATA / "manifest.json"), environment=main.environment(),
                  protocol_sha256=sha256_file(PROTOCOL), features=FEATURES,
                  threshold_grid=list(main.DECISION_GRID), refit=False, early_stopping=False))
        main.save(local / "selection_receipt.json", {"sha256": sha256_file(local / "selection.json")})
        models.rename(MODELS)
        local.rename(LOCAL)


def verify_selection(op, folds, source):
    path = LOCAL / "selection.json"
    config = main.read(path)
    require(sha256_file(path) == main.read(LOCAL / "selection_receipt.json")["sha256"]
            and config["main_selection_sha256"] == sha256_file(main.LOCAL / "selection.json")
            and config["dataset_sha256"] == sha256_file(main.DATA / "manifest.json")
            and config["environment"] == main.environment() and config["features"] == FEATURES
            and config["fits"] == 6 and config["threshold_grid"] == list(main.DECISION_GRID),
            "sensitivity selection receipt differs")
    for record, fold, previous in zip(config["folds"], folds, source["folds"], strict=True):
        require(record["fold"] == fold["fold"] == previous["fold"], "fold ordering differs")
        train, val = (op.loc[op.uuid.isin(fold[role])] for role in ("training", "validation"))
        cols = KEY + FEATURES + list(LABELS.values())
        require(main.fingerprint(train[cols]) == record["fit_input_sha256"]
                and main.fingerprint(val[cols]) == record["validation_input_sha256"], "fit inputs differ")
        file = LOCAL / record["validation_file"]
        require(sha256_file(file) == record["validation_sha256"], "validation file differs")
        scores = pd.read_csv(file, float_precision="round_trip")
        pd.testing.assert_frame_equal(scores[KEY + list(LABELS.values())],
             val[KEY + list(LABELS.values())].reset_index(drop=True), check_dtype=False)
        for target, label in LABELS.items():
            chosen = record[target]
            historical = previous["base_candidates"][previous["base_winner"]] if target == "base" else previous[target]
            require(chosen["params"] == historical["params"], "main model configuration differs")
            loaded = restore(MODELS, chosen)
            x = prepare_features(train, V1_FEATURES)
            imputer = loaded.pipeline_.named_steps["imputer"]
            np.testing.assert_allclose(imputer.statistics_, x.median().fillna(0), atol=0, rtol=0)
            np.testing.assert_array_equal(imputer.indicator_.features_, np.flatnonzero(x.isna().any()))
            saved = scores[Path(chosen["model"]).stem]
            np.testing.assert_array_equal(loaded.predict_scores(val[FEATURES]), saved)
            threshold, curve = main.select_decision_threshold(val[label].astype(int), saved)
            require(threshold == chosen["threshold"] and curve == chosen["curve"], "validation replay differs")
    return config


def restore(directory, entry):
    path = directory / entry["model"]
    require(sha256_file(path) == entry["sha256"], "model checksum differs")
    model = joblib.load(path)
    require(model.params == entry["params"] and model.decision_threshold == entry["threshold"]
            and [spec.name for spec in model.features] == FEATURES, "model configuration differs")
    return model


def forecasts(op, folds, selection, *, fixed_main):
    frames = []
    for fold, entry in zip(folds, selection["folds"], strict=True):
        test = op.loc[op.uuid.isin(fold["test"])]
        rule = main.causal_rule_scores(test[FEATURES])
        directory = main.MODELS if fixed_main else MODELS
        for target, label in LABELS.items():
            chosen = entry["base_candidates"][entry["base_winner"]] if fixed_main and target == "base" else entry[target]
            model = restore(directory, chosen)
            xgb = model.predict_scores(test[FEATURES]).astype(float)
            for name, score, threshold in (("Rule", rule, 0.0), ("XGBoost", xgb, chosen["threshold"])):
                frame = test[KEY + ["prediction_local_day", "primary"]].copy()
                frame["fold"], frame["model"], frame["target"] = fold["fold"], name, target
                frame["score"], frame["threshold"] = score, threshold
                frame["decision_rule"] = "score > 0" if name == "Rule" else "score >= threshold"
                frame["prediction"] = (score > 0 if name == "Rule" else score >= threshold).astype("int8")
                frame["y"] = test[label].astype("int8")
                frames.append(frame)
    return pd.concat(frames, ignore_index=True)


def cli():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("fit", "evaluate", "preflight"))
    parser.add_argument("--protected", type=Path)
    args = parser.parse_args()
    op, folds, excluded = preflight()
    print(f"Verified {len(op)} operational / {int(op.primary.sum())} main pairs: {excluded}", flush=True)
    source = check_main_artifacts()
    if args.phase == "fit":
        fit(op, folds, source)
    elif args.phase == "evaluate":
        from .causal_operational_reporting import evaluate
        require(args.protected is not None, "--protected is required")
        evaluate(op, folds, excluded, source, args.protected)


if __name__ == "__main__":
    cli()
