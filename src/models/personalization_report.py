"""Verify saved personalization outputs and publish aggregate research results."""

from collections import Counter, defaultdict
from dataclasses import asdict
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, confusion_matrix

from . import personalization_data as data
from . import personalization_experiment as runner
from . import personalization_metrics as evaluation
from .dataset_v1 import sha256_file
from .personalization_full import TRAIN_COLUMNS, check_history, frame_digest

LABELS = {"general": "General", "personal": "Personal-only", "weighted": "Weighted"}
COLORS = {"general": "#364867", "personal": "#BC6731", "weighted": "#11796E"}
CHARTS = {"f1": "F1", "ap": "Ortalama kesinlik (AP)",
          "false_alarms_per_day": "Yanlış alarm / katılımcı-gün"}


def read_scores(path):
    return pd.read_csv(path, converters={"score": float})


def independent_metrics(frame):
    """Use sklearn and a date-table denominator instead of the primary implementation."""
    actual, predicted = frame.y, frame.prediction
    tn, fp, fn, tp = map(int, confusion_matrix(actual, predicted, labels=[0, 1]).ravel())
    date = (frame.prediction_local_day if "prediction_local_day" in frame else
            pd.to_datetime(frame.w_start_s + data.WIN_S, unit="s").dt.normalize())
    days = frame.assign(date=date)[["uuid", "date"]].drop_duplicates().shape[0]
    ap = float(average_precision_score(actual, frame.score)) if actual.sum() else None
    return {"rows": len(frame), "participant_days": days, "positive_rows": tp + fn,
            "tn": tn, "fp": fp, "fn": fn, "tp": tp, "ap": ap,
            "f1": 2 * tp / (2 * tp + fp + fn) if tp + fp + fn else None,
            "precision": tp / (tp + fp) if tp + fp else None, "recall": tp / (tp + fn) if tp + fn else None,
            "false_alarms_per_day": fp / days if days else None}


def compare_numbers(found, expected):
    for key, value in found.items():
        actual = expected[key]
        if value is None or actual is None:
            data.require(value is actual, f"Metric undefined status differs for {key}")
        else:
            np.testing.assert_allclose(value, actual, rtol=0, atol=1e-12, err_msg=key)


def mean_over_days(values):
    return float(np.mean([np.mean(values[n]) for n in data.HISTORIES]))


def check_selection(work, policies, exp):
    verified = {}
    for fold, choice in policies.items():
        predictions = read_scores(work / "validation" / f"fold_{fold}_scores.csv.gz")
        expected = {(fold, uid): p.test for uid, p in exp.eligible(fold, "validation").items()}
        data.require(set(predictions.uuid) <= set(exp.memberships[fold]["validation"])
                     and not set(predictions.uuid) & set(exp.memberships[fold]["test"]), "Validation role crossed")
        weighted = predictions.loc[predictions.arm.eq("weighted")]
        keys_by_ratio, ap_by_ratio = {}, {}
        for ratio in evaluation.RATIOS:
            subset = weighted.loc[weighted.ratio.eq(ratio)].sort_values(evaluation.PREDICTION_KEYS)
            evaluation.validate_prediction_keys(subset, expected)
            keys_by_ratio[ratio] = subset[[*evaluation.PREDICTION_KEYS, "y"]].reset_index(drop=True)
            ap = subset.groupby(["days", "uuid"])[["y", "score"]].apply(
                lambda g: float(average_precision_score(g.y, g.score)) if g.y.any() else np.nan)
            by_n = ap.groupby(level="days")
            ap_by_ratio[ratio] = mean_over_days({n: values.dropna().to_numpy() for n, values in by_n})
            compare_numbers({"ap": ap_by_ratio[ratio]}, {"ap": choice["ratios"][str(ratio)]["macro_ap"]})
            data.require({str(n): int(v) for n, v in by_n.count().items()} ==
                         choice["ratios"][str(ratio)]["defined_by_days"], "AP coverage differs")
        for keys in keys_by_ratio.values():
            pd.testing.assert_frame_equal(keys, keys_by_ratio[evaluation.RATIOS[0]])
        data.require(max(ap_by_ratio, key=lambda r: (ap_by_ratio[r], -r)) == choice["ratio"],
                     "Independently verified ratio differs")
        for arm in evaluation.ARMS:
            subset = predictions.loc[predictions.arm.eq(arm)]
            if arm == "weighted":
                subset = subset.loc[subset.ratio.eq(choice["ratio"])]
            evaluation.validate_prediction_keys(subset, expected)
            groups = [(n, g.y.to_numpy(), g.score.to_numpy()) for (_, n), g in subset.groupby(["uuid", "days"])
                      if g.y.any()]
            grid = {}
            for threshold in evaluation.DECISION_GRID:
                values = {n: [] for n in data.HISTORIES}
                for n, y, scores in groups:
                    tn, fp, fn, tp = confusion_matrix(y, scores >= threshold, labels=[0, 1]).ravel()
                    values[n].append(2 * tp / (2 * tp + fp + fn))
                grid[float(threshold)] = mean_over_days(values)
            for point in choice["curves"][arm]["curve"]:
                compare_numbers({"f1": grid[point["threshold"]]}, {"f1": point["macro_f1"]})
            data.require(max(grid, key=lambda t: (grid[t], t)) == choice["thresholds"][arm],
                         "Independently verified decision threshold differs")
        verified[str(fold)] = {"candidate_rows": len(keys_by_ratio[evaluation.RATIOS[0]]),
                               "inner_users": int(predictions.uuid.nunique()),
                               "weighted_ap_undefined": {
                                   str(n): int(weighted.loc[weighted.ratio.eq(evaluation.RATIOS[0]) &
                                                           weighted.days.eq(n)].groupby("uuid").y.sum().eq(0).sum())
                                   for n in data.HISTORIES}}
    return verified


def check_fits(exp, work, models, freeze, selection_hash, preflight):
    """Check every saved model, original training slice and checkpoint score file."""
    manifest = data.read_json(work / "manifest.json")
    evidence = {}
    count = Counter()
    timing = defaultdict(lambda: {"fits": 0, "fit_seconds": 0.0})
    for stage, source, field, hash_value in (
        ("validation", manifest, "validation_jobs", sha256_file(work / "manifest.json")),
        ("outer", data.read_json(work / "outer/manifest.json"), "jobs", sha256_file(work / "outer/manifest.json")),
    ):
        role = "validation" if stage == "validation" else "test"
        expected = source[field]
        paths = list((work / stage / "records").glob("*/*.json"))
        data.require(len(paths) == len(expected), "Checkpoint record count differs")
        pools = {f: frame_digest(exp.general_pool(f), TRAIN_COLUMNS) for f in exp.memberships}
        pool_sizes = {int(f): v["general_rows"] for f, v in preflight["coverage"]["folds"].items()}
        for spec in expected:
            job = runner.Fit(**spec)
            record = data.read_json(work / stage / "records" / f"{job.key}.json")
            model_path = models / f"{job.key}.joblib"
            score_path = work / stage / "predictions" / f"{job.key}.csv.gz"
            data.require(record["fit"] == asdict(job) and record["manifest_sha256"] == hash_value
                         and record["model_sha256"] == sha256_file(model_path)
                         and record["scores_sha256"] == sha256_file(score_path), "Fit artifact hash differs")
            provenance = record["provenance"]
            general_hash = pools[job.fold] if job.arm != "personal" else None
            general_rows = pool_sizes[job.fold] if job.arm != "personal" else 0
            personal_rows = 0
            data.require(provenance["role"] == role and provenance["general_rows_sha256"] == general_hash
                         and freeze["general"][str(job.fold)]["pool_sha256"] == pools[job.fold],
                         "General and Weighted pool provenance differs")
            if job.uid is not None:
                membership = exp.memberships[job.fold]
                data.require(job.uid in membership[role] and job.uid not in membership["training"],
                             "Personal fit crossed role boundaries")
                participant = exp.participants[job.uid]
                rows = participant.history[job.days]
                personal_rows = len(rows)
                check_history(rows, participant.test.band_start_s.iloc[0], job.days)
                data.require(frame_digest(rows, TRAIN_COLUMNS) == provenance["personal_rows_sha256"],
                             "A personal fit did not use its frozen history")
            data.require(record["rows"] == general_rows + personal_rows
                         and record["general_rows"] == general_rows and record["personal_rows"] == personal_rows,
                         "Effective training size differs from the validated slices")
            count[f"{stage}_{job.arm}"] += 1
            cell = timing[(stage, job.fold, job.arm, job.days, job.ratio)]
            cell["fits"] += 1
            cell["fit_seconds"] += record["fit_seconds"]
        evidence[stage] = len(paths)
    data.require(sum(evidence.values()) == preflight["coverage"]["total_fits"]
                 and data.read_json(work / "outer/manifest.json")["selection_sha256"] == selection_hash,
                 "Outer checkpoint does not refer to the frozen selection")
    return {"fits_by_stage": evidence, "fits_by_arm_stage": dict(count), "fit_checkpoints_verified": sum(evidence.values()),
            "reload_score_parity_verified_before_checkpoint": sum(evidence.values()),
            "fit_times": [{"stage": s, "fold": f, "arm": a, "days": n, "ratio": r, **stats}
                          for (s, f, a, n, r), stats in timing.items()]}


def check_outer_predictions(exp, policies, work, models, predictions):
    data.require(predictions.score.between(0, 1).all() and np.isfinite(predictions.score).all(),
                 "Invalid outer probabilities")
    for (fold, arm), frame in predictions.groupby(["fold", "arm"]):
        policy = policies[fold]
        data.require(frame.threshold.eq(policy["thresholds"][arm]).all()
                     and frame.prediction.eq(frame.score.ge(frame.threshold)).all(), "Frozen decision differs")
        data.require((frame.ratio.eq(policy["ratio"]).all() if arm == "weighted" else frame.ratio.isna().all()),
                     "Frozen weight differs")
    general = predictions.loc[predictions.arm.eq("general")]
    first = general.loc[general.days.eq(1)].reset_index(drop=True)
    for n in data.HISTORIES:
        actual = general.loc[general.days.eq(n)].reset_index(drop=True)
        pd.testing.assert_frame_equal(first.drop(columns="days"), actual.drop(columns="days"))
    for fold, group in first.groupby("fold"):
        model = joblib.load(models / f"{runner.Fit(fold, 'general').key}.joblib")
        for uid, week in group.groupby("uuid"):
            source = exp.participants[uid].test
            np.testing.assert_array_equal(week.w_start_s, source.w_start_s)
            np.testing.assert_array_equal(week.score, model.predict_scores(source[data.FEATURES]))
    replayed = 0
    one_per_stratum = set()
    for (fold, uid, days, arm), group in predictions.loc[~predictions.arm.eq("general")].groupby(
            ["fold", "uuid", "days", "arm"]):
        ratio = policies[fold]["ratio"] if arm == "weighted" else None
        fit = runner.Fit(fold, arm, uid, days, ratio)
        record = read_scores(work / "outer/predictions" / f"{fit.key}.csv.gz")
        pd.testing.assert_frame_equal(group[record.columns].reset_index(drop=True), record, check_dtype=False)
        stratum = (fold, days, arm)
        if stratum not in one_per_stratum:
            model = joblib.load(models / f"{fit.key}.joblib")
            np.testing.assert_array_equal(group.score, model.predict_scores(exp.participants[uid].test[data.FEATURES]))
            one_per_stratum.add(stratum)
            replayed += 1
    return {"outer_prediction_rows": len(predictions), "common_general_days_equal": True,
            "frozen_outer_thresholds_and_weights_equal": True, "outer_personal_score_checkpoints_equal": True,
            "independently_reloaded_general": 3, "independently_reloaded_personalized_sample": replayed}


def aggregate_rows(scope, summaries, people):
    rows = []
    for summary in summaries:
        common = {"scope": scope, "days": summary["days"], "arm": summary["arm"]}
        rows.append({**common, "aggregation": "participant_macro", "fold": "all",
                     "participants": summary["participants"], **summary["participant_macro"],
                     **{f"defined_{k}": v for k, v in summary["defined"].items()}})
        rows.append({**common, "aggregation": "equal_fold_macro", "fold": "all",
                     "participants": summary["participants"], **summary["equal_fold_macro"]})
        rows.append({**common, "aggregation": "pooled_windows", "fold": "all", **summary["pooled"]})
        for fold, rates in summary["fold_participant_macro"].items():
            population = people.loc[people.fold.eq(fold) & people.days.eq(summary["days"])
                                    & people.arm.eq(summary["arm"])]
            counts = {f"defined_{k}": int(population[k].count()) for k in evaluation.METRICS}
            rows.append({**common, "aggregation": "participant_macro", "fold": fold,
                         "participants": len(population), **rates, **counts})
            rows.append({**common, "aggregation": "pooled_windows", "fold": fold,
                         "participants": len(population), **summary["pooled_by_fold"][fold]})
    return rows


def verify_scope(frame, summaries):
    for summary in summaries:
        current = frame.loc[frame.days.eq(summary["days"]) & frame.arm.eq(summary["arm"])]
        compare_numbers(independent_metrics(current), summary["pooled"])
        independent = pd.DataFrame([{"fold": f, **independent_metrics(group)}
                                    for (f, _), group in current.groupby(["fold", "uuid"])])
        compare_numbers(independent[list(evaluation.METRICS)].mean().astype(object).where(
            lambda x: x.notna(), None).to_dict(), summary["participant_macro"])
        data.require(independent[list(evaluation.METRICS)].count().to_dict() == summary["defined"],
                     "Defined participant metric denominators differ")
        macro_values = independent.groupby("fold")[list(evaluation.METRICS)].mean()
        compare_numbers(macro_values.mean().astype(object).where(lambda x: x.notna(), None).to_dict(),
                        summary["equal_fold_macro"])
        for fold, group in current.groupby("fold"):
            compare_numbers(independent_metrics(group), summary["pooled_by_fold"][fold])
            rates = macro_values.loc[fold].astype(object).where(lambda x: x.notna(), None)
            compare_numbers(rates.to_dict(), summary["fold_participant_macro"][fold])
    return len(summaries)


def check_primary(frame, expected, bootstrap):
    rows = frame.loc[frame.days.eq(14) & frame.arm.isin(("general", "weighted"))]
    aps = {(f, u, arm): (float(average_precision_score(group.y, group.score)) if group.y.any() else np.nan)
           for (f, u, arm), group in rows.groupby(["fold", "uuid", "arm"])}
    by_fold = {}
    for (f, u, arm), score in aps.items():
        if arm == "weighted":
            by_fold.setdefault(f, []).append(score - aps[(f, u, "general")])
    flat = np.concatenate(list(by_fold.values()))
    rng = np.random.default_rng(bootstrap["seed"])
    draws = []
    for _, values in sorted(by_fold.items()):
        array = np.asarray(values)
        draws.append(array[rng.integers(len(array), size=(bootstrap["repeats"], len(array)))])
    combined = np.concatenate(draws, axis=1)
    defined_draws = np.isfinite(combined).any(axis=1)
    band = np.nanmean(combined[defined_draws], axis=1)
    np.testing.assert_allclose(np.nanmean(flat), expected["difference"], atol=1e-12, rtol=0)
    np.testing.assert_allclose(np.percentile(band, [2.5, 97.5]), expected["ci95"], atol=1e-12, rtol=0)
    data.require(int(np.isfinite(flat).sum()) == expected["paired_participants"]
                 and int((~defined_draws).sum()) == expected["undefined_draws"], "Primary AP denominator differs")
    return {"eligible": len(flat), "defined": int(np.isfinite(flat).sum()), "undefined": int(np.isnan(flat).sum()),
            "primary_bootstrap_reproduced": True}


def differences(persons):
    summary = {}
    for (n, arm), group in persons.loc[~persons.arm.eq("general")].groupby(["days", "arm"]):
        base = persons.loc[persons.days.eq(n) & persons.arm.eq("general")].set_index(["fold", "uuid"])
        joined = group.set_index(["fold", "uuid"])[list(evaluation.METRICS)] - base[list(evaluation.METRICS)]
        distributions = {}
        for name in evaluation.METRICS:
            values = joined.loc[group.set_index(["fold", "uuid"]).index, name].dropna()
            eps = 1e-12
            distributions[name] = {"improved": int(((values < -eps) if name == "false_alarms_per_day"
                                                    else (values > eps)).sum()),
                                   "worse": int(((values > eps) if name == "false_alarms_per_day"
                                                 else (values < -eps)).sum()),
                                   "ties": int(values.abs().le(eps).sum()),
                                   "q10": float(values.quantile(.1)) if len(values) else None,
                                   "median": float(values.median()) if len(values) else None,
                                   "q90": float(values.quantile(.9)) if len(values) else None}
        summary[f"{n}:{arm}"] = distributions
    return summary


def charts(directory, people, lines, coverage):
    fig, axes = plt.subplots(1, 3, figsize=(13, 3.8), layout="constrained")
    for ax, (metric, title) in zip(axes, CHARTS.items()):
        for arm in evaluation.ARMS:
            points = [lines[f"{n}:{arm}:{metric}"] for n in data.HISTORIES]
            means = [v["difference"] for v in points]
            lo, hi = np.asarray([v["ci95"] for v in points]).T
            ax.plot(data.HISTORIES, means, marker={"general": "s", "personal": "o", "weighted": "D"}[arm],
                    linestyle="--" if arm == "general" else "-", label=LABELS[arm], color=COLORS[arm],
                    markerfacecolor="white" if arm == "general" else COLORS[arm],
                    zorder=4 if arm == "general" else 3)
            ax.fill_between(data.HISTORIES, lo, hi, color=COLORS[arm], alpha=.14)
        ax.set(title=title, xlabel="Kişisel geçmiş (gün)", xticks=data.HISTORIES)
        ax.grid(axis="y", alpha=.22)
    axes[-1].legend(frameon=False)
    fig.suptitle(f"Ortak kohort · {people.uuid.nunique()} katılımcı · katmanlı %95 güven aralığı")
    fig.savefig(directory / "performance.png", dpi=180)
    plt.close(fig)

    fig, axes = plt.subplots(2, 2, figsize=(10, 6.6), layout="constrained")
    for column, metric in enumerate(("ap", "false_alarms_per_day")):
        values = people.pivot(index=["fold", "uuid"], columns=["days", "arm"], values=metric)
        for row, arm in enumerate(("weighted", "personal")):
            ax = axes[row, column]
            diffs = [(values[(n, arm)] - values[(n, "general")]).dropna() for n in data.HISTORIES]
            ax.boxplot(diffs, tick_labels=[str(n) for n in data.HISTORIES], showfliers=True,
                       patch_artist=True, boxprops={"facecolor": COLORS[arm], "alpha": .55})
            ax.axhline(0, color="#77808E", linewidth=1, linestyle="--")
            ax.set(title=f"{LABELS[arm]} − General", ylabel=CHARTS[metric])
            if row == 1:
                ax.set_xlabel("Kişisel geçmiş (gün)")
    fig.suptitle("Ortak kohort · katılımcı farklarının dağılımı")
    fig.savefig(directory / "participant_differences.png", dpi=180)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6.8, 3.8), layout="constrained")
    x = np.arange(len(data.HISTORIES))
    for offset, arm in zip((-.24, 0, .24), evaluation.ARMS):
        counts = [coverage["eligibility"]["eligible"] if arm == "general"
                  else coverage["histories"][str(n)][arm].get("available", 0) for n in data.HISTORIES]
        bars = ax.bar(x + offset, counts, width=.23, color=COLORS[arm], label=LABELS[arm])
        ax.bar_label(bars, padding=2, fontsize=8)
    ax.set(xlabel="Kişisel geçmiş (gün)", ylabel="Değerlendirilebilir katılımcı",
           xticks=x, xticklabels=data.HISTORIES, ylim=(0, 185))
    ax.legend(frameon=False, loc="lower center", bbox_to_anchor=(.5, 1.01), ncol=3)
    fig.savefig(directory / "coverage.png", dpi=180)
    plt.close(fig)


def publish(exp, freeze, policies, selection_hash, work, models, directory, bootstrap):
    outer = data.read_json(work / "outer/complete.json")
    preflight = data.read_json(work / "preflight.json")
    data.require(outer["selection_sha256"] == selection_hash and outer["manifest_sha256"] ==
                 sha256_file(work / "outer/manifest.json"), "Outer completion fingerprint differs")
    files = {work / "outer" / k: h for k, h in outer["prediction_files"].items()}
    data.require(len(files) == 3 and all(sha256_file(path) == digest for path, digest in files.items()),
                 "Outer prediction file fingerprint differs")
    predictions = pd.concat([read_scores(path) for path in files], ignore_index=True)
    report = runner.comparison_reports(exp, predictions)
    validation_check = check_selection(work, policies, exp)
    fit_check = check_fits(exp, work, models, freeze, selection_hash, preflight)
    score_check = check_outer_predictions(exp, policies, work, models, predictions)

    people, all_summary = evaluation.summarize_predictions(predictions)
    index = pd.MultiIndex.from_frame(predictions[["fold", "uuid"]])
    common_ids = set(people.loc[people.arm.eq("personal")].groupby(["fold", "uuid"]).days.nunique()
                     .loc[lambda x: x.eq(len(data.HISTORIES))].index)
    common = predictions.loc[index.isin(common_ids)]
    common_people, common_summary = evaluation.summarize_predictions(common)
    verification = {"all_available": verify_scope(predictions, all_summary),
                    "A_common_three_arm": verify_scope(common, common_summary)}
    tables = (aggregate_rows("all_available", all_summary, people)
              + aggregate_rows("A_common_three_arm", common_summary, common_people))
    broad, additional = [], {}
    for n in data.HISTORIES:
        current = predictions.loc[predictions.days.eq(n)]
        tri_ids = current.loc[current.arm.eq("personal"), "uuid"].unique()
        tri = current.loc[current.uuid.isin(tri_ids)]
        b = report["three_arm_by_history"][str(n)]
        verification[f"B_{n}"] = verify_scope(tri, b)
        tri_people = people.loc[people.uuid.isin(tri_ids) & people.days.eq(n)]
        tables.extend(aggregate_rows("B_three_arm_per_history", b, tri_people))
        weighted_ids = current.loc[current.arm.eq("weighted"), "uuid"].unique()
        pair = current.loc[current.uuid.isin(weighted_ids) & current.arm.isin(("general", "weighted"))]
        pair_people, c = evaluation.summarize_predictions(pair)
        verification[f"C_{n}"] = verify_scope(pair, c)
        tables.extend(aggregate_rows("C_general_weighted_per_history", c, pair_people))
        broad.extend(c)
        for scope, users, arms in (
            ("B_three_arm_per_history", tri_people,
             (("weighted", "general"), ("personal", "general"), ("weighted", "personal"))),
            ("C_general_weighted_per_history", pair_people, (("weighted", "general"),)),
        ):
            contrasts = {f"{n}:{arm}-{base}:{metric}": (metric, [(n, arm, 1), (n, base, -1)])
                         for arm, base in arms for metric in evaluation.METRICS}
            additional.setdefault(scope, {}).update(evaluation.paired_intervals(users, contrasts))

    primary = report["three_arm_common_contrasts"][report["primary"]]
    primary_check = check_primary(common, primary, bootstrap)
    intervals = evaluation.paired_intervals(
        common_people, {f"{n}:{arm}:{metric}": (metric, [(n, arm, 1)])
                        for n in data.HISTORIES for arm in evaluation.ARMS for metric in CHARTS})
    history_effect = evaluation.paired_intervals(
        common_people, {f"{arm}:{metric}": (metric, [(14, arm, 1), (1, arm, -1)])
                        for arm in evaluation.ARMS for metric in evaluation.METRICS})
    local = work / "verification"
    runner.write_json(local / "checks.json", {"validation": validation_check, "fit": fit_check,
                                             "predictions": score_check, "independent_summary_cells": verification,
                                             "primary": primary_check, "bootstrap": bootstrap})
    runner.write_atomic(local / "participant_metrics.csv", lambda tmp: people.to_csv(tmp, index=False))
    runner.write_atomic(local / "common_participant_metrics.csv", lambda tmp: common_people.to_csv(tmp, index=False))
    directory.mkdir(parents=True, exist_ok=True)
    runner.write_atomic(directory / "metrics.csv", lambda tmp: pd.DataFrame(tables).to_csv(tmp, index=False))
    contrasts = [
        {"scope": scope, "contrast": key, **row}
        for scope, field in (("A_common_three_arm", "three_arm_common_contrasts"),
                             ("available_paired", "available_pair_contrasts"))
        for key, row in report[field].items()]
    contrasts.extend({"scope": scope, "contrast": key, **row}
                     for scope, lines in additional.items() for key, row in lines.items())
    contrasts.extend({"scope": "A_14_minus_1", "contrast": key, **row}
                     for key, row in history_effect.items())
    runner.write_atomic(directory / "comparisons.csv", lambda tmp: pd.DataFrame(contrasts).to_csv(tmp, index=False))
    charts(directory, common_people, intervals, preflight["coverage"])
    result = {
        **report, "general_weighted_same_roster": broad, "per_history_same_roster_contrasts": additional,
        "bootstrap": bootstrap, "primary_denominator": primary_check,
        "common_metric_intervals": intervals, "common_14_minus_1": history_effect,
        "common_participant_difference_distribution": differences(common_people),
        "validation_selection": freeze["policies"], "coverage_audit": preflight["coverage"],
        "runtime": {"source_audit_seconds": preflight["source_audit_seconds"], "workers": preflight["workers"],
                    "validation_seconds": freeze["wall_seconds"], "outer_seconds": outer["wall_seconds"],
                    "validation": freeze["inventory"], "outer": outer["inventory"],
                    "general_reused_for_outer": outer["general_reused_for_outer"], "smoke_models_reused": 0},
        "verification": {"validation": validation_check, "fit": fit_check, "predictions": score_check,
                         "independent_summary_cells": verification,
                         "protected_earlier_artifacts": len(data.read_json(work / "manifest.json")
                                                            ["preflight"]["protected_files"])},
        "fingerprints": {"manifest": freeze["manifest_sha256"], "selection": selection_hash,
                         "outer": outer["manifest_sha256"],
                         "report_producer": sha256_file(Path(__file__))},
    }
    runner.write_json(directory / "results.json", result)
    print(f"Paired primary AP delta {primary['difference']:.6f}, 95% CI {primary['ci95']}", flush=True)
