import numpy as np
import pandas as pd
import pytest

from src.data import mpu_causal_v1 as p
from src.models import causal_dataset_v1 as consume

T = 1_465_603_200_000
T = T // p.WINDOW * p.WINDOW


def marker(seconds, screen=None, apps=(), vote=2):
    return p.Marker(T + round(seconds * 1000), screen, apps, int("" in apps), vote)


def archive(markers, activity=(0, 600, 1200, 1800, 2400, 3000, 3600, 4200, 4800, 5400, 6000, 6600)):
    marks = sorted(markers, key=lambda row: row.time)
    heartbeat = T + np.array(activity, dtype="int64") * 1000
    reliable = np.unique(np.r_[heartbeat, [m.time for m in marks]]).astype("int64")
    return p.Archive(reliable, heartbeat, marks, {}, np.empty(0, dtype="int64"))


def test_future_mutations_leave_first_prediction_untouched():
    initial = [marker(4, "Unlocked"), marker(10, apps=("a",)), marker(1799, apps=("b",))]
    shapes = [
        [marker(1800, "Off")],
        [marker(1800, "On"), marker(1810, "Unlocked")],
        [marker(1801, apps=("c",)), *[marker(1820 + i * 4, vote=-5) for i in range(30)]],
        [],
    ]
    frames = [p.build_windows(archive(initial + tail), 2, verify=True)[0] for tail in shapes]
    a = frames[0].loc[0, list(p.FEATURES)]
    for frame in frames[1:]:
        pd.testing.assert_series_equal(frame.loc[0, list(p.FEATURES)], a)
    assert a.screen_s == 1796 and a.app_switches == 1
    assert frames[0].at[1, "prev_session_s"] == 0  # Off at this start is still unobserved.


def test_open_end_counts_as_feature_and_keeps_uncertain_duration():
    windows, sessions, checked = p.build_windows(
        archive([marker(1799, "Unlocked")], (0, 1750, 1810, 3590, 3700)), 2, verify=True)
    assert checked == len(windows)
    assert sessions[0].reason == "open" and sessions[0].available_at is None
    assert windows.at[0, "sessions_started"] == 1 and windows.at[0, "screen_s"] == 1
    assert windows.at[0, "target_ok"] and windows.at[0, "y_uncertain_long"]
    assert pd.isna(windows.at[0, "y_cert_long"])
    assert pd.isna(windows.at[0, "evidence_long_ms"])


def test_repeated_unlock_close_on_and_timeout():
    events = archive([marker(1, "Unlocked"), marker(2, "Unlocked"), marker(2.2, "On"),
                      marker(4, "On"), marker(5, "Unlocked"), marker(4000, "Off")],
                     (0, 10, 1800, 4000, 4200))
    windows, sessions, _ = p.build_windows(events, 2, verify=True)
    first, second = sessions
    assert (first.reason, first.screen_conflict, first.duration) == ("on", True, 3000)
    assert second.reason == "timeout"
    assert second.estimated_end == T + 1_800_000
    assert second.available_at == T + 3_600_000
    assert windows.at[0, "sessions_started"] == 2
    assert windows.at[1, "screen_s"] == 1800
    assert windows.at[2, "prev_session_s"] == 3  # deadline is on this boundary


def test_event_on_deadline_cancels_timeout():
    events = archive([marker(0, "Unlocked"), marker(1800, "Off")], (0, 3600, 3601))
    _, sessions, _ = p.build_windows(events, 2, verify=True)
    assert len(sessions) == 1 and sessions[0].reason == "off"


def test_clock_requires_support_time_and_never_relables_past():
    clock = p.Clock(2)
    for i in range(20):
        clock.observe(T + i, -5)
    assert clock.offset == 2
    clock.observe(T + 60_000, -5)
    assert clock.snapshot() == (-5, "confirmed")
    clock.observe(T + 60_001, 2)
    assert clock.snapshot() == (-5, "pending")
    clock.observe(T + 60_002, -5)
    assert clock.snapshot() == (-5, "confirmed")
    events = [marker(1801 + j * 4, vote=-5) for j in range(25)]
    a, _, _ = p.build_windows(archive(events), 2, verify=True)
    b, _, _ = p.build_windows(archive([]), 2, verify=True)
    np.testing.assert_array_equal(a.w_start_ms, b.w_start_ms)
    assert a.at[1, "local_offset_h"] == b.at[1, "local_offset_h"] == 2
    assert a.at[2, "local_offset_h"] == -5
    assert a.at[1, "clock_transition"] and a.at[1, "clock_uncertain"]


def test_raw_order_conflict_and_nonclock_sources():
    raw = pd.DataFrame([
        ["2016-06-10 12:00:01", T + 1900, "Screen", "Off", "", ""],
        ["2016-06-10 12:00:01", T + 1000, "Screen", "Unlocked", "", ""],
        ["2016-06-10 12:00:01", T + 1900, "Screen", "Unlocked", "", ""],
        ["2016-06-10 12:00:06", T + 6000, "Esm", "", "", ""],
        ["2016-06-10 12:00:07", T + 7000, "Photo", "", "", ""],
        ["2016-06-10 12:00:08", T + 8000, "Screen", "Off", "", ""],
    ], columns=p.SOURCE_COLUMNS)
    events = p.clean_archive(raw, 2, "2016-06-01", "2016-06-30")
    np.testing.assert_array_equal(events.reliable - T, [1000, 1900, 8000])
    assert events.markers[1].screen == "conflict" and events.markers[1].vote is None
    windows, sessions, _ = p.build_windows(events, 2, verify=True)
    assert sessions[0].reason == "off" and sessions[0].screen_conflict
    assert windows.at[0, "sessions_started"] == 1
    assert windows.at[0, "screen_conflicts"] == 1


def test_missing_app_filter_and_state_boundaries():
    raw = [marker(1, "Unlocked", ("com.a",)), marker(2, apps=("",)),
           marker(3, apps=("com.a",)), marker(4, apps=("+launcher",)),
           marker(5, apps=("",)), marker(6, apps=("com.b",)),
           marker(7, apps=("com.b", "com.c")), marker(8, apps=("com.c",)),
           marker(9, "Off"), marker(10, "Unlocked"), marker(11, apps=("com.d",)),
           marker(12, apps=("",)), marker(13, "Off")]
    windows, _, _ = p.build_windows(archive(raw), 2, verify=True)
    assert windows.at[0, "app_switches"] == 3
    assert windows.at[0, "app_session_limited"] == 1
    assert windows.at[0, "missing_app"] == 3
    assert windows.at[0, "sessions_started"] == 2


@pytest.mark.parametrize(("events", "expected"), [
    (["a", "b"], 1), (["a", "", "b"], 1), (["a", "", "a"], 0),
    (["a", ""], 0), (["", "b"], 0), (["a", "Off", "Unlocked", "b"], 1),
    (["a", "Unlocked", "b"], 1),
])
def test_final_app_contract(events, expected):
    markers = [marker(0, "Unlocked")]
    for second, value in enumerate(events, 1):
        markers.append(marker(second, value) if value in p.SCREEN else marker(second, apps=(value,)))
    frame, _, _ = p.build_windows(archive(markers), 2, verify=True)
    assert frame.at[0, "app_switches"] == expected


def test_final_app_carries_across_windows_and_skips_unordered_millisecond():
    source = [marker(1799, apps=("com.a",)), marker(1800, apps=("com.a", "com.b")),
              marker(1801, apps=("com.b",))]
    frame, _, _ = p.build_windows(archive(source), 2, verify=True)
    prefix, _, _ = p.build_windows(archive(source[:1]), 2, verify=True)
    assert frame.app_switches.iloc[:2].tolist() == [0, 1]
    pd.testing.assert_series_equal(frame.loc[0, list(p.FEATURES)], prefix.loc[0, list(p.FEATURES)])
    reverse = [source[0], marker(1800, apps=("com.b", "com.a")), source[2]]
    alternate, _, _ = p.build_windows(archive(reverse), 2, verify=True)
    pd.testing.assert_series_equal(frame.app_switches, alternate.app_switches)


def test_literal_null_is_missing_in_the_raw_csv_projection():
    raw = pd.DataFrame([
        ["", T + 1000, "Screen", "Unlocked", "", ""],
        ["", T + 2000, "App", "", "com.a", ""],
        ["", T + 3000, "App", "", "null", ""],
        ["", T + 4000, "App", "", "com.a", ""],
        ["", T + 5000, "App", "", "NULL", ""],
        ["", T + 6000, "App", "", "com.b", ""],
    ], columns=p.SOURCE_COLUMNS)
    events = p.clean_archive(raw, 2, "2016-06-01", "2016-06-30")
    windows, _, _ = p.build_windows(events, 2, verify=True)
    assert windows.at[0, "missing_app"] == 2
    assert windows.at[0, "app_switches"] == 1


def test_three_hour_limit_preserves_observed_start_but_invalidates_full_duration():
    a = archive([marker(0, "Unlocked"), marker(11_000, "Off")], tuple(range(0, 13_000, 600)))
    w, sessions, _ = p.build_windows(a, 2, verify=True)
    assert sessions[0].duration > p.CAP
    assert w.screen_s.sum() == p.CAP / 1000
    assert w.sessions_started.sum() == 1 and w.lab_long.sum() == 0
    assert w.clean_screen_s.sum() == 0


def test_local_day_edges_only_use_information_known_at_the_boundary():
    midnight = T // p.DAY * p.DAY
    frame = pd.DataFrame({
        "w_start_ms": [midnight - p.WINDOW, midnight],
        "local_day": [midnight // p.DAY - 1, midnight // p.DAY],
        "local_offset_h": [0, 0],
        "clock_status": ["confirmed", "confirmed"],
        "clock_uncertain": [False, True],  # A new candidate arrives after midnight.
    })
    assert consume.local_day_edges(frame, calendar_policy="confirmed") == {midnight // p.DAY: midnight}
    frame.at[1, "clock_status"] = "revalidating"
    assert not consume.local_day_edges(frame, calendar_policy="confirmed")
    assert consume.local_day_edges(frame, calendar_policy="retained") == {midnight // p.DAY: midnight}


def test_calendar_carries_after_long_gap_and_accepts_only_the_same_pending_offset():
    clock = p.Clock(2)
    assert clock.calendar_evidence() == ("unconfirmed", None)
    for step in range(21):
        clock.observe(T + step * 3000, 2)
    known = T + 60_000
    assert clock.calendar_evidence() == ("confirmed", known)
    clock.reset()
    assert clock.calendar_evidence() == ("carried", known)
    clock.observe(T + 10 * p.DAY, 2)
    assert clock.calendar_evidence() == ("same_candidate", known)
    clock.observe(T + 10 * p.DAY + 1, 3)
    assert clock.calendar_evidence() == ("different_candidate", known)
    assert clock.offset == 2
    for step in range(1, 21):
        clock.observe(T + 10 * p.DAY + 1 + step * 3000, 3)
    assert clock.offset == 3
    assert clock.calendar_evidence() == ("confirmed", T + 10 * p.DAY + 60_001)


def test_carry_policy_preserves_a_past_midnight_when_a_later_regime_repeats_it():
    midnight = T // p.DAY * p.DAY
    grid = midnight + np.array([-p.WINDOW, 0, p.WINDOW, p.HOUR])
    offsets = np.array([0, 0, -1, -1])
    day, _, _ = p.day_hour(grid, offsets)
    # Represent a second observation of the same calendar date after a shift.
    repeated = pd.DataFrame({"w_start_ms": grid, "local_day": day, "local_offset_h": offsets,
                             "calendar_policy_status": ["carried", "same_candidate", "carried", "confirmed"]})
    date = midnight // p.DAY
    assert consume.local_day_edges(repeated.iloc[:2], calendar_policy="carry") == {date: midnight}
    assert consume.local_day_edges(repeated, calendar_policy="carry") == {date: midnight}
    repeated.loc[1, "calendar_policy_status"] = "different_candidate"
    assert not consume.local_day_edges(repeated.iloc[:2], calendar_policy="carry")
    repeated.loc[1, "calendar_policy_status"] = "unconfirmed"
    assert not consume.local_day_edges(repeated.iloc[:2], calendar_policy="carry")


def test_category_unknown_time_remains_and_empty_mapping_has_parity():
    a = archive([marker(0, "Unlocked"), marker(1, apps=("com.whatsapp",)),
                 marker(11, apps=("",)), marker(1300, "Off")])
    windows, sessions, _ = p.build_windows(a, 2, verify=True)
    windows.insert(0, "uuid", "pilot")
    base = consume.category_frame(windows, consume.category_labels(a, windows, sessions, {}))
    assert base.lab_long.equals(windows.lab_long)
    assert base.cert_any.equals(windows.cert_any)
    mapping = {"com.whatsapp": {"verification_status": "verified_official",
                                "proposed_scope": "candidate", "category": "messaging"}}
    candidate = consume.category_frame(windows, consume.category_labels(a, windows, sessions, mapping))
    assert candidate.at[0, "clean_screen_s"] == 1290
    assert candidate.at[0, "lab_long"] == 1
    assert candidate.at[0, "evidence_long_ms"] == T + 2 * p.WINDOW


def test_target_boundary_and_label_evidence_are_independent():
    a = archive([marker(1801, "Unlocked"), marker(3602, "Off")],
                (1, 1802, 3500, 3601, 5000, 5401))
    w, _, _ = p.build_windows(a, 2, verify=True)
    w.insert(0, "uuid", "u")
    consume.validate_windows(w)
    assert w.at[0, "target_ok"]
    assert w.at[0, "target_end_ms"] == T + 3600_000
    assert w.at[0, "evidence_long_ms"] == T + 3602_000
    # At five seconds into the next window the target can be used. At the
    # Off timestamp itself, the strict live cut still has not consumed it.
    kw = dict(policy="operational", state_ready_ms=T - p.WINDOW)
    assert consume.personalization_band(w, T - p.WINDOW, T + 3602_000, **kw).empty
    assert len(consume.personalization_band(w, T - p.WINDOW, T + 3605_000, **kw)) == 1
    assert w.at[2, "adjacent_valid"] and not w.at[2, "target_within_archive"]
    assert pd.isna(w.at[2, "y_next_any"])
