from pathlib import Path

import pandas as pd
import pytest

from src.models.audit_app_categories import load_mapping, target_screen_coverage


def measure(markers, start, end, windows):
    events = pd.DataFrame(markers, columns=["ts_s", "sensor_id", "App_Value", "Screen_Value"])
    sessions = pd.DataFrame([(start, end)], columns=["start_s", "end_s"])
    return target_screen_coverage(events, sessions, windows)


def test_attribution_clips_to_target_windows_without_backfill_or_carry_over():
    totals, uncapped, capped, unknown, windows = measure(
        [(-1, "App", "example.before", None),
         (100, "App", "example.music", None),
         (1850, "App", "example.next", None),
         (1950, "App", "example.after", None)],
        0, 1950, [0, 1800],
    )
    assert totals == [1800, 150]
    assert uncapped == {"example.music": 1750, "example.next": 100}
    assert capped == {"example.music": 300, "example.next": 100}
    assert unknown == {"before_foreground": 100, "hold_expired": 1450}
    assert windows == (2, 2)


def test_blank_prefixes_conflicts_and_screen_resets_stop_package_attribution():
    totals, uncapped, capped, unknown, _ = measure(
        [(0, "Screen", None, "Unlocked"),
         (0, "App", "example.chat", None),
         (10, "App", "example.chat", None),
         (10, "Screen", None, "On"),
         (20, "App", None, None),
         (30, "App", "+launcher", None),
         (40, "App", "=keyboard", None),
         (50, "App", "-system", None),
         (60, "App", "example.chat", None),
         (60, "App", "example.maps", None),
         (70, "App", "example.maps", None)],
        0, 80, [0],
    )
    assert totals == [80]
    assert uncapped == capped == {"example.chat": 10, "example.maps": 10}
    assert unknown == dict.fromkeys(
        ("screen_reset", "blank", "launcher", "keyboard", "system_prefix", "conflicting_app"), 10
    )


def test_mapping_keeps_unverified_rows_out_of_the_candidate_set(tmp_path):
    delivered = Path("reports/paper_experiments/target_definition/app_categories_v1.csv")
    rows = load_mapping(delivered)
    assert rows["com.whatsapp"]["proposed_scope"] == "candidate"
    assert rows["org.pielot.sns2"]["verification_status"] == "unverified"
    invalid = tmp_path / "invalid.csv"
    invalid.write_text(delivered.read_text().replace("unverified,review", "unverified,candidate"))
    with pytest.raises(ValueError, match="unverified"):
        load_mapping(invalid)
