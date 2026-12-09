import json

import numpy as np
import pandas as pd
import pytest

from src.data.mpu_pipeline import DEFAULTS, sessions, windows
from src.models import personalization_data as data
from src.models import personalization_experiment as exp
from src.models import personalization_metrics as metric


def events(rows):
    records = [{"ts_s": t, "sensor_id": sensor, "Screen_Value": value if sensor == "Screen" else None,
                "App_Value": value if sensor == "App" else None, "Notif_Action": None}
               for t, sensor, value in rows]
    return pd.DataFrame(records).sort_values("ts_s", kind="stable").reset_index(drop=True)


@pytest.fixture
def timeline():
    return events([(s + 1, "Batt", None) for s in range(22 * data.DAY, 44 * data.DAY + 1, data.WIN_S)]
                  + [(s + offset, sensor, val)
                     for s in range(22 * data.DAY, 44 * data.DAY, data.DAY)
                     for offset, sensor, val in ((2, "Screen", "Off"), (4, "Screen", "Unlocked"),
                                                 (8, "Screen", "Off"), (10, "App", "one"),
                                                 (3700, "Screen", "Unlocked"), (4950, "Screen", "Off"))])


def test_real_cutoff_nested_histories_and_shared_test(timeline):
    person, _, _ = data.prepare_participant("u1", timeline)
    fit = 37 * data.DAY
    assert person.reason is None
    assert (person.test.w_start_s >= fit).all()
    assert (person.test.target_end_s <= fit + 7 * data.DAY).all()
    assert set(person.test.target_start_s // data.DAY) == set(range(37, 44))
    last = set()
    for n in data.HISTORIES:
        rows = person.history[n]
        assert (rows.band_start_s == fit - n * data.DAY).all()
        assert (rows.information_cutoff_s == fit).all()
        assert (rows.target_end_s <= fit).all()
        assert (rows.w_start_s > fit - n * data.DAY).all()
        assert last < set(rows.w_start_s)
        last = set(rows.w_start_s)
        assert not last & set(person.test.w_start_s)


def test_long_delay_is_excluded_pending_actual_closure():
    raw = events([(1, "Screen", "Off"), (10, "Screen", "Unlocked"), (20, "Screen", "Off"),
                  (25, "App", "one"), (1801, "Batt", None), (3601, "Batt", None),
                  *[(3700 + s, "Screen", v) for s, v in enumerate(["Unlocked", "Off"] * 5)],
                  (4000, "Screen", "Unlocked"), (5000, "Screen", "On"),
                  (49_000, "Screen", "Off"), (50_001, "Batt", None)])
    closed = sessions(raw)
    source = windows(raw, closed, DEFAULTS)
    table = data.add_horizons(source.assign(uuid="u1"), closed, None)
    target = table.loc[table.w_start_s.eq(1800)].iloc[0]
    assert target.target_end_s == 5400 and target.y_next_rapid == target.y_next_any == 1
    assert target.long_evidence_s == 14_800
    assert target.rapid_evidence_s - target.target_end_s > 3 * 3600
    for cutoff in (20_000, 49_000):
        kept, excluded, audit = data.certified_band(table, raw, closed, 0, cutoff)
        assert 1800 not in set(kept.w_start_s) and excluded["late_evidence"] == 1
        row, = audit.loc[audit.w_start_s.eq(1800)].itertuples(index=False)
        assert row.reason == "late_evidence" and row.information_cutoff_s == cutoff
    kept, _, _ = data.certified_band(table, raw, closed, 0, 49_001)
    assert 1800 in set(kept.w_start_s)


def test_open_session_has_features_but_no_fabricated_label_and_gap_blocks_pair():
    raw = events([(1, "Screen", "Off"), (10, "Screen", "Unlocked"), (20, "Screen", "Off"),
                  (25, "App", "one"), (1801, "Batt", None), (3601, "Batt", None),
                  (3700, "Screen", "Unlocked"), (5401, "Screen", "On"), (7201, "Batt", None)])
    closed = sessions(raw)
    assert len(closed) == 1
    source = windows(raw, closed, DEFAULTS)
    table = data.add_horizons(source.assign(uuid="u1"), closed, 3700)
    assert np.isposinf(table.loc[1, "rapid_evidence_s"])
    assert table.loc[1, data.TARGET] == 0  # Archived label omits the terminal session.
    assert not table.loc[2, "target_ok"] and pd.isna(table.loc[2, data.TARGET])
    _, counts, _ = data.certified_band(table, raw, closed, 0, 7200)
    assert counts["unclosed_start"] == 1 and counts["missing_heartbeat_pair"] >= 1
    values = data.causal_features(source, 3700)
    assert values.loc[2, "screen_s"] == 1700 and values.loc[2, "sessions_started"] == 1
    prefix = raw.loc[raw.ts_s.lt(5400)]
    prefix_table = windows(prefix, sessions(prefix), DEFAULTS, t_end=5400)
    pd.testing.assert_frame_equal(data.causal_features(prefix_table, 3700), values.iloc[:3])


def test_duration_depends_on_real_off_time_and_night():
    raw = events([(1, "Batt", None), (1801, "Batt", None), (2000, "Screen", "Unlocked"),
                  (3750, "Screen", "Off"), (4000, "Batt", None)])
    closed = sessions(raw)
    grid = data.add_horizons(windows(raw, closed, DEFAULTS), closed, None)
    assert grid.loc[0, ["y_next_long", "y_next_night"]].tolist() == [1, 1]
    assert grid.loc[0, data.HORIZONS].tolist() == [3750, 3750, 3750]


def test_heartbeat_day_missing(timeline):
    s = timeline.ts_s
    raw = timeline.loc[~(timeline.sensor_id.eq("Batt") & s.ge(38 * data.DAY) & s.lt(39 * data.DAY))]
    person, _, _ = data.prepare_participant("u1", raw)
    assert person.reason == "test_coverage"


def histories(uid, labels):
    return pd.DataFrame({"uuid": [uid] * len(labels), "w_start_s": np.arange(len(labels)) * data.WIN_S,
                         data.TARGET: labels}, index=np.arange(len(labels)) + 10)


@pytest.mark.parametrize("ratio", metric.RATIOS)
def test_weights_role_separation_and_general_pool_identity(ratio):
    membership = {"training": ["p1", "p2"], "validation": ["v1"], "test": ["x1", "x2"]}
    pool = pd.concat([histories("p1", [0, 1] * 150), histories("p2", [1, 0] * 150)])
    single_class = histories("x1", [1] * 12)
    general, none = exp.fit_inputs(exp.Fit(1, "general"), pool, None, membership, "validation")
    assert none is None and general is pool
    job = exp.Fit(1, "weighted", "x1", 1, ratio)
    train, weights = exp.fit_inputs(job, pool, single_class, membership, "test")
    pd.testing.assert_frame_equal(train.iloc[:len(pool)], general.reset_index(drop=True))
    assert weights.index.equals(train.index)
    assert weights.sum() == pytest.approx(len(pool))
    assert weights.iloc[len(pool):].sum() / weights.iloc[:len(pool)].sum() == pytest.approx(ratio)
    assert set(train.uuid) == {"p1", "p2", "x1"}
    with pytest.raises(ValueError, match="different participant or role"):
        exp.fit_inputs(job, pool, histories("x2", [0, 1] * 8), membership, "test")
    with pytest.raises(ValueError, match="different participant or role"):
        exp.fit_inputs(job, pool, single_class, membership, "validation")
    with pytest.raises(ValueError, match="frozen training cohort"):
        exp.fit_inputs(exp.Fit(1, "general"), train, None, membership, "validation")
    with pytest.raises(ValueError, match="single_class"):
        exp.fit_inputs(exp.Fit(1, "personal", "x1", 1), pool, single_class, membership, "test")
    assert data.model_availability(histories("x1", [])) == ("no_samples", "no_samples")
    assert data.model_availability(histories("x1", [0, 1])) == ("too_few_samples", "too_few_samples")


def scores():
    return pd.DataFrame([{"fold": 1, "uuid": uid, "days": n, "arm": arm, "ratio": ratio, "score": score,
                          "w_start_s": i * data.WIN_S, "y": y, "prediction": int(score >= .5)}
                         for uid, values in (("v1", [0, 1]), ("v2", [0, 0]))
                         for n in data.HISTORIES for arm in metric.ARMS
                         for ratio in (metric.RATIOS if arm == "weighted" else (None,))
                         for i, y in enumerate(values) for score in [.95 if y else .05]])


def test_inner_only_selection_same_keys_and_tie_breaks():
    frame = scores()
    chosen = metric.select_policy(frame, {"v1", "v2"}, 1)
    assert chosen["ratio"] == min(metric.RATIOS)
    assert set(chosen["thresholds"].values()) == {.95}
    assert set(chosen["ratios"][.01]["defined_by_days"].values()) == {1}
    with pytest.raises(ValueError, match="inner validation"):
        metric.select_policy(frame, {"v1"}, 1)
    with pytest.raises(ValueError, match="unequal validation rows"):
        metric.select_policy(frame.drop(frame.loc[frame.ratio.eq(.01)].index[0]), {"v1", "v2"}, 1)
    undefined = metric.select_policy(frame.loc[frame.uuid.eq("v2")], {"v1", "v2"}, 1)
    assert undefined["ratio"] is None and all(v is None for v in undefined["thresholds"].values())


def test_shared_test_keys_for_each_model_and_n():
    frame = scores().loc[lambda f: f.ratio.isna() | f.ratio.eq(.01)]
    expected = {(1, uid): histories(uid, labels) for uid, labels in [("v1", [0, 1]), ("v2", [0, 0])]}
    metric.validate_prediction_keys(frame, expected)
    with pytest.raises(ValueError, match="immutable participant test week"):
        metric.validate_prediction_keys(frame.drop(frame.index[0]), expected)


def test_metrics_days_macro_pooled_and_paired_intervals():
    stamps = [84_599, 84_600, 84_600, 86_400]
    frame = pd.DataFrame({"uuid": ["a", "a", "b", "b"], "w_start_s": stamps,
                          "y": [1, 0, 0, 0], "score": [.9, .75, .2, .1], "prediction": [1, 1, 0, 0]})
    stats = metric.metrics(frame)
    assert stats["participant_days"] == 3 and stats["false_alarms_per_day"] == pytest.approx(1/3)
    assert stats["f1"] == pytest.approx(2/3) and stats["ap"] == 1
    b_test = metric.metrics(frame.loc[frame.uuid.eq("b")])
    assert b_test["ap"] is b_test["recall"] is b_test["precision"] is b_test["f1"] is None
    fitted = scores().loc[lambda f: f.ratio.isna() | f.ratio.eq(.01)]
    participants, summary = metric.summarize_predictions(fitted)
    paired = metric.paired_intervals(participants, {"d": ("ap", [(14, "weighted", 1), (14, "general", -1)])},
                                     repeats=100)
    assert paired["d"]["difference"] == 0 and paired["d"]["paired_participants"] == 1
    assert paired["d"]["ci95"] == [0, 0] and paired["d"]["undefined_draws"] > 0
    assert summary[0]["participants"] == 2 and summary[0]["defined"]["ap"] == 1


def test_resume_rejects_config_changes_and_writes_atomically(tmp_path):
    config = {"source": "abc", "ratios": list(metric.RATIOS)}
    fingerprint = exp.open_manifest(tmp_path, config)
    assert exp.open_manifest(tmp_path, config) == fingerprint
    with pytest.raises(ValueError, match="configuration or source"):
        exp.open_manifest(tmp_path, config | {"source": "changed"})
    stored = tmp_path / "file.json"
    exp.write_json(stored, {"a": 1})

    def interrupted(path):
        path.write_text("incomplete")
        raise RuntimeError("simulated interruption")

    with pytest.raises(RuntimeError):
        exp.write_atomic(stored, interrupted)
    assert json.loads(stored.read_text()) == {"a": 1}


def test_completed_fit_resumes_without_training_and_rejects_changed_scores(tmp_path, monkeypatch):
    class DemoModel:
        def __init__(self, **kwargs):
            pass

        def fit(self, frame, labels, sample_weight):
            return self

        def predict_scores(self, frame):
            return frame.screen_s.to_numpy() / 1800

    # Avoid serializing a local testing class, while exercising the actual model checkpoint checks.
    monkeypatch.setattr(exp, "XGBoostModel", DemoModel)
    monkeypatch.setattr(exp.joblib, "dump", lambda model, path: path.write_bytes(b"model"))
    monkeypatch.setattr(exp.joblib, "load", lambda path: DemoModel())
    pool = histories("training", [0, 1])
    week = histories("validation", [0, 1])
    for name in data.FEATURES:
        pool[name] = [0., 1.]
        week[name] = [0., 1.]
    person = data.Participant(pool, {}, week, {}, {}, None)
    models, work = tmp_path / "models", tmp_path / "work"
    job = exp.Fit(1, "general")
    args = (job, pool, None, {"training": ["training"]}, {"validation": person}, {}, work, models, "frozen")
    saved, scores = exp.run_fit(*args)
    monkeypatch.setattr(exp, "XGBoostModel", lambda **kwargs: pytest.fail("Completed fit was retrained"))
    loaded, replay = exp.run_fit(*args)
    assert loaded == saved
    np.testing.assert_array_equal(scores.score, replay.score)
    path = work / "predictions" / f"{job.key}.csv.gz"
    path.write_bytes(b"tampered")
    with pytest.raises(ValueError, match="Checkpoint integrity"):
        exp.run_fit(*args)


def test_outer_rosters_keep_undefined_users_and_reject_missing_arms():
    people = {}
    for uid, outcomes in (("v1", [0, 1] * 6), ("v2", [0] * 12)):
        labels = histories(uid, outcomes)
        week = histories(uid, outcomes[:2])
        people[uid] = data.Participant(labels, dict.fromkeys(data.HISTORIES, labels), week, {}, {}, None)
    outer = data.ExperimentData(people, {1: {"test": ["v1", "v2"]}}, {}, {}, {})
    frame = scores().loc[lambda f: (f.ratio.isna() | f.ratio.eq(.01))
                          & ~(f.uuid.eq("v2") & f.arm.eq("personal"))]
    report = exp.comparison_reports(outer, frame)
    assert report["coverage"] == 2
    assert report["three_arm_common_contrasts"][report["primary"]]["paired_participants"] == 1
    assert report["three_arm_by_history"]["1"][0]["participants"] == 1
    json.dumps(report, allow_nan=False)
    with pytest.raises(ValueError, match="coverage differs"):
        exp.comparison_reports(outer, frame.loc[~(frame.days.eq(1) & frame.arm.eq("weighted"))])


def test_full_selection_must_be_complete_and_intact(tmp_path):
    from src.models import personalization_full as full

    selection = tmp_path / "selection.json"
    evidence = tmp_path / "fold_1_scores.csv.gz"
    evidence.write_bytes(b"validation scores")
    policy = {"manifest_sha256": "manifest", "policies": [{"fold": f} for f in (1, 2, 3)],
              "inventory": {"fits": 3},
              "validation_files": {evidence.name: exp.sha256_file(evidence)}}
    exp.write_json(selection, policy)
    receipt = tmp_path / "selection.sha256.json"
    exp.write_json(receipt, {"sha256": exp.sha256_file(selection)})
    manifest = {"validation_jobs": ["one", "two", "three"]}
    _, by_fold, _ = full.frozen_policy(selection, "manifest", manifest)
    assert set(by_fold) == {1, 2, 3}
    with pytest.raises(ValueError, match="different run"):
        full.frozen_policy(selection, "wrong", manifest)
    evidence.write_bytes(b"changed scores")
    with pytest.raises(ValueError, match="validation evidence"):
        full.frozen_policy(selection, "manifest", manifest)
    exp.write_json(selection, policy | {"policies": policy["policies"][:2]})
    with pytest.raises(ValueError, match="policy hash"):
        full.frozen_policy(selection, "manifest", manifest)


def test_independent_saved_prediction_verification_with_undefined_ap():
    from src.models import personalization_full as full
    from src.models import personalization_report as report

    parts = []
    for fold in range(1, 4):
        subset = scores().loc[lambda f: (f.ratio.isna() | f.ratio.eq(.01)) &
                             f.days.eq(14)].copy()
        subset["fold"] = fold
        subset["uuid"] = subset.uuid + str(fold)
        mask = subset.arm.eq("weighted") & subset.y.eq(1)
        subset.loc[mask, "score"] = .05 if fold == 1 else .7
        parts.append(subset)
    frame = pd.concat(parts, ignore_index=True)
    participants, summaries = metric.summarize_predictions(frame)
    assert report.verify_scope(frame, summaries) == 3
    key = "delta"
    primary = metric.paired_intervals(participants, {key: ("ap", [(14, "weighted", 1), (14, "general", -1)])})[key]
    check = report.check_primary(frame, primary, full.BOOTSTRAP)
    assert check == {"eligible": 6, "defined": 3, "undefined": 3, "primary_bootstrap_reproduced": True}
