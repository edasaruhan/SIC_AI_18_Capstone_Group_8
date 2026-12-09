"""Controlled XGBoost comparison of the frozen V1 and category_v2 targets."""

import argparse
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import re
from time import perf_counter

import joblib
import numpy as np
import pandas as pd

from .category_targets import ALT_COLUMNS, BASE_COLUMNS, FIRST_APP_S, KEYS, transition
from .dataset_v1 import V1_FEATURES, load_v1, sha256_file
from .refinement_exploration import v1_metrics
from .threshold_exploration import DECISION_GRID, participant_splits, select_decision_threshold
from .tree_models import XGBoostModel


PAPER = Path("paper_experiments/target_definition")
LABELS = Path("data/processed") / PAPER / "labels_category_v2"
V1_REPORT = Path("reports/model_refinement_dataset_v1/results.json")
V1_LOCAL = Path("data/processed/model_refinement_dataset_v1")
V1_MODELS = Path("models/refinement_dataset_v1")
FEATURES = [feature.name for feature in V1_FEATURES]
TARGET = ALT_COLUMNS[-1]
FP_DAY = "false_alerts_per_evaluated_participant_local_day"
DAYS = "evaluated_participant_local_days"
RATES = ("f1", "pr_auc_ap", FP_DAY, "precision", "recall", "positive_rate")
METRICS = (*RATES, "confusion_matrix", "rows", "positive_rows", DAYS)
PREDICTION_KEYS = ["participant_id", "w_start_s", "fold", "y"]


@dataclass
class Experiment:
    table: pd.DataFrame
    splits: list
    memberships: list
    baseline: dict
    baseline_means: dict
    settings: dict
    sources: dict
    environment: dict


def read_json(path):
    return json.loads(path.read_text())


def write_json(path, value):
    with path.open("x") as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write("\n")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def v1_snapshot():
    roots = (Path("data/processed/dataset_v1"), V1_LOCAL, V1_REPORT.parent, V1_MODELS,
             Path("models/mobile/dataset_v1-xgboost-fold-1-v1"))
    files = [p for root in roots for p in sorted(root.rglob("*"))
             if p.is_file() and "__pycache__" not in p.parts and p.name != ".DS_Store"]
    files.append(Path("src/data/mpu_pipeline.py"))
    return {str(p): sha256_file(p) for p in files}


def load_experiment(check_raw=False):
    v1 = read_json(V1_REPORT)
    labels = read_json(LABELS / "summary.json")
    table, coverage, manifest = load_v1(Path("data/processed/dataset_v1"), Path("src/data/mpu_pipeline.py"))
    require(coverage == labels["cohort"] == v1["coverage"]
            and manifest == labels["dataset_manifest"] == v1["data_manifest"], "V1 sources differ")
    sources = {
        "producer_sha256": Path("src/models/category_targets.py"),
        "mapping_sha256": Path("reports") / PAPER / "app_categories_v2.csv",
        "targets_sha256": LABELS / "targets.csv.gz",
        "split_sha256": V1_LOCAL / "local_details.json",
        "final_report_sha256": V1_REPORT,
        "pinfo_sha256": Path("src/data/mobile_phone_use/pinfo.csv"),
    }
    fingerprints = {key: sha256_file(path) for key, path in sources.items()}
    require(all(labels[k] == digest for k, digest in fingerprints.items()), "Label provenance differs")
    validation = labels["validation"]
    require(FIRST_APP_S == labels["first_app_max_seconds"] == 10
            and labels["feature_values_and_keys_equal"] and labels["all_split_memberships_equal"]
            and validation["empty_dictionary_grid_rows"] == 429613
            and validation["empty_dictionary_model_rows"] == 362255
            and validation["original_pipeline_replay_users"] == 5
            and validation["original_pipeline_replay_grid_rows"] == 5394, "Previous target validation differs")

    alternate = pd.read_csv(sources["targets_sha256"])
    require(alternate.columns.tolist() == KEYS + ALT_COLUMNS and len(alternate) == len(table),
            "Target sidecar schema or length differs")
    merged = table.merge(alternate, on=KEYS, how="left", validate="one_to_one", sort=False)
    pd.testing.assert_frame_equal(merged[KEYS + FEATURES], table[KEYS + FEATURES])
    actual = merged[ALT_COLUMNS].to_numpy()
    original = table[BASE_COLUMNS].to_numpy()
    require(np.isin(actual, (0, 1)).all() and not (actual > original).any()
            and np.array_equal(actual[:, :3].any(axis=1), actual[:, 3]), "Invalid alternative targets")
    for index, name in enumerate(("long", "night", "rapid", "any")):
        require(transition(original[:, index], actual[:, index]) == labels["labels"][name],
                f"Serialized targets differ from the approved {name} summary")
    require((len(merged), merged.participant_id.nunique(), int(original[:, -1].sum()),
             int(actual[:, -1].sum()), int((actual[:, -1] < original[:, -1]).sum()))
            == (362255, 330, 41968, 29894, 12074), "Approved target counts differ")
    if check_raw:
        raw = hashlib.sha256()
        for uid in sorted(merged.participant_id.unique()):
            path = Path("src/data/mobile_phone_use/data") / f"{uid}.csv"
            raw.update(f"{path.name}\t{sha256_file(path)}\n".encode())
        require(raw.hexdigest() == labels["raw_cohort_sha256"], "Raw cohort digest differs")

    environment = {"python": platform.python_version(), **{
        name: importlib.metadata.version(name) for name in v1["environment"] if name != "python"
    }}
    require(environment == v1["environment"], "Training environment differs from the final V1 versions")
    protocol = v1["protocol"]
    require(v1["features"] == FEATURES and protocol["seed"] == 42
            and tuple(protocol["decision_grid"]) == DECISION_GRID
            and protocol["refit_after_selection"] is False and protocol["early_stopping"] is False,
            "Final V1 protocol differs")
    memberships = read_json(sources["split_sha256"])["splits"]
    splits = list(participant_splits(merged, seed=protocol["seed"]))
    require(len(memberships) == len(splits) == 3, "Expected three frozen folds")
    baseline = {r["fold"]: r for r in v1["fold_results"]
                if r["model"] == "XGBoost" and r["policy"] == "validation_selected"}
    baseline_means, = (r for r in v1["mean_metrics"] if r["model"] == "XGBoost"
                       and r["policy"] == "validation_selected" and r["split"] == "test")
    expected = {1: (5, 150), 2: (3, 300), 3: (5, 150)}
    settings = {}
    for (fold, fit, val, test), stored in zip(splits, memberships):
        require(stored["fold"] == fold, "Fold identifiers differ")
        for role, idx in (("training", fit), ("validation", val), ("test", test)):
            frame = merged.iloc[idx]
            require(sorted(frame.participant_id.unique()) == stored[role]
                    and sample_counts(frame, BASE_COLUMNS[-1]) == baseline[fold]["split_counts"][role],
                    f"V1 {role} membership or counts differ in fold {fold}")
        ref = baseline[fold]
        override = ref["parameters"]
        require((override["max_depth"], override["n_estimators"]) == expected[fold]
                and set(override) == {"max_depth", "n_estimators"}, "Unexpected selected V1 overrides")
        path = V1_MODELS / f"fold_{fold}" / "xgboost.joblib"
        meta = read_json(path.with_suffix(".json"))
        saved = joblib.load(path)  # Existing trusted local artifact, used for configuration checks.
        nominal = XGBoostModel(features=V1_FEATURES, **override)
        require(meta["overrides"] == override and meta["features"] == FEATURES
                and meta["target"] == BASE_COLUMNS[-1]
                and meta["decision_threshold"] == ref["decision_threshold"] == saved.decision_threshold
                and nominal.params == saved.params == {**v1["fixed_parameters"]["XGBoost"], **override}
                and nominal.features == saved.features, "Saved model differs from the V1 settings")
        imputer = saved.pipeline_.named_steps["imputer"]
        require(imputer.strategy == "median" and imputer.add_indicator and imputer.keep_empty_features
                and np.isnan(imputer.missing_values), "V1 preprocessing differs")
        settings[fold] = override

    fingerprints.update({"label_summary_sha256": sha256_file(LABELS / "summary.json"),
                         "raw_cohort_sha256": labels["raw_cohort_sha256"], "dataset_manifest": manifest,
                         "previous_validation": validation})
    return Experiment(merged, splits, memberships, baseline, baseline_means, settings, fingerprints,
                      {**environment, "platform": platform.platform()})


def sample_counts(frame, target):
    return {"users": int(frame.participant_id.nunique()), "rows": len(frame), "positives": int(frame[target].sum())}


def reported_metrics(y, prediction, scores, frame):
    result = v1_metrics(y, prediction, scores, frame)
    result["positive_rate"] = float(np.mean(y))
    return {key: result[key] for key in METRICS}


def train(exp, models, local):
    require(not models.exists() and not local.exists(), "Choose a new run name")
    original = v1_snapshot()
    models.mkdir(parents=True)
    local.mkdir(parents=True)
    write_json(local / "fold_memberships.json", exp.memberships)
    selections = []
    for fold, fit_idx, val_idx, _ in exp.splits:
        fitting, validation = (exp.table.iloc[i] for i in (fit_idx, val_idx))
        require(fitting[TARGET].nunique() == validation[TARGET].nunique() == 2,
                "Training and validation both require two target classes")
        model = XGBoostModel(features=V1_FEATURES, **exp.settings[fold])
        started = perf_counter()
        model.fit(fitting[FEATURES], fitting[TARGET].astype(int))
        elapsed = perf_counter() - started
        scores = model.predict_scores(validation[FEATURES])
        threshold, curve = select_decision_threshold(validation[TARGET], scores)
        model.decision_threshold = threshold
        path = models / f"fold_{fold}.joblib"
        joblib.dump(model, path)
        selections.append({
            "fold": fold, "hypers": model.params, "threshold": threshold, "fit_seconds": elapsed,
            "threshold_curve": curve, "model_sha256": sha256_file(path),
            "imputer": {"strategy": "median", "add_indicator": True, "keep_empty_features": True},
            "fitting": sample_counts(fitting, TARGET), "validation": sample_counts(validation, TARGET),
            "validation_metrics": reported_metrics(validation[TARGET], scores >= threshold, scores, validation),
        })
        print(f"Fold {fold} fit in {elapsed:.3f}s; validation selected {threshold:.2f}", flush=True)
    require(v1_snapshot() == original, "Original V1 files changed during fitting")
    write_json(models / "selection.json", {
        "selection_frozen_utc": datetime.now(timezone.utc).isoformat(),
        "producer_sha256": sha256_file(Path(__file__)),
        "sources": exp.sources, "environment": exp.environment, "v1_protected_sha256": original,
        "memberships_sha256": sha256_file(local / "fold_memberships.json"),
        "target": TARGET, "features": FEATURES, "source_proxy": "category_v2", "first_app_max_seconds": 10,
        "seed": 42, "fit_count": len(selections), "early_stopping": False, "refit": False,
        "threshold_grid": list(DECISION_GRID), "threshold_tie_break": "higher", "folds": selections,
    })


def read_frozen(exp, models, local):
    selection = read_json(models / "selection.json")
    membership_path = local / "fold_memberships.json"
    require(selection["sources"] == exp.sources and selection["environment"] == exp.environment
            and read_json(membership_path) == exp.memberships
            and sha256_file(membership_path) == selection["memberships_sha256"]
            and selection["v1_protected_sha256"] == v1_snapshot()
            and selection["fit_count"] == 3 and selection["features"] == FEATURES
            and selection["target"] == TARGET, "Run inputs differ from the frozen selection")
    require([r["fold"] for r in selection["folds"]] == [1, 2, 3], "Invalid frozen folds")
    return selection


def load_model(models, frozen):
    path = models / f"fold_{frozen['fold']}.joblib"
    require(sha256_file(path) == frozen["model_sha256"], "Model hash differs from the frozen selection")
    model = joblib.load(path)
    require(model.decision_threshold == frozen["threshold"] and model.params == frozen["hypers"],
            "Restored model settings differ from the frozen selection")
    return model


def evaluate(exp, models, local):
    selection = read_frozen(exp, models, local)
    path = local / "test_predictions.csv.gz"
    primary_path = local / "test_evaluation.json"
    require(not path.exists() and not primary_path.exists(), "Test outputs already exist for this run")
    metrics, parts = {}, []
    for (fold, _, _, idx), frozen in zip(exp.splits, selection["folds"]):
        test = exp.table.iloc[idx]
        model = load_model(models, frozen)
        scores = model.predict_scores(test[FEATURES])
        prediction = (scores >= frozen["threshold"]).astype(int)
        metrics[str(fold)] = reported_metrics(test[TARGET], prediction, scores, test)
        part = test[["participant_id", "w_start_s"]].copy()
        part["fold"], part["y"] = fold, test[TARGET].astype(int)
        part["score"], part["prediction"] = scores.astype(float), prediction
        parts.append(part)
    pd.concat(parts, ignore_index=True).to_csv(
        path, index=False, float_format="%.17g", compression={"method": "gzip", "mtime": 0},
    )
    write_json(primary_path, {"selection_sha256": sha256_file(models / "selection.json"),
                              "test_predictions_sha256": sha256_file(path), "metrics": metrics})


def independent_ap(y, scores):
    """Rank scores directly and accumulate the AP integral at distinct thresholds."""
    positives = int(y.sum())
    if not positives:
        return None
    order = np.argsort(-scores, kind="stable")
    ranked = scores[order]
    ends = np.r_[np.flatnonzero(ranked[1:] != ranked[:-1]), len(y) - 1]
    tp = np.cumsum(y[order])[ends]
    return float(np.sum(np.diff(np.r_[0, tp]) * tp / (ends + 1)) / positives)


def independent_metrics(frame):
    y, predicted = (frame[name].to_numpy(dtype=int) for name in ("y", "prediction"))
    tn, fp, fn, tp = map(int, np.bincount(2 * y + predicted, minlength=4))
    n = len(y)
    days = len({(uid, (stamp + 1800) // 86400) for uid, stamp in
                zip(frame.participant_id, frame.w_start_s)})
    return {"f1": 2 * tp / max(1, 2 * tp + fp + fn),
            "pr_auc_ap": independent_ap(y, frame.score.to_numpy()),
            FP_DAY: fp / days, "precision": tp / max(1, tp + fp),
            "recall": tp / max(1, tp + fn), "positive_rate": (tp + fn) / n,
            "confusion_matrix": [[tn, fp], [fn, tp]], "rows": n,
            "positive_rows": tp + fn, DAYS: days}


def participant_metrics(frame):
    rows = []
    for uid, part in frame.groupby("participant_id", sort=True):
        result = independent_metrics(part)
        (_, fp), (fn, tp) = result["confusion_matrix"]
        undefined = []
        if not tp + fn:
            undefined.extend(("recall", "pr_auc_ap"))
        if not tp + fp:
            undefined.append("precision")
        if not 2 * tp + fp + fn:
            undefined.append("f1")
        rows.append({"participant_id": uid, "fold": int(part.fold.iloc[0]), **result,
                     **dict.fromkeys(undefined), "undefined_metrics": ",".join(undefined)})
    return rows


def comparison_rows(exp, selection, primary):
    rows = []
    for fold, frozen in enumerate(selection["folds"], start=1):
        base = exp.baseline[fold]
        v1 = base["metrics"]["test"]
        v1 = {**v1, "positive_rate": v1["positive_rows"] / v1["rows"]}
        for name, metrics, threshold in (
            ("v1", v1, base["decision_threshold"]),
            ("category_v2", primary[str(fold)], frozen["threshold"]),
        ):
            rows.append({"scope": str(fold), "target": name, "threshold": threshold,
                         **{k: metrics[k] for k in METRICS}})
    for target in ("v1", "category_v2"):
        subset = [r for r in rows if r["target"] == target]
        mean = {k: float(np.mean([r[k] for r in subset])) for k in (*RATES, "threshold", "rows",
                                                                   "positive_rows", DAYS)}
        mean["confusion_matrix"] = np.mean([r["confusion_matrix"] for r in subset], axis=0).tolist()
        if target == "v1":
            for k in RATES[:-1]:
                np.testing.assert_allclose(mean[k], exp.baseline_means[k], atol=1e-14, rtol=0)
                mean[k] = exp.baseline_means[k]
        rows.append({"scope": "mean", "target": target, **mean})
    deltas = {}
    for old, new in zip(rows[::2], rows[1::2]):
        deltas[old["scope"]] = {
            k: {"absolute": new[k] - old[k], "relative": (new[k] / old[k] - 1) if old[k] else None}
            for k in (*RATES, "threshold")
        }
    return rows, deltas


def plot_comparison(rows, report):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    names = ("F1", "Average Precision", "Yanlış alarm / katılımcı-gün",
             "Precision", "Recall", "Pozitif sınıf oranı")
    colors = ("#436B95", "#B65D36")
    fig, axes = plt.subplots(2, 3, figsize=(14, 7), layout="constrained")
    x = np.arange(4)
    for ax, metric, title in zip(axes.flat, RATES, names):
        for index, (target, label, color) in enumerate(zip(("v1", "category_v2"), ("V1", "Kategori v2"), colors)):
            values = [r[metric] for r in rows if r["target"] == target]
            bars = ax.bar(x + (index - 0.5) * 0.34, values, width=0.31, color=color, label=label)
            ax.bar_label(bars, fmt="%.3f", padding=3, fontsize=8)
        ax.set(title=title, xticks=x, xticklabels=("Kat 1", "Kat 2", "Kat 3", "Ortalama"),
               ylim=(0, max(r[metric] for r in rows) * 1.18))
        ax.set_axisbelow(True)
        ax.grid(axis="y", color="#E4E7EB")
    axes[0, 0].legend(loc="upper center", ncols=2, frameon=False, fontsize=8)
    fig.suptitle("XGBoost dış test sonuçları")
    fig.savefig(report / "metrics.png", dpi=180)
    plt.close(fig)

    fig, axes = plt.subplots(2, 3, figsize=(10, 6.2), layout="constrained")
    for i, (target, label) in enumerate(zip(("v1", "category_v2"), ("V1", "Kategori v2"))):
        for j, row in enumerate(r for r in rows if r["target"] == target and r["scope"] != "mean"):
            ax = axes[i, j]
            counts = np.asarray(row["confusion_matrix"])
            rates = counts / counts.sum(axis=1, keepdims=True)
            ax.imshow(rates, vmin=0, vmax=1, cmap="Blues")
            for m in range(2):
                for n in range(2):
                    ax.text(n, m, f"{counts[m, n]:,}\n{rates[m, n]:.1%}", ha="center", va="center",
                            color="white" if rates[m, n] > 0.58 else "#17202A")
            ax.set(title=f"{label} · Kat {j + 1}", xticks=[0, 1], yticks=[0, 1],
                   xlabel="Tahmin", ylabel="Gerçek")
    fig.suptitle("Dış test karıştırma matrisleri · yüzdeler gerçek sınıf satırına göre")
    fig.savefig(report / "confusion_matrices.png", dpi=180)
    plt.close(fig)


def verify_and_report(exp, models, local, report):
    require(not report.exists() and not (local / "participant_metrics.csv").exists(), "Report already exists")
    selection = read_frozen(exp, models, local)
    primary = read_json(local / "test_evaluation.json")
    path = local / "test_predictions.csv.gz"
    require(primary["selection_sha256"] == sha256_file(models / "selection.json")
            and primary["test_predictions_sha256"] == sha256_file(path), "Saved test evidence differs")
    oof = pd.read_csv(path)
    expected = pd.concat([exp.table.iloc[idx][["participant_id", "w_start_s", TARGET]].assign(fold=fold)
                          for fold, _, _, idx in exp.splits], ignore_index=True).rename(columns={TARGET: "y"})
    pd.testing.assert_frame_equal(oof[PREDICTION_KEYS], expected[PREDICTION_KEYS])
    require(len(oof) == 362255 and oof.y.sum() == 29894 and oof.participant_id.nunique() == 330
            and oof.groupby("participant_id").fold.nunique().eq(1).all()
            and not oof.duplicated(["participant_id", "w_start_s"]).any()
            and np.isfinite(oof.score).all() and oof.score.between(0, 1).all()
            and oof.prediction.isin([0, 1]).all(), "Invalid predictions or test coverage")
    counts = {}
    for (fold, _, _, idx), frozen in zip(exp.splits, selection["folds"]):
        test = exp.table.iloc[idx]
        part = oof[oof.fold.eq(fold)]
        recovered = part.score.to_numpy(dtype=np.float32)
        np.testing.assert_array_equal(recovered.astype(float), part.score)
        np.testing.assert_array_equal(recovered >= frozen["threshold"], part.prediction)
        model = load_model(models, frozen)
        np.testing.assert_array_equal(model.predict_scores(test[FEATURES]), recovered)
        np.testing.assert_array_equal(model.predict(test[FEATURES]), part.prediction)
        computed = independent_metrics(part)
        claimed = primary["metrics"][str(fold)]
        for key in RATES:
            np.testing.assert_allclose(computed[key], claimed[key], atol=1e-14, rtol=0)
        for key in ("confusion_matrix", "rows", "positive_rows", DAYS):
            require(computed[key] == claimed[key], f"Independent {key} differs in fold {fold}")
        require(computed[DAYS] == exp.baseline[fold]["metrics"]["test"][DAYS], "V1 day denominator differs")
        counts[str(fold)] = {"v1": exp.baseline[fold]["split_counts"], "category_v2": {
            "training": frozen["fitting"], "validation": frozen["validation"], "test": sample_counts(test, TARGET),
        }}
    people = participant_metrics(oof)
    undefined = Counter(key for row in people for key in row["undefined_metrics"].split(",") if key)
    rows, deltas = comparison_rows(exp, selection, primary["metrics"])
    require(v1_snapshot() == selection["v1_protected_sha256"], "Original V1 artifacts changed")
    pd.DataFrame(people).to_csv(local / "participant_metrics.csv", index=False)
    report.mkdir(parents=True)
    plot_comparison(rows, report)
    pd.DataFrame(rows).to_csv(report / "comparison.csv", index=False)
    write_json(report / "results.json", {
        "scope": "Frozen V1 model settings and same validation rule; each target evaluated on its own labels",
        "source_target": BASE_COLUMNS[-1], "alternative_target": TARGET, "features": FEATURES,
        "sources": exp.sources, "environment": exp.environment,
        "definition": {"mean": "Unweighted arithmetic mean across outer folds",
                       "false_alerts": "FP divided by distinct participant and local prediction-date pairs",
                       "difference": "category_v2 minus V1; relative difference divided by V1"},
        "configuration": {key: selection[key] for key in (
            "fit_count", "seed", "refit", "early_stopping", "threshold_grid", "threshold_tie_break",
            "first_app_max_seconds", "selection_frozen_utc", "folds")},
        "comparison": rows, "differences": deltas, "split_counts": counts,
        "pooled_test_counts": {"rows": len(oof), "participants": len(people), "v1_positive": 41968,
                               "category_v2_positive": int(oof.y.sum())},
        "undefined_participant_metrics": dict(undefined),
        "participants_without_positive": sum(row["positive_rows"] == 0 for row in people),
        "participants_without_negative": sum(row["positive_rows"] == row["rows"] for row in people),
        "verification": {"validated_test_folds": 3, "full_saved_score_and_decision_replay": True,
                         "independent_fold_metrics_equal": True, "original_v1_files_equal": True,
                         "training_producer_sha256": selection["producer_sha256"],
                         "verification_producer_sha256": sha256_file(Path(__file__)),
                         "selection_sha256": primary["selection_sha256"],
                         "predictions_sha256": primary["test_predictions_sha256"]},
    })


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("preflight", "train", "evaluate", "verify"))
    parser.add_argument("--run-name", default="category_v2_xgboost")
    args = parser.parse_args()
    require(re.fullmatch(r"[a-z0-9][a-z0-9_-]*", args.run_name), "Invalid run name")
    models = Path("models") / PAPER / args.run_name
    local = Path("data/processed") / PAPER / args.run_name
    report = Path("reports") / PAPER / args.run_name
    exp = load_experiment(check_raw=args.stage in ("preflight", "train"))
    if args.stage == "preflight":
        print("Approved target, raw cohort, features, V1 settings, environment and all memberships verified")
    elif args.stage == "train":
        require(not report.exists(), "Choose a run name without an existing report")
        train(exp, models, local)
    elif args.stage == "evaluate":
        evaluate(exp, models, local)
    else:
        verify_and_report(exp, models, local, report)


if __name__ == "__main__":
    main()
