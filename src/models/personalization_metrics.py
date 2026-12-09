"""Participant-paired selection and evaluation for V1 personalization."""

import numpy as np
import pandas as pd

from .category_target_experiment import independent_ap
from .personalization_data import DAY, HISTORIES, WIN_S, require
from .threshold_exploration import DECISION_GRID

RATIOS = (0.01, 0.05, 0.20)
ARMS = ("general", "personal", "weighted")
PREDICTION_KEYS = ["fold", "uuid", "days", "w_start_s"]
METRICS = ("ap", "f1", "precision", "recall", "false_alarms_per_day")


def metrics(frame):
    y, decisions = frame.y.to_numpy(dtype=int), frame.prediction.to_numpy(dtype=int)
    scores = frame.score.to_numpy(dtype=float)
    require(np.isin(y, (0, 1)).all() and np.isin(decisions, (0, 1)).all()
            and np.isfinite(scores).all(), "Invalid score or binary outcome")
    tn, fp, fn, tp = map(int, np.bincount(2 * y + decisions, minlength=4))
    dates = frame.prediction_local_day if "prediction_local_day" in frame else (frame.w_start_s + WIN_S) // DAY
    days = len(set(zip(frame.uuid, dates)))
    return {
        "rows": len(frame), "participant_days": days, "positive_rows": tp + fn,
        "tn": tn, "fp": fp, "fn": fn, "tp": tp, "ap": independent_ap(y, scores),
        "f1": 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else None,
        "precision": tp / (tp + fp) if tp + fp else None,
        "recall": tp / (tp + fn) if tp + fn else None,
        "false_alarms_per_day": fp / days if days else None,
        "single_class_test": bool(len(y) and (y.min() == y.max())),
    }


def mean_over_histories(rows):
    """Require a defined mean at each N. Average participants before histories."""
    if any(not rows.get(days) for days in HISTORIES):
        return None
    return float(np.mean([np.mean(rows[days]) for days in HISTORIES]))


def select_policy(predictions, validation_ids, fold):
    required = set(PREDICTION_KEYS + ["arm", "ratio", "score", "y"])
    require(required <= set(predictions), "Validation scores are missing columns")
    require(not predictions.empty and set(predictions.uuid) <= set(validation_ids)
            and set(predictions.fold) == {fold}, "Selection only accepts this fold's inner validation users")
    require(np.isfinite(predictions.score).all() and predictions.score.between(0, 1).all()
            and predictions.y.isin((0, 1)).all(), "Invalid validation scores or labels")
    ratios = {}
    weighted = predictions.loc[predictions.arm.eq("weighted")]
    reference = None
    for ratio in RATIOS:
        candidate = weighted.loc[weighted.ratio.eq(ratio)].set_index(PREDICTION_KEYS).sort_index()
        require(candidate.index.is_unique, "Duplicate candidate prediction keys")
        if reference is None:
            reference = candidate.y
        else:
            require(candidate.y.equals(reference), "Weight candidates have unequal validation rows or labels")
        by_days = {n: [] for n in HISTORIES}
        for (_, _, days), group in candidate.groupby(level=["fold", "uuid", "days"]):
            ap = independent_ap(group.y.to_numpy(), group.score.to_numpy())
            if ap is not None:
                by_days[days].append(ap)
        ratios[ratio] = {"macro_ap": mean_over_histories(by_days),
                         "defined_by_days": {str(n): len(v) for n, v in by_days.items()}}
    defined = [r for r in RATIOS if ratios[r]["macro_ap"] is not None]
    chosen = max(defined, key=lambda r: (ratios[r]["macro_ap"], -r)) if defined else None
    thresholds, curves = {}, {}
    for arm in ARMS:
        rows = predictions.loc[predictions.arm.eq(arm)]
        if arm == "weighted":
            rows = rows.loc[rows.ratio.eq(chosen)] if chosen is not None else rows.iloc[:0]
        groups = [(days, g.y.to_numpy(dtype=bool), g.score.to_numpy())
                  for (_, days), g in rows.groupby(["uuid", "days"]) if g.y.any()]
        curve = []
        for threshold in DECISION_GRID:
            by_days = {n: [] for n in HISTORIES}
            for days, y, scores in groups:
                predicted = scores >= threshold
                by_days[days].append(2 * int((predicted & y).sum()) / (int(predicted.sum()) + int(y.sum())))
            curve.append({"threshold": float(threshold), "macro_f1": mean_over_histories(by_days)})
        defined_curve = [row for row in curve if row["macro_f1"] is not None]
        thresholds[arm] = max(defined_curve, key=lambda r: (r["macro_f1"], r["threshold"]))["threshold"] if defined_curve else None
        curves[arm] = {"curve": curve, "defined_by_days": {
            str(n): sum(days == n for days, _, _ in groups) for n in HISTORIES}}
    return {"fold": fold, "ratio": chosen, "thresholds": thresholds, "ratios": ratios, "curves": curves}


def validate_prediction_keys(predictions, expected):
    """Reject partial weeks, cross-arm drift and duplicate prediction rows."""
    require(not predictions.duplicated([*PREDICTION_KEYS, "arm"]).any(), "Duplicate scored rows")
    for (fold, uid, _, _), group in predictions.groupby(["fold", "uuid", "days", "arm"]):
        target = expected[(fold, uid)]
        require(np.array_equal(group.w_start_s.to_numpy(), target.w_start_s.to_numpy())
                and np.array_equal(group.y.to_numpy(), target.y_next_any.to_numpy()),
                "A model does not cover the immutable participant test week")
        if "w_start_ms" in target:
            for key in ("w_start_ms", "target_start_ms", "target_end_ms", "prediction_local_day"):
                require(np.array_equal(group[key].to_numpy(), target[key].to_numpy()), "Physical test week differs")


def summarize_predictions(predictions):
    """Report participant macro, equal-fold macro, and pooled window metrics."""
    rows = []
    for (fold, uid, days, arm), group in predictions.groupby(["fold", "uuid", "days", "arm"]):
        rows.append({"fold": int(fold), "uuid": uid, "days": int(days), "arm": arm, **metrics(group)})
    participants = pd.DataFrame(rows, columns=["fold", "uuid", "days", "arm", *metrics(predictions.iloc[:0])])
    summaries = []
    for (days, arm), group in participants.groupby(["days", "arm"]):
        values = group[list(METRICS)].apply(pd.to_numeric)
        folds = values.groupby(group.fold).mean()
        nullable = lambda x: x.astype(object).where(x.notna(), None)
        source = predictions.loc[predictions.days.eq(days) & predictions.arm.eq(arm)]
        summaries.append({
            "days": int(days), "arm": arm, "participants": len(group),
            "defined": values.count().to_dict(),
            "participant_macro": nullable(values.mean()).to_dict(),
            "fold_participant_macro": {int(k): v for k, v in nullable(folds).to_dict(orient="index").items()},
            "equal_fold_macro": nullable(folds.mean()).to_dict(),
            "pooled": metrics(source),
            "pooled_by_fold": {int(f): metrics(p) for f, p in source.groupby("fold")},
        })
    return participants, summaries


def paired_intervals(participants, contrasts, *, repeats=10_000, seed=42):
    """Use the same stratified participant draw for every supplied contrast.

    contrasts maps names to (metric, [(days, arm, coefficient), ...]).
    An undefined cell invalidates that participant's contrast, not their coverage.
    """
    require(repeats > 0, "Bootstrap needs at least one draw")
    require(not participants.duplicated(["fold", "uuid", "days", "arm"]).any(), "Duplicate metrics")
    require(participants.groupby("uuid").fold.nunique().le(1).all(), "Participant repeated across folds")
    estimates = {}
    for name, (metric, terms) in contrasts.items():
        pivot = participants.pivot(index=["fold", "uuid"], columns=["days", "arm"], values=metric)
        cells = pivot.reindex(columns=[(days, arm) for days, arm, _ in terms]).astype(float)
        estimates[name] = cells.to_numpy() @ np.asarray([weight for _, _, weight in terms])
    values = pd.DataFrame(estimates, index=pivot.index)
    rng = np.random.default_rng(seed)
    totals = np.zeros((repeats, len(contrasts)))
    counts = np.zeros_like(totals)
    for _, fold in values.groupby(level="fold", sort=True):
        data = fold.to_numpy()
        for start in range(0, repeats, 256):
            stop = min(start + 256, repeats)
            samples = data[rng.integers(len(data), size=(stop - start, len(data)))]
            totals[start:stop] += np.nansum(samples, axis=1)
            counts[start:stop] += np.isfinite(samples).sum(axis=1)
    draws = np.divide(totals, counts, out=np.full_like(totals, np.nan), where=counts > 0)
    result = {}
    for index, name in enumerate(values):
        samples = draws[:, index]
        defined = samples[np.isfinite(samples)]
        result[name] = {
            "difference": float(values[name].mean()) if values[name].notna().any() else None,
            "paired_participants": int(values[name].count()),
            "paired_by_fold": {int(f): int(n) for f, n in values[name].groupby(level="fold").count().items()},
            "ci95": np.percentile(defined, [2.5, 97.5]).tolist() if len(defined) else None,
            "undefined_draws": int(repeats - len(defined)),
        }
    return result
