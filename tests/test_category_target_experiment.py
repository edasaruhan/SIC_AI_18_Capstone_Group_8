import numpy as np
import pandas as pd
import pytest

from src.models.category_target_experiment import (
    DAYS, FP_DAY, independent_ap, independent_metrics, participant_metrics,
)


def test_independent_ap_counts_equal_scores_at_one_threshold():
    scores = np.array([0.8, 0.8, 0.7, 0.1])
    assert independent_ap(np.array([1, 0, 1, 0]), scores) == pytest.approx(7 / 12)
    assert independent_ap(np.array([0, 1, 1, 0]), scores) == pytest.approx(7 / 12)


def test_independent_metrics_count_local_prediction_days_including_partial_days():
    frame = pd.DataFrame({
        "participant_id": ["a", "a", "b", "b"],
        "w_start_s": [84_600, 86_400, 3_600, 5_400],
        "y": [0, 0, 1, 1],
        "prediction": [1, 0, 1, 0],
        "score": [0.8, 0.1, 0.8, 0.7],
    })
    result = independent_metrics(frame)
    assert result["confusion_matrix"] == [[1, 1], [1, 1]]
    assert result[DAYS] == 2
    assert result[FP_DAY] == result["f1"] == result["precision"] == result["recall"] == 0.5


def test_undefined_participant_metrics_remain_missing_without_dropping_the_person():
    frame = pd.DataFrame({"participant_id": ["a"], "w_start_s": [1800], "fold": [1],
                          "y": [0], "prediction": [0], "score": [0.1]})
    row, = participant_metrics(frame)
    assert row["rows"] == row[DAYS] == 1
    assert row[FP_DAY] == 0
    assert set(row["undefined_metrics"].split(",")) == {"f1", "precision", "recall", "pr_auc_ap"}
    assert all(row[k] is None for k in row["undefined_metrics"].split(","))
