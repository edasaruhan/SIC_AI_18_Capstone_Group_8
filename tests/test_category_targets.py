import numpy as np
import pandas as pd
import pytest

from src.data.mpu_pipeline import sessions
from src.models.category_targets import calculate_labels, next_labels


MAPPING = {
    "example.chat": {"category": "messaging", "verification_status": "verified_official",
                     "proposed_scope": "candidate"},
    "example.maps": {"category": "navigation_transit", "verification_status": "verified_official",
                     "proposed_scope": "candidate"},
    "example.music": {"category": "music_podcast", "verification_status": "verified_official",
                      "proposed_scope": "candidate"},
    "example.game": {"category": "game", "verification_status": "verified_official",
                     "proposed_scope": "keep"},
}


def screen(stamp, value):
    return stamp, "Screen", None, value


def app(stamp, package):
    return stamp, "App", package, None


def calculate(rows, valid=(True, True), first=0, mapping=MAPPING):
    events = pd.DataFrame(sorted(rows, key=lambda r: r[0]),
                          columns=["ts_s", "sensor_id", "App_Value", "Screen_Value"])
    return calculate_labels(events, sessions(events), np.arange(len(valid)) * 1800 + first,
                            np.asarray(valid), mapping)


def test_long_runs_are_not_bridged_across_an_excluded_app():
    rows = [screen(0, "Unlocked"), app(0, "example.game"), app(660, "example.chat"),
            app(960, "example.game"), screen(1680, "Off")]
    original, *_ = calculate(rows, mapping={})
    filtered, duration, *_ = calculate(rows)
    assert original[0].tolist() == [True, True, False, True]
    assert filtered[0].tolist() == [False, True, False, True]
    assert duration["messaging"][0] == 300


def test_uninterrupted_excluded_app_has_no_hold_timeout_and_repeats_do_not_break_it():
    rows = [screen(0, "Unlocked"), app(0, "example.maps"), app(720, "example.maps"),
            app(1400, "example.maps"), screen(2400, "Off")]
    labels, duration, _, horizon, _ = calculate(rows)
    assert not labels.any()
    np.testing.assert_array_equal(duration["navigation_transit"], [1800, 600])
    assert horizon[0] == 3600


def test_exact_duration_thresholds_and_night_end_half_open_boundary():
    rows = [screen(16200, "Unlocked"), app(16200, "example.game"), app(16500, "example.music"),
            app(18000, "example.game"), screen(19200, "Off")]
    labels, duration, *_ = calculate(rows, first=16200)
    assert labels[:, :2].tolist() == [[False, True], [True, False]]
    np.testing.assert_array_equal(duration["music_podcast"], [1500, 0])


def test_no_backfill_and_unknown_package_retains_original_screen_contribution():
    rows = [screen(0, "Unlocked"), app(600, "example.unmapped"), app(1200, "example.music"),
            screen(1500, "Off")]
    labels, duration, starts, *_ = calculate(rows)
    assert labels[0].tolist() == [True, True, False, True]
    assert duration["before_app"][0] == 600
    assert duration["unverified_package"][0] == 600
    assert starts["no_early_app"][0] == 1


def test_v1_observation_gap_forgets_app_until_new_trustworthy_marker():
    rows = [screen(0, "Unlocked"), app(0, "example.chat"), app(3610, "example.chat"), screen(5400, "Off")]
    labels, duration, *_ = calculate(rows, valid=(True, False, True, True))
    np.testing.assert_array_equal(duration["messaging"], [1800, 0, 1790, 0])
    np.testing.assert_array_equal(duration["v1_gap"], [0, 1800, 10, 0])
    _, shifted = next_labels(labels, np.array([True, False, True, True]))
    assert shifted.tolist() == [[False, False, False, False]]


def rapid_rows(packages):
    rows = []
    for i, package in enumerate(packages):
        t = 60 * i
        rows.extend((screen(t, "Unlocked"), app(t + 10, package), screen(t + 25, "Off")))
    return rows


@pytest.mark.parametrize("packages, excluded", [
    (["example.chat", "example.maps", "example.music"] * 2, 6),
    (["example.game"] * 5 + ["example.chat"], 1),
    (["example.game"] * 6, 0),
])
def test_rapid_uses_exactly_six_eligible_starts(packages, excluded):
    rows = rapid_rows(packages)
    baseline, *_ = calculate(rows, mapping={})
    labels, _, counts, *_ = calculate(rows)
    assert baseline[0, 2]
    assert bool(labels[0, 2]) == (excluded == 0)
    assert sum(counts[k][0] for k in counts if k in {"messaging", "navigation_transit", "music_podcast"}) == excluded


def test_rapid_keeps_unverified_late_and_conflicting_first_apps_and_ignores_repeat_unlock():
    rows = rapid_rows(["example.game"] * 3)
    rows += [
        screen(180, "Unlocked"), app(181, "example.unmapped"), app(182, "example.chat"), screen(205, "Off"),
        screen(240, "Unlocked"), app(251, "example.chat"), screen(265, "Off"),
        screen(300, "Unlocked"), app(301, "example.chat"), app(301, "example.maps"),
        screen(302, "Unlocked"), app(303, "example.chat"), screen(325, "Off"),
    ]
    labels, _, counts, *_ = calculate(rows)
    assert labels[0, 2]
    assert sum(x[0] for x in counts.values()) == 6
    assert {k: counts[k][0] for k in ("unverified_package", "no_early_app", "conflicting_app")} == {
        "unverified_package": 1, "no_early_app": 1, "conflicting_app": 1,
    }


def test_rapid_can_exclude_start_from_duration_invalid_closed_session():
    rows = rapid_rows(["example.game"] * 5)
    rows += [screen(300, "Unlocked"), app(301, "example.chat"), screen(11200, "Off")]
    baseline, *_ = calculate(rows, mapping={})
    labels, duration, counts, duration_until, rapid_until = calculate(rows)
    assert baseline[0, 2] and not labels[0, 2]
    assert "messaging" not in duration and counts["messaging"][0] == 1
    assert duration_until[0] == 11100
    assert rapid_until[0] == 11200
