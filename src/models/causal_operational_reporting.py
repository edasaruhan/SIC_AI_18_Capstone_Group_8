"""Validate and report the three operational sensitivity comparisons."""

from pathlib import Path
from tempfile import TemporaryDirectory

import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, average_precision_score, confusion_matrix, f1_score

from . import causal_main_experiment as main
from . import causal_operational_experiment as experiment
from .causal_main_reporting import HEADLINES, fold_metrics, means, metrics, transitions
from .dataset_v1 import sha256_file

KEY = main.KEY
LOCAL, MODELS, REPORT = experiment.LOCAL, experiment.MODELS, experiment.REPORT


def checked_file(path, forecasts, op, folds, selection, *, fixed_main):
    forecasts.to_csv(path, index=False)
    rows = pd.read_csv(path, float_precision="round_trip")
    pd.testing.assert_frame_equal(rows, forecasts.reset_index(drop=True), check_dtype=False)
    experiment.require(not rows.duplicated(KEY + ["target", "model"]).any(), "duplicate outside test prediction")
    for (number, target, model), group in rows.groupby(["fold", "target", "model"]):
        fold, record = folds[number - 1], selection["folds"][number - 1]
        test = op.loc[op.uuid.isin(fold["test"])]
        pd.testing.assert_frame_equal(group[KEY].reset_index(drop=True), test[KEY].reset_index(drop=True))
        np.testing.assert_array_equal(group.y, test[experiment.LABELS[target]])
        np.testing.assert_array_equal(group.primary, test.primary)
        np.testing.assert_array_equal(group.prediction_local_day, test.prediction_local_day)
        y, pred, score = group.y, group.prediction, group.score
        stored = metrics(group)
        tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
        np.testing.assert_allclose(
            [stored[k] for k in ("f1", "ap", "accuracy", "fp_per_participant_day", "tn", "fp", "fn", "tp")],
            [f1_score(y, pred), average_precision_score(y, score), accuracy_score(y, pred),
             fp / len(set(zip(group.uuid, group.prediction_local_day))), tn, fp, fn, tp],
            atol=1e-12, rtol=0)
        if model == "XGBoost":
            entry = record["base_candidates"][record["base_winner"]] if fixed_main and target == "base" else record[target]
            restored = experiment.restore(main.MODELS if fixed_main else MODELS, entry)
            np.testing.assert_array_equal(restored.predict_scores(test[main.FEATURES]), score)
            np.testing.assert_array_equal(restored.predict(test[main.FEATURES]), pred)
            experiment.require(group.threshold.eq(entry["threshold"]).all(), "saved cutoff differs")
    return rows


def original_forecasts(fixed):
    original = pd.read_csv(main.LOCAL / "test_predictions.csv.gz", float_precision="round_trip")
    common = fixed.loc[fixed.primary].drop(columns="primary").reset_index(drop=True)
    pd.testing.assert_frame_equal(original, common, check_dtype=False, check_exact=True)
    baseline = means(fold_metrics(original, "main_natural", "main"))
    stored = pd.read_csv(main.REPORT / "mean_metrics.csv", float_precision="round_trip")
    stored = stored.loc[stored.scope.eq("natural") & stored.version.eq("final")].set_index(["target", "model"])
    observed = baseline.set_index(["target", "model"])
    keys = stored.columns.drop(["scope", "version"])
    np.testing.assert_allclose(observed.loc[stored.index, keys], stored[keys], atol=1e-12, rtol=0)
    return original


def added_summary(new, fixed):
    result = []
    for version, frame in (("main_fixed", fixed), ("sensitivity", new)):
        for (target, model), subset in frame.loc[~frame.primary].groupby(["target", "model"]):
            result.append(dict(version=version, target=target, model=model,
                               **metrics(subset), positive_labels=int(subset.y.sum()),
                               negative_labels=int(subset.y.eq(0).sum()),
                               score_mean=float(subset.score.mean()), score_p10=float(subset.score.quantile(.1)),
                               score_median=float(subset.score.median()), score_p90=float(subset.score.quantile(.9))))
    return pd.DataFrame(result)


def contrasts(average):
    output = []
    definitions = [
        ("A_natural_scope", "main_natural", "main", "operational_natural", "sensitivity"),
        ("B_common_physical", "primary_common", "main", "primary_common", "sensitivity"),
        ("C_fixed_main_extended", "main_natural", "main", "operational_extended", "main_fixed"),
    ]
    index = average.set_index(["scope", "version", "target", "model"])
    for scope, left, lv, right, rv in definitions:
        for target in experiment.LABELS:
            for model in ("Rule", "XGBoost"):
                a, b = (index.loc[(s, v, target, model), HEADLINES].astype(float)
                        for s, v in ((left, lv), (right, rv)))
                output.append(dict(comparison=scope, target=target, model=model,
                                   **{f"delta_{k}": float(b[k] - a[k]) for k in HEADLINES}))
    for scope, version in (("main_natural", "main"), ("operational_natural", "sensitivity")):
        for model in ("Rule", "XGBoost"):
            a, b = (index.loc[(scope, version, t, model), HEADLINES].astype(float)
                    for t in ("base", "category_v2"))
            output.append(dict(comparison=f"category_v2_minus_base_{scope}", target="category_v2", model=model,
                               **{f"delta_{k}": float(b[k] - a[k]) for k in HEADLINES}))
    return pd.DataFrame(output)


def figures(output, differences, table):
    comparison_titles = {
        "A_natural_scope": "A · Doğal kapsamlar (356.918 → 361.950 çift)",
        "B_common_physical": "B · Ortak fiziksel kapsam (356.918 çift)",
        "C_fixed_main_extended": "C · Sabit ana modeller (356.918 → 361.950 çift)",
    }
    labels = {"base": "Temel", "category_v2": "Category_v2", "Rule": "Sabit kural", "XGBoost": "XGBoost"}
    fig, axes = plt.subplots(3, 3, figsize=(13, 9), layout="constrained")
    for i, (code, title) in enumerate(comparison_titles.items()):
        rows = differences.loc[differences.comparison.eq(code)]
        names = [f"{labels[r.target]} · {labels[r.model]}" for r in rows.itertuples()]
        for j, (metric, short) in enumerate(zip(HEADLINES, ("F1", "AP", "FP / kişi-gün"))):
            ax = axes[i, j]
            values = rows[f"delta_{metric}"].to_numpy()
            bars = ax.barh(range(len(rows)), values, color=np.where(values >= 0, "#106985", "#a65334"))
            ax.axvline(0, color="#293945", lw=.8)
            ax.set_yticks(range(len(rows)), names if j == 0 else [])
            ax.invert_yaxis()
            ax.set_title(f"{title}\nΔ {short}" if j == 0 else f"Δ {short}", fontsize=10)
            extent = max(abs(values).max(), .000001)
            ax.set_xlim(min(0, min(values)) - extent * .35, max(0, max(values)) + extent * .35)
            ax.xaxis.set_major_locator(MaxNLocator(nbins=4))
            ax.tick_params(axis="x", labelsize=8)
            ax.bar_label(bars, labels=[f"{v:+.4f}" for v in values], padding=3, fontsize=8)
            ax.spines[["top", "right", "left"]].set_visible(False)
            ax.tick_params(axis="y", length=0, labelsize=8)
    fig.suptitle("Operasyonel hedef duyarlılığı · üç kat ortalaması farkları", fontsize=15, fontweight="bold")
    fig.savefig(output / "scope_comparisons.png", dpi=200)
    plt.close(fig)
    now = table.query("scope == 'operational_natural' and version == 'sensitivity'")
    fig, axes = plt.subplots(2, 2, figsize=(8, 7), layout="constrained")
    for ax, ((target, model), group) in zip(axes.flat, now.groupby(["target", "model"]), strict=True):
        m = np.array([[group.tn.sum(), group.fp.sum()], [group.fn.sum(), group.tp.sum()]])
        ax.imshow(m, cmap="Blues", vmin=0, vmax=m.max())
        for i, j in np.ndindex(2, 2):
            ax.text(j, i, f"{m[i,j]:,}".replace(",", "."), ha="center", va="center",
                    color="white" if m[i,j] > .55 * m.max() else "#182b38")
        ax.set(xticks=[0, 1], yticks=[0, 1], xticklabels=["Negatif", "Pozitif"],
               yticklabels=["Negatif", "Pozitif"], xlabel="Karar", ylabel="Operasyonel hedef",
               title=f"{labels[target]} · {labels[model]}")
    fig.suptitle("Operasyonel kapsam · üç dış katın toplamı", fontsize=14, fontweight="bold")
    fig.savefig(output / "confusion_matrices.png", dpi=200)
    plt.close(fig)


def evaluate(op, folds, excluded, source, protected):
    experiment.require(not REPORT.exists() and not (LOCAL / "test_predictions.csv.gz").exists()
                       and not (LOCAL / "fixed_main_predictions.csv.gz").exists(), "evaluation outputs exist")
    initial = main.read(protected)
    experiment.require(all(str(p) in initial and sha256_file(p) == initial[str(p)]
                           for p in (main.REPORT / "manifest.json", main.DATA / "manifest.json",
                                     main.LOCAL / "selection.json")), "protected snapshot differs")
    selection = experiment.verify_selection(op, folds, source)
    with TemporaryDirectory(prefix=f".{experiment.RUN}-", dir=REPORT.parent) as tmp:
        stage = Path(tmp)
        report = stage / "report"
        report.mkdir()
        file = stage / "test_predictions.csv.gz"
        backup = stage / "fixed_main_predictions.csv.gz"
        new = checked_file(file, experiment.forecasts(op, folds, selection, fixed_main=False),
                           op, folds, selection, fixed_main=False)
        fixed = checked_file(backup, experiment.forecasts(op, folds, source, fixed_main=True),
                             op, folds, source, fixed_main=True)
        original = original_forecasts(fixed)
        x, y = (f.loc[f.model.eq("Rule")].reset_index(drop=True) for f in (new, fixed))
        pd.testing.assert_frame_equal(x, y, check_exact=True)
        groups = [fold_metrics(original, "main_natural", "main"),
                  fold_metrics(new, "operational_natural", "sensitivity"),
                  fold_metrics(original, "primary_common", "main"),
                  fold_metrics(new.loc[new.primary], "primary_common", "sensitivity"),
                  fold_metrics(fixed, "operational_extended", "main_fixed"),
                  fold_metrics(fixed.loc[~fixed.primary], "added_only", "main_fixed"),
                  fold_metrics(new.loc[~new.primary], "added_only", "sensitivity")]
        table = pd.concat(groups, ignore_index=True)
        average = means(table)
        added = added_summary(new, fixed)
        difference = contrasts(average)
        labels = pd.DataFrame([dict(component=k, **transitions(op[f"y_next_{k}"], op[f"category_{k}"]))
                               for k in main.KINDS])
        scope_reasons = pd.DataFrame(excluded)
        selections = pd.DataFrame([dict(fold=r["fold"], target=target, **r[target]["overrides"],
                                       threshold=r[target]["threshold"], validation_f1=r[target]["validation_f1"])
                                   for r in selection["folds"] for target in experiment.LABELS])
        for name, frame in (("fold_metrics", table), ("mean_metrics", average), ("added_windows", added),
                            ("scope_differences", difference), ("category_transitions", labels),
                            ("exclusion_reasons", scope_reasons), ("selection", selections)):
            frame.to_csv(report / f"{name}.csv", index=False)
        figures(report, difference, table)
        changed = [p for p, digest in initial.items() if sha256_file(p) != digest]
        experiment.require(not changed, f"protected artefacts changed: {changed[:5]}")
        main.save(report / "results.json", dict(run=experiment.RUN, fits=6,
                  selection_frozen_utc=selection["frozen_utc"], evaluated_utc=main.now(),
                  operational_pairs=len(op), main_subset=int(op.primary.sum()), additional_pairs=int((~op.primary).sum()),
                  exclusion_reasons=excluded, added_windows=added.to_dict("records"),
                  means=average.to_dict("records"), folds=table.to_dict("records"),
                  scope_differences=difference.to_dict("records"), category_transitions=labels.to_dict("records"),
                  selection=selections.to_dict("records"), protected_files=len(initial), changed_protected_files=0,
                  checks={"sensitivity_predictions": len(new), "fixed_main_predictions": len(fixed),
                          "original_main_predictions_reproduced": len(original),
                          "validation_models_replayed": 6, "test_models_replayed": 12},
                  selection_sha256=sha256_file(LOCAL / "selection.json")))
        local = {p.name: sha256_file(p) for p in LOCAL.iterdir() if p.is_file()}
        local.update({p.name: sha256_file(p) for p in (file, backup)})
        main.save(report / "manifest.json", dict(run=experiment.RUN, local=local,
                  models={p.name: sha256_file(p) for p in MODELS.iterdir()},
                  report={p.name: sha256_file(p) for p in report.iterdir()},
                  provenance={str(p): sha256_file(p) for p in (Path(__file__), Path(experiment.__file__),
                              main.DATA / "manifest.json", main.REPORT / "manifest.json", experiment.PROTOCOL)},
                  protected_snapshot_sha256=sha256_file(protected)))
        file.rename(LOCAL / file.name)
        backup.rename(LOCAL / backup.name)
        report.rename(REPORT)
    print(f"Verified {len(new)} sensitivity predictions and {len(fixed)} frozen-main predictions", flush=True)
