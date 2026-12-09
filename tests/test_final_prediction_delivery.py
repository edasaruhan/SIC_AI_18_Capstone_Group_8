import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, f1_score

from src.models.participant_bootstrap import ap_kernel, fold_draws, repeat_counts


def test_weighted_draws_match_expanded_participant_clusters(tmp_path):
    rows = pd.DataFrame({
        "participant_id": ["a", "a", "b", "c", "c", "c"],
        "prediction_local_day": [1, 1, 1, 1, 2, 2],
        "score": [.9, .4, .9, .0, .4, .1],
        "prediction": [1, 1, 1, 0, 1, 0],
        "y": [1, 0, 0, 1, 0, 0],
    })
    roster = ["a", "b", "c"]
    weights = np.array([[1, 1, 1], [2, 0, 1], [0, 3, 0], [0, 0, 3]], dtype=np.uint16)
    found = fold_draws(rows, roster, weights, ap_kernel(tmp_path))
    expected = []
    for draw in weights:
        ids = np.repeat(roster, draw)
        expanded = pd.concat([rows.loc[rows.participant_id.eq(uid)] for uid in ids])
        y = expanded.y
        fp = (expanded.prediction.eq(1) & y.eq(0)).sum()
        days = sum(rows.loc[rows.participant_id.eq(uid), "prediction_local_day"].nunique() for uid in ids)
        expected.append([f1_score(y, expanded.prediction, zero_division=0),
                         average_precision_score(y, expanded.score) if y.any() else np.nan,
                         fp / days])
    np.testing.assert_allclose(found, expected, rtol=0, atol=1e-12)


def test_sampling_is_reproducible_and_preserves_each_fold_size():
    rosters = {2: ["a", "b", "c"], 1: ["d", "e"]}
    weights = repeat_counts(rosters, repeats=20)
    reverse = repeat_counts(dict(reversed(tuple(rosters.items()))), repeats=20)
    assert list(weights) == [1, 2]
    for fold, sample in weights.items():
        np.testing.assert_array_equal(sample, reverse[fold])
        np.testing.assert_array_equal(sample[0], np.ones(len(rosters[fold])))
        assert (sample.sum(axis=1) == len(rosters[fold])).all()
