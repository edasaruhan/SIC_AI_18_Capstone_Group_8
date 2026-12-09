import numpy as np
import pandas as pd
import pytest

from src.data import mpu_causal_v1 as causal
from src.models import causal_personalization as adapted
from src.models import personalization_experiment as runner
from src.models import personalization_metrics as metrics


def test_fixed_cutoff_can_complete_a_heartbeat_window_before_the_next_event():
    grid = 1_465_603_200_000
    grid -= grid % causal.WINDOW
    ticks = np.array([grid + 5, grid + causal.WINDOW + 5])
    archive = causal.Archive(ticks, ticks, [], {}, np.empty(0, dtype="int64"))
    cutoff = grid + 2 * causal.WINDOW
    causal_prefix = adapted.project_at_cutoff(archive, 2, cutoff, inclusive=False)
    assert causal_prefix.loc[grid, "target_ok"]
    assert causal_prefix.loc[grid, "y_cert_any"] == 0
    archive_terminal = adapted.project_at_cutoff(archive, 2, int(ticks[-1]), inclusive=True)
    assert not archive_terminal.loc[grid, "target_ok"]


def test_local_day_counts_and_undefined_positive_metrics():
    result = metrics.metrics(pd.DataFrame({"uuid": ["u", "u"], "w_start_s": [0, 1800],
                                          "prediction_local_day": [100, 101],
                                          "y": [0, 0], "prediction": [1, 0], "score": [0.8, 0.1]}))
    assert result["participant_days"] == 2 and result["false_alarms_per_day"] == 0.5
    assert result["ap"] is None and result["recall"] is None


def test_missing_training_contributor_is_explicit_and_cross_role_still_fails():
    roles = {"training": ["a", "b"], "validation": ["v"], "test": ["t"]}
    evidence = pd.DataFrame({"uuid": ["a", "a"], "w_start_s": [0, 1800], "y_next_any": [0, 1]})
    fit = runner.Fit(1, "general")
    with pytest.raises(ValueError):
        runner.fit_inputs(fit, evidence, None, roles, "validation")
    rows, _ = runner.fit_inputs(fit, evidence, None, roles, "validation", allow_missing_members=True)
    pd.testing.assert_frame_equal(rows, evidence)
    with pytest.raises(ValueError):
        runner.fit_inputs(fit, evidence.assign(uuid="v"), None, roles, "validation",
                          allow_missing_members=True)
