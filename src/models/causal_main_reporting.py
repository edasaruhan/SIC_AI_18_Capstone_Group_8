"""Evaluate frozen selections and compare against recorded historical predictions."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, average_precision_score, confusion_matrix, f1_score

from .category_target_experiment import independent_ap
from .causal_main_experiment import (
    CATEGORY_LOCAL, CATEGORY_REPORT, DATA, FEATURES, KEY, KINDS, LOCAL, MODELS,
    REPORT, RUN, TARGETS, V1_LOCAL, V1_REPORT, now, predict, read, require, save, verify_selection,
)
from .dataset_v1 import sha256_file

WINDOW = 1_800_000
HEADLINES = ["f1", "ap", "fp_per_participant_day"]
LEGACY_WINDOWS = Path("data/processed/dataset_v1/windows.csv.gz")
LEGACY_CATEGORY = CATEGORY_LOCAL.parent / "labels_category_v2/targets.csv.gz"
METADATA = Path("src/data/mobile_phone_use/pinfo.csv")


def metrics(frame):
    y, predicted = (frame[col].to_numpy(dtype=int) for col in ("y", "prediction"))
    tn, fp, fn, tp = map(int, np.bincount(2 * y + predicted, minlength=4))
    days = len(frame[["uuid", "prediction_local_day"]].drop_duplicates())
    return dict(f1=2 * tp / max(1, 2 * tp + fp + fn),
                ap=independent_ap(y, frame.score.to_numpy()),
                precision=tp / max(1, tp + fp), recall=tp / max(1, tp + fn),
                accuracy=(tp + tn) / len(frame), tp=tp, tn=tn, fp=fp, fn=fn,
                positive_rate=(tp + fn) / len(frame), predicted_positive_rate=(tp + fp) / len(frame),
                participants=int(frame.uuid.nunique()), windows=len(frame), participant_days=days,
                fp_per_participant_day=fp / days)


def fold_metrics(frame, scope, version):
    return pd.DataFrame([
        dict(scope=scope, version=version, target=target, model=model, fold=fold, **metrics(rows))
        for (target, model, fold), rows in frame.groupby(["target", "model", "fold"], sort=True)
    ])


def means(table):
    keys = ["scope", "version", "target", "model"]
    return table.groupby(keys, as_index=False).mean(numeric_only=True).drop(columns="fold")


def historical(folds):
    old = pd.read_csv(V1_LOCAL / "oof_predictions.csv", float_precision="round_trip")
    old = old.loc[old.model.isin(["Rule", "XGBoost"])].assign(target="base")
    cat = pd.read_csv(CATEGORY_LOCAL / "test_predictions.csv.gz", float_precision="round_trip")
    old = pd.concat([old, cat.assign(target="category_v2", model="XGBoost")], ignore_index=True)
    old = old.rename(columns={"participant_id": "uuid"})
    shifts = (pd.read_csv(METADATA).set_index("uuid").timezone.fillna(1) + 1) * 3600
    old["w_start_ms"] = ((old.w_start_s - old.uuid.map(shifts)) * 1000).astype("int64")
    old["target_start_ms"] = old.w_start_ms + WINDOW
    old["target_end_ms"] = old.w_start_ms + 2 * WINDOW
    old["prediction_local_day"] = (old.w_start_s + 1800) // 86400
    require(not old.duplicated(KEY + ["target", "model"]).any(), "historical predictions duplicate keys")
    owners = {uid: fold["fold"] for fold in folds for uid in fold["test"]}
    require(old.fold.eq(old.uuid.map(owners)).all(), "historical OOF ownership differs")
    for _, frame in old.groupby(["target", "model"]):
        require(len(frame) == 362255 and frame.uuid.nunique() == 330, "historical row census differs")
    v1, cat = read(V1_REPORT), read(CATEGORY_REPORT)
    refs = {
        ("base", "Rule"): next(row for row in v1["mean_metrics"] if row["model"] == "Rule"
                               and row["split"] == "test"),
        ("base", "XGBoost"): next(row for row in v1["mean_metrics"] if row["model"] == "XGBoost"
                                  and row["split"] == "test" and row["policy"] == "validation_selected"),
        ("category_v2", "XGBoost"): next(row for row in cat["comparison"] if row["target"] == "category_v2"
                                         and row["scope"] == "mean"),
    }
    cutoffs = {("base", row["fold"]): row["decision_threshold"] for row in v1["fold_results"]
               if row["model"] == "XGBoost" and row["policy"] == "validation_selected"}
    cutoffs.update({("category_v2", int(row["scope"])): row["threshold"] for row in cat["comparison"]
                    if row["target"] == "category_v2" and row["scope"] != "mean"})
    for (target, model, fold), frame in old.groupby(["target", "model", "fold"]):
        scores = frame.score.to_numpy()
        expected = scores > 0 if model == "Rule" else scores.astype("float32") >= cutoffs[target, fold]
        require(np.array_equal(expected, frame.prediction), "historical decision does not match frozen cutoff")
    natural = fold_metrics(old, "natural", "historical")
    for row in means(natural).itertuples():
        ref = refs[row.target, row.model]
        np.testing.assert_allclose([row.f1, row.ap, row.fp_per_participant_day],
                                  [ref["f1"], ref["pr_auc_ap"], ref["false_alerts_per_evaluated_participant_local_day"]],
                                  rtol=0, atol=1e-12)
    return old, natural


def transitions(left, right):
    keep = left.notna() & right.notna()
    a, b = (s.loc[keep].to_numpy(dtype=int) for s in (left, right))
    return dict(jointly_observed=len(a), unresolved=int((~keep).sum()),
                old_positive=int(a.sum()), new_positive=int(b.sum()),
                **dict(zip(("zero_to_zero", "zero_to_one", "one_to_zero", "one_to_one"),
                           map(int, np.bincount(2 * a + b, minlength=4)))))


def comparisons(new, old, common):
    mapping = dict(y_cert_any="new_base", category_any="new_category_v2")
    keys = common[KEY + list(mapping) + ["prediction_local_day"]].rename(columns=mapping)
    paired = old.drop(columns="prediction_local_day").merge(keys, on=KEY, validate="many_to_one")
    require(len(paired) == 3 * len(common), "historical recorded forecasts do not fully cover physical intersection")
    targets = []
    for target, part in paired.loc[paired.model.eq("XGBoost")].groupby("target"):
        targets.append(dict(comparison=f"historical_to_final_{target}", component="any",
                            **transitions(part.y, part[f"new_{target}"])))
    for kind in KINDS:
        targets.append(dict(comparison="final_base_to_category_v2", component=kind,
                            **transitions(common[f"y_cert_{kind}"], common[f"category_{kind}"])))
    # Source historical target components are keyed by shifted V1 epoch seconds;
    # the paired OOF rows already establish the exact physical key mapping.
    sources = {
        "base": (LEGACY_WINDOWS, ""),
        "category_v2": (LEGACY_CATEGORY, "_category_v2"),
    }
    for target, (path, suffix) in sources.items():
        cols = [f"y_next_{kind}{suffix}" for kind in KINDS]
        label = pd.read_csv(path, usecols=["uuid", "w_start_s", *cols])
        index = paired.loc[paired.model.eq("XGBoost") & paired.target.eq(target), KEY + ["w_start_s", "y"]]
        index = index.merge(label, on=["uuid", "w_start_s"], validate="one_to_one")
        require(len(index) == len(common) and np.array_equal(index.y, index[cols[-1]]),
                "recorded historical labels disagree with historical data")
        prefix = "y_cert_" if target == "base" else "category_"
        index = index.merge(common[KEY + [prefix + k for k in KINDS]], on=KEY, validate="one_to_one")
        for kind, col in zip(KINDS[:-1], cols[:-1]):
            targets.append(dict(comparison=f"historical_to_final_{target}", component=kind,
                                **transitions(index[col], index[prefix + kind])))
    previous_own = fold_metrics(paired, "common_own_label", "historical")
    paired["y"] = np.where(paired.target.eq("base"), paired.new_base, paired.new_category_v2).astype(int)
    previous_fixed = fold_metrics(paired, "common_new_label", "historical")
    matched = new.loc[~(new.model.eq("Rule") & new.target.eq("category_v2"))]
    current = [fold_metrics(matched, name, "final") for name in ("common_own_label", "common_new_label")]
    return pd.concat([previous_own, previous_fixed, *current], ignore_index=True), pd.DataFrame(targets)


def verify_forecasts(file, expected, common, folds, config):
    actual = pd.read_csv(file, float_precision="round_trip")
    pd.testing.assert_frame_equal(actual, expected.reset_index(drop=True), check_dtype=False)
    require(not actual.duplicated(KEY + ["target", "model"]).any(), "duplicate final forecast")
    for (fold, target, model), part in actual.groupby(["fold", "target", "model"], sort=True):
        membership = folds[fold - 1]
        subset = common.loc[common.uuid.isin(membership["test"])]
        pd.testing.assert_frame_equal(part[KEY].reset_index(drop=True), subset[KEY].reset_index(drop=True))
        require(np.array_equal(part.y, subset[TARGETS[target]]) and
                np.array_equal(part.prediction_local_day, subset.prediction_local_day),
                "stored forecast label or time differs")
        comparison = metrics(part)
        y, binary, scores = part.y, part.prediction, part.score
        tn, fp, fn, tp = confusion_matrix(y, binary, labels=[0, 1]).ravel()
        np.testing.assert_allclose(
            [comparison["f1"], comparison["ap"], comparison["accuracy"], comparison["fp_per_participant_day"]],
            [f1_score(y, binary), average_precision_score(y, scores), accuracy_score(y, binary),
             fp / len(set(zip(part.uuid, part.prediction_local_day)))], rtol=0, atol=1e-12)
        require([comparison[k] for k in ("tn", "fp", "fn", "tp")] == [tn, fp, fn, tp],
                "independent confusion counts differ")
        if model == "XGBoost":
            row = config["folds"][fold - 1]
            saved = row["base_candidates"][row["base_winner"]] if target == "base" else row[target]
            restored = joblib.load(MODELS / saved["model"])
            np.testing.assert_array_equal(restored.predict_scores(subset[FEATURES]), scores)
            np.testing.assert_array_equal(restored.predict(subset[FEATURES]), binary)
            require(part.threshold.eq(saved["threshold"]).all(), "stored cutoff differs")
    rule = actual.loc[actual.model.eq("Rule")]
    base, category = (rule.loc[rule.target.eq(t), KEY + ["score", "prediction"]].reset_index(drop=True)
                      for t in TARGETS)
    pd.testing.assert_frame_equal(base, category)
    return actual


def difference_figure(output, deltas):
    labels = {
        ("category_v2_minus_base", "Rule"): "Category_v2 − temel · Sabit kural",
        ("category_v2_minus_base", "XGBoost"): "Category_v2 − temel · XGBoost",
        ("xgboost_minus_rule", "base"): "XGBoost − sabit kural · Temel",
        ("xgboost_minus_rule", "category_v2"): "XGBoost − sabit kural · Category_v2",
    }
    names = [labels[r.comparison, r.condition] for r in deltas.itertuples()]
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.4), layout="constrained")
    fig.suptitle("Nihai ana deney • 356.918 ortak çift • üç kat ortalaması farkları",
                 fontsize=13, fontweight="bold")
    for i, (ax, key, title) in enumerate(zip(axes, HEADLINES, ("Δ F1", "Δ AP", "Δ FP / kişi-gün"))):
        values = deltas[key].to_numpy()
        bars = ax.barh(range(len(deltas)), values, color=np.where(values >= 0, "#106985", "#a65334"))
        ax.axvline(0, lw=0.8, color="#303c43")
        ax.set_yticks(range(len(deltas)), names if i == 0 else [])
        ax.invert_yaxis()
        ax.set_title(title)
        margin = max(abs(values)) * .42
        ax.set_xlim(min(0, min(values)) - margin, max(0, max(values)) + margin)
        ax.bar_label(bars, labels=[f"{x:+.3f}" for x in values], padding=4, fontsize=8)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.tick_params(axis="y", length=0, labelsize=8)
    fig.savefig(output / "metric_differences.png", dpi=200)
    plt.close(fig)


def figures(output, average, current):
    labels = {"base": "Temel hedef", "category_v2": "Category_v2", "Rule": "Sabit kural",
              "XGBoost": "XGBoost", "historical": "Tarihsel", "final": "Nihai"}
    blocks = [
        ("Nihai ana deney", average.query("scope == 'natural' and version == 'final'"), "final_main"),
        ("Doğal kapsamlar • 362.255 tarihsel / 356.918 nihai", average.query("scope == 'natural'"), "natural_comparison"),
        ("356.918 ortak çift • her sürümün kendi hedefi", average.query("scope == 'common_own_label'"), "common_own_label"),
        ("356.918 ortak çift • her iki skor yeni hedefle", average.query("scope == 'common_new_label'"), "common_new_label"),
    ]
    for title, data, filename in blocks:
        fig, axes = plt.subplots(1, 3, figsize=(12, 4.25), layout="constrained")
        names = [f"{labels[r.target]} · {labels[r.model]}\n{labels[r.version]}" for r in data.itertuples()]
        color = ["#106985" if v == "final" else "#8b96a2" for v in data.version]
        fig.suptitle(title, fontsize=14, fontweight="bold")
        for j, (ax, key, label) in enumerate(zip(axes, HEADLINES, ("F1", "Average Precision", "Yanlış pozitif / kişi-gün"))):
            bars = ax.barh(range(len(data)), data[key], color=color, height=.66)
            ax.set_yticks(range(len(data)), names if j == 0 else [])
            ax.invert_yaxis()
            ax.set_title(label)
            ax.set_xlim(0, max(data[key]) * 1.24)
            ax.bar_label(bars, fmt="%.3f", padding=3, fontsize=8)
            ax.spines[["top", "right", "left"]].set_visible(False)
            ax.tick_params(axis="y", length=0, labelsize=8)
        fig.savefig(output / f"{filename}.png", dpi=200)
        plt.close(fig)
    fig, axes = plt.subplots(2, 2, figsize=(8, 7), layout="constrained")
    for ax, ((target, model), rows) in zip(axes.flat, current.groupby(["target", "model"]), strict=True):
        m = np.array([[rows.tn.sum(), rows.fp.sum()], [rows.fn.sum(), rows.tp.sum()]])
        ax.imshow(m, cmap="Blues", vmin=0, vmax=m.max())
        for i, j in np.ndindex(2, 2):
            ax.text(j, i, f"{m[i,j]:,}".replace(",", "."), ha="center", va="center",
                    color="white" if m[i,j] > .55 * m.max() else "#182b38")
        ax.set(xticks=[0, 1], yticks=[0, 1], xticklabels=["Negatif", "Pozitif"],
               yticklabels=["Negatif", "Pozitif"], xlabel="Karar", ylabel="Vekil hedef",
               title=f"{labels[target]} · {labels[model]}")
    fig.suptitle("Nihai ana deney • üç dış test katının toplamı", fontsize=14, fontweight="bold")
    fig.savefig(output / "confusion_matrices.png", dpi=200)
    plt.close(fig)


def evaluate(common, folds, protected):
    require(not REPORT.exists() and not (LOCAL / "test_predictions.csv.gz").exists(), "evaluation outputs exist")
    snapshot = read(protected)
    require(all(str(path) in snapshot and sha256_file(path) == snapshot[str(path)]
                for path in [V1_REPORT, CATEGORY_REPORT, DATA / "manifest.json"]),
            "protected historical source mismatch")
    config = verify_selection(common, folds)
    old, historical_natural = historical(folds)
    current = predict(common, folds, config)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=f".{RUN}-", dir=REPORT.parent) as directory:
        stage = Path(directory)
        file = stage / "test_predictions.csv.gz"
        current.to_csv(file, index=False)
        current = verify_forecasts(file, current, common, folds, config)
        natural = fold_metrics(current, "natural", "final")
        paired, target = comparisons(current, old, common)
        table = pd.concat([historical_natural, natural, paired], ignore_index=True)
        average = means(table)
        output = stage / "report"
        output.mkdir()
        table.to_csv(output / "fold_metrics.csv", index=False)
        average.to_csv(output / "mean_metrics.csv", index=False)
        target.to_csv(output / "label_transitions.csv", index=False)
        headline = average.query("scope == 'natural' and version == 'final'")
        alt = headline.set_index(["target", "model"])
        deltas = []
        for model in ("Rule", "XGBoost"):
            deltas.append(dict(comparison="category_v2_minus_base", condition=model,
                               **(alt.loc[("category_v2", model), HEADLINES].astype(float)
                                  - alt.loc[("base", model), HEADLINES].astype(float)).to_dict()))
        for label in TARGETS:
            deltas.append(dict(comparison="xgboost_minus_rule", condition=label,
                               **(alt.loc[(label, "XGBoost"), HEADLINES].astype(float)
                                  - alt.loc[(label, "Rule"), HEADLINES].astype(float)).to_dict()))
        pd.DataFrame(deltas).to_csv(output / "metric_differences.csv", index=False)
        selections = []
        for row in config["folds"]:
            base = row["base_candidates"][row["base_winner"]]
            for target_name, choice in (("base", base), ("category_v2", row["category_v2"])):
                selections.append(dict(fold=row["fold"], target=target_name, **choice["overrides"],
                                       threshold=choice["threshold"], validation_f1=choice["validation_f1"]))
        pd.DataFrame(selections).to_csv(output / "selection.csv", index=False)
        figures(output, average, natural)
        difference_figure(output, pd.DataFrame(deltas))
        mismatches = [p for p, digest in snapshot.items() if sha256_file(p) != digest]
        require(not mismatches, f"protected artefacts changed: {mismatches[:5]}")
        results = dict(run=RUN, uncertainty_screened_common_dataset=356918, fits=config["fits"],
                       evaluated_utc=now(), selection_frozen_utc=config["frozen_utc"],
                       selection_sha256=sha256_file(LOCAL / "selection.json"),
                       means=average.to_dict("records"), folds=table.to_dict("records"),
                       selection=selections, label_transitions=target.to_dict("records"),
                       differences=deltas, predictions_sha256=sha256_file(file),
                       protected_files=len(snapshot), changed_protected_files=0,
                       checks={"historical_reference_metrics": True, "round_trip_predictions": len(current),
                               "evaluation_models_replayed": 6, "validation_models_replayed": 12,
                               "same_rules_both_targets": True, "physical_keys_and_labels": True})
        save(output / "results.json", results)
        local_files = {p.name: sha256_file(p) for p in LOCAL.iterdir() if p.is_file()}
        local_files["test_predictions.csv.gz"] = sha256_file(file)
        save(output / "manifest.json", dict(run=RUN, local=local_files,
             models={p.name: sha256_file(p) for p in MODELS.iterdir()},
             report={p.name: sha256_file(p) for p in output.iterdir()},
             provenance={str(p): sha256_file(p) for p in (Path(__file__),
                         Path(__file__).with_name("causal_main_experiment.py"), DATA / "manifest.json",
                         LEGACY_WINDOWS, LEGACY_CATEGORY)}))
        file.rename(LOCAL / file.name)
        output.rename(REPORT)
    print(f"Verified {len(current)} OOF rows and {len(snapshot)} protected files", flush=True)
