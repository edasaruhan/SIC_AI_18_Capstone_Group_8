"""Exact score-group AP with participant multiplicities and frozen fold aggregation."""
import ctypes
import subprocess
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from sklearn.metrics import average_precision_score

METRICS = ("f1", "ap", "fp_per_participant_day")


def ap_kernel(directory):
    """Compile the small AP loop locally. No model files are loaded."""
    from pathlib import Path

    binary = directory / "weighted_ap.so"
    subprocess.run(["c++", "-O3", "-std=c++17", "-shared", "-fPIC",
                    str(Path(__file__).with_name("participant_bootstrap_ap.cpp")),
                    "-o", str(binary)], check=True)
    function = ctypes.CDLL(str(binary)).weighted_average_precision
    array8 = np.ctypeslib.ndpointer(dtype=np.uint8, flags="C_CONTIGUOUS")
    array16 = np.ctypeslib.ndpointer(dtype=np.uint16, flags="C_CONTIGUOUS")
    float64 = np.ctypeslib.ndpointer(dtype=np.float64, flags="C_CONTIGUOUS")
    function.argtypes = [array8, array8, array8, ctypes.c_int, array16,
                         ctypes.c_int, ctypes.c_int, float64]
    function.restype = None
    return function


def repeat_counts(rosters, repeats=10_000, seed=42):
    rng = np.random.default_rng(seed)
    counts = {}
    for fold, roster in sorted(rosters.items()):
        size = len(roster)
        draws = rng.integers(size, size=(repeats, size))
        count = np.zeros((repeats + 1, size), dtype=np.uint16)
        count[0] = 1
        np.add.at(count[1:], (np.arange(repeats)[:, None], draws), 1)
        counts[fold] = count
    return counts


def fold_draws(frame, roster, weights, ap):
    mapping = {person: index for index, person in enumerate(roster)}
    people = frame.participant_id.map(mapping)
    if len(roster) > 256 or people.isna().any() or people.nunique() != len(roster):
        raise ValueError("The bootstrap fold roster differs from the evaluated population")
    people = people.to_numpy(dtype=np.uint8)
    scores = frame.score.to_numpy()
    y = frame.y.to_numpy(dtype=np.uint8)
    prediction = frame.prediction.to_numpy(dtype=np.uint8)
    grouped = np.bincount(people.astype(int) * 4 + 2 * y + prediction,
                          minlength=4 * len(roster)).reshape(-1, 4)
    days = (frame[["participant_id", "prediction_local_day"]].drop_duplicates()
            .groupby("participant_id").size().reindex(roster).to_numpy(dtype=int))
    _, fp, fn, tp = (weights @ grouped).T
    exposure = weights @ days
    f1 = 2 * tp / np.maximum(1, 2 * tp + fp + fn)
    fp_day = np.divide(fp, exposure, out=np.full(len(weights), np.nan), where=exposure != 0)
    descending = np.argsort(-scores, kind="stable")
    ranked = scores[descending]
    ends = np.r_[ranked[1:] != ranked[:-1], True].astype(np.uint8)
    values = np.empty(len(weights), dtype=np.float64)
    ap(people[descending], y[descending], ends, len(y), weights, len(roster), len(weights), values)
    # Independent weighted threshold calculation, including the unresampled point.
    for draw in (0, 1, len(weights) // 2, len(weights) - 1):
        sample_weight = weights[draw, people]
        expected = (average_precision_score(y, scores, sample_weight=sample_weight)
                    if np.dot(y.astype(int), sample_weight) else np.nan)
        np.testing.assert_allclose(values[draw], expected, atol=1e-12, rtol=0)
    return np.column_stack([f1, values, fp_day])


def condition_draws(conditions, rosters, ap, workers=6):
    weights = repeat_counts(rosters)
    jobs = [(name, fold, part) for name, frame in conditions.items()
            for fold, part in frame.groupby("fold", sort=True)]

    def run(job):
        name, fold, part = job
        return name, fold, fold_draws(part, rosters[fold], weights[fold], ap)

    by_condition = {name: {} for name in conditions}
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for name, fold, values in pool.map(run, jobs):
            by_condition[name][fold] = values
    return {name: np.mean([splits[fold] for fold in sorted(rosters)], axis=0)
            for name, splits in by_condition.items()}
