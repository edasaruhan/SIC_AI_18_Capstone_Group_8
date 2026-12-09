"""Adapt final causal MPU bands to the resumable personalization runner."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd

from src.data import mpu_causal_v1 as causal

from . import causal_dataset_v1 as adapter
from . import causal_main_experiment as main
from . import personalization_data as data
from . import personalization_experiment as jobs
from . import personalization_full as full
from .dataset_v1 import sha256_file

NAME = "mpu_causal_v1_personalization_v1"
WORK = Path("data/processed/paper_experiments") / NAME
MODELS = Path("models/paper_experiments") / NAME
REPORT = Path("reports/paper_experiments") / NAME
PROTOCOL = Path("documents/mpu_causal_v1_personalization.md")
HISTORY = Path("data/processed/paper_experiments/personalization_v1/full-20261206")
PHYSICAL = ["uuid", "w_start_ms", "target_start_ms", "target_end_ms"]
BAND_COLUMNS = ["uuid", "w_start_ms", "band_start_ms", "band_finish_ms", "state_ready_ms"]


def take(archive, start, end, *, inclusive):
    side = "right" if inclusive else "left"
    indices = np.searchsorted(archive.reliable, [start, end])
    stop = np.searchsorted(archive.reliable, end, side=side)
    valid = lambda t: start <= t and (t <= end if inclusive else t < end)
    return causal.Archive(archive.reliable[indices[0]:stop],
                          np.asarray([t for t in archive.heartbeat if valid(t)], dtype="int64"),
                          [m for m in archive.markers if valid(m.time)], {}, np.empty(0, dtype="int64"))


def compare_band_keys(actual, frozen):
    pd.testing.assert_frame_equal(actual[BAND_COLUMNS].reset_index(drop=True),
                                  frozen[BAND_COLUMNS].reset_index(drop=True), check_dtype=False)


def project_at_cutoff(prefix, prior, end, inclusive):
    if inclusive:
        return causal.build_windows(prefix, prior)[0].set_index("w_start_ms")
    grid = np.arange(prefix.reliable[0] // causal.WINDOW * causal.WINDOW, end, causal.WINDOW)
    sessions, calendars, _, _, conflicts, _, within = causal.scan_archive(prefix, grid, prior)
    offset = np.array([c[0] for c in calendars])
    quality = np.array([c[1] for c in calendars])
    uncertain = within | (quality[:-1] != "confirmed") | (quality[1:] != "confirmed") | (offset[:-1] != offset[1:])
    _, hour, dow = causal.day_hour(grid, offset[:-1])
    dates, _, _ = causal.day_hour(grid + causal.WINDOW, offset[1:])
    last = int(prefix.reliable[-1])
    if last + causal.WINDOW < end and sessions and sessions[-1].reason == "open":
        sessions[-1] = replace(sessions[-1], estimated_end=last, available_at=last + causal.WINDOW,
                               reason="timeout")
    # A running clock establishes completion at the cut. Last sensor time is
    # a quality observation, not a replacement for the evaluation clock.
    # Archive-end admission is still checked on the frozen full recording.
    heartbeat = np.bincount((prefix.heartbeat - grid[0]) // causal.WINDOW, minlength=len(grid)) > 0
    pair = heartbeat & np.r_[heartbeat[1:], False]
    frame = pd.DataFrame({"w_start_ms": grid, "hour": hour, "dow": dow, "prediction_local_day": dates,
                          "target_ok": pair & (grid + 2 * causal.WINDOW <= end)})
    causal.attach_targets(frame, causal.target_windows(grid, hour, uncertain, sessions, conflicts))
    return frame.set_index("w_start_ms")


def raw_check(args):
    uid, info, bands = args
    archive = causal.read_archive(data.RAW / "data" / f"{uid}.csv", info)
    prior = int(info.timezone) + 1
    cached = {}
    verified = 0
    for name, rows in bands.items():
        if rows.empty:
            continue
        start, end = (int(rows[k].iloc[0]) for k in ("band_start_ms", "band_finish_ms"))
        inclusive = name == "archive"
        if (end, inclusive) not in cached:
            prefix = take(archive, int(archive.reliable[0]), end, inclusive=inclusive)
            cached[end, inclusive] = project_at_cutoff(prefix, prior, end, inclusive)
        expected = cached[end, inclusive].loc[rows.w_start_ms]
        require = data.require
        require(expected.target_ok.all() and expected.y_cert_any.notna().all(),
                f"Unresolved target on independent prefix: {uid}/{name}")
        np.testing.assert_array_equal(expected.y_cert_any, rows.y_cert_any)
        np.testing.assert_array_equal(expected[["hour", "dow", "prediction_local_day"]],
                                      rows[["hour", "dow", "prediction_local_day"]])
        clipped = take(archive, start, end, inclusive=inclusive)
        grid = causal.window_grid(clipped.reliable)
        sessions, *_ = causal.scan_archive(clipped, grid, prior)
        screen, starts, longest, previous = causal.project_features(grid, sessions)
        switches = causal.global_app_windows(clipped.markers, grid)
        replays = pd.DataFrame({"screen_s": screen / 1000, "sessions_started": starts,
                                "longest_run_s": longest / 1000, "prev_session_s": previous / 1000,
                                "app_switches": switches}, index=grid)
        np.testing.assert_array_equal(replays.loc[rows.w_start_ms], rows[replays.columns],
                                      err_msg=f"Band feature state differs: {uid}/{name}")
        verified += len(rows)
    return verified


def load():
    windows, folds, _ = adapter.load_dataset(main.DATA)
    require = data.require
    require(folds == adapter.frozen_memberships(main.V1_LOCAL / "local_details.json",
                                                main.CATEGORY_LOCAL / "fold_memberships.json"),
            "Historical memberships differ")
    roster = {uid for f in folds for uid in f["test"]}
    keys = pd.read_csv(main.DATA / "personalization_rows.csv.gz")
    require(not keys.duplicated(["uuid", "w_start_ms", "band"]).any()
            and set(keys.uuid) <= roster, "Duplicated or unknown band key")
    sessions = pd.read_csv(main.DATA / "sessions.csv.gz", dtype={"available_at": "Int64", "estimated_end": "Int64"})
    inventory = pd.read_csv(main.DATA / "participant_inventory.csv").set_index("uuid")
    source = main.read(main.LOCAL / "selection.json")
    old = main.read(HISTORY / "manifest.json")
    require(main.environment() == source["environment"]
            and all(source["environment"][k] == v for k, v in old["software"].items())
            and source["environment"]["python"] == old["python"]
            and source["features"] == data.FEATURES == old["features"]
            and source["dataset_sha256"] == sha256_file(main.DATA / "manifest.json")
            and source["memberships_sha256"] == sha256_file(main.DATA / "fold_memberships.json")
            and sha256_file(main.LOCAL / "selection.json") ==
            main.read(main.LOCAL / "selection_receipt.json")["sha256"], "Main selection provenance differs")
    settings = {}
    for f in source["folds"]:
        chosen = f["base_candidates"][f["base_winner"]]
        require(chosen["overrides"] == {"max_depth": 5, "n_estimators": 150}
                and chosen["params"] == full.XGBoostModel(features=full.V1_FEATURES, **chosen["overrides"]).params,
                "Recorded main XGBoost overrides differ")
        settings[f["fold"]] = chosen["overrides"]
    subjects = {}
    grouped = [x.groupby("uuid", sort=False) for x in (windows, sessions, keys)]
    audit_bands = {}
    for uid in sorted(roster):
        w, ss = (group.get_group(uid) for group in grouped[:2])
        local = grouped[2].get_group(uid) if uid in grouped[2].groups else keys.iloc[:0]
        archive = adapter.personalization_archive(w, ss, int(inventory.loc[uid, "raw_last_reliable_ms"]))
        bands, reason = adapter.personalization_bands(w, ss, policy="certified", calendar_policy="carry")
        history, test = ({}, w.iloc[:0]) if bands is None else bands
        actual = {"archive": archive, "test": test, **{f"history_{n}": h for n, h in history.items()}}
        require(set(local.band) <= set(actual), "unexpected band name")
        audits = {}
        normalized = {}
        for name, frame in actual.items():
            expected = local.loc[local.band.eq(name)]
            if frame.empty:
                require(expected.empty, f"Unexpected rows: {uid}/{name}")
            else:
                compare_band_keys(frame, expected)
            # Compatibility key only. Physical timestamps drive all cuts and
            # dates come from the causal calendar, never from this alias.
            normalized[name] = frame.assign(w_start_s=frame.w_start_ms // 1000,
                                            y_next_any=frame.y_cert_any,
                                            band_start_s=frame.get("band_start_ms", frame.w_start_ms) // 1000,
                                            information_cutoff_s=frame.get("band_finish_ms", frame.w_start_ms) // 1000,
                                            band=name)
            audits[name] = frame.reindex(columns=BAND_COLUMNS + ["target_end_ms", "evidence_any_ms"])
        audit_bands[uid] = actual
        subjects[uid] = data.Participant(normalized["archive"], {n: normalized[f"history_{n}"] for n in history},
                                         normalized["test"], {}, audits, reason)
    sources = {"causal_band_subset": True,
               "fixed_xgboost": full.XGBoostModel(features=full.V1_FEATURES).params,
               **{str(p): sha256_file(p) for p in (PROTOCOL, main.DATA / "manifest.json",
                   main.DATA / "personalization_rows.csv.gz", main.LOCAL / "selection.json",
                   HISTORY / "manifest.json", Path(__file__), Path(adapter.__file__), Path(causal.__file__))}}
    exp = data.ExperimentData(subjects, {f["fold"]: {k: f[k] for k in data.ROLES} for f in folds},
                              settings, sources, {})
    census = jobs.cohort_report(exp)
    people = [p for p in subjects.values() if p.reason is None]
    common = [p for p in people if all(data.model_availability(p.history[n])[0] is None for n in data.HISTORIES)]
    require((len(people), sum(len(p.test) for p in people),
             sum(p.test.prediction_local_day.nunique() for p in people), len(common),
             sum(len(p.test) for p in common), sum(p.test.prediction_local_day.nunique() for p in common))
            == (162, 48998, 1134, 122, 37132, 854), "Unexpected causal cohorts")
    for n, count, personal, weighted in zip(data.HISTORIES, (5786, 19980, 48677, 99447),
                                             (122, 156, 161, 162), (159, 162, 162, 162)):
        summary = census["histories"][str(n)]
        require((summary["rows"], summary["personal"]["available"], summary["weighted"]["available"])
                == (count, personal, weighted), "Unexpected history census")
    contributors = {}
    for f, n, count in zip((1, 2, 3), (170, 168, 168), (177576, 175736, 175600)):
        pool = exp.general_pool(f)
        present = set(pool.uuid)
        require(len(present) == n and len(pool) == count and pool.y_next_any.nunique() == 2
                and present <= set(exp.memberships[f]["training"]), "Unexpected general archive")
        contributors[str(f)] = {"present": n, "rows": count,
                                "missing": sorted(set(exp.memberships[f]["training"]) - present)}
    census["general_archives"] = contributors
    return exp, census, audit_bands


def run(phase, workers, protected):
    began = perf_counter()
    exp, cohort, audit_bands = load()
    schedule = full.schedule_for(exp, "validation")
    snapshot = main.read(protected)
    path = WORK / "raw_audit.json"
    # Lock and immutable configuration cover validation, outer work and reporting.
    audit = {"coverage": cohort, "protected_files": snapshot}
    config = full.configuration(exp, audit, schedule)
    config.update(mode="causal_final", target="y_cert_any", source_protocol="physical_milliseconds")
    config["producer"][str(Path(__file__))] = sha256_file(Path(__file__))
    with jobs.exclusive_run(WORK):
        fingerprint = jobs.open_manifest(WORK, config)
        if path.exists():
            evidence = main.read(path)
            data.require(evidence["manifest_sha256"] == fingerprint and evidence["participants"] == 330,
                         "Raw replay audit belongs to another run")
        else:
            for name in (str(main.DATA / "manifest.json"), str(main.LOCAL / "selection.json"),
                         str(HISTORY / "manifest.json")):
                data.require(snapshot.get(name) == sha256_file(name), "protected source changed before fit")
            info = pd.read_csv(data.RAW / "pinfo.csv").set_index("uuid")
            tasks = [(uid, info.loc[uid], bands) for uid, bands in audit_bands.items()]
            with ProcessPoolExecutor(max_workers=workers) as executor:
                counts = []
                for i, value in enumerate(executor.map(raw_check, tasks), 1):
                    counts.append(value)
                    if i % 50 == 0:
                        print(f"Raw band replay {i}/330", flush=True)
            data.require(sum(counts) == 557307, "Raw replay did not cover all recorded band rows")
            jobs.write_json(path, {"manifest_sha256": fingerprint, "participants": len(counts), "rows": sum(counts)})
        del audit_bands
        full.prepare_audit(exp, WORK)
        source_check = WORK / "preflight.json"
        if not source_check.exists():
            jobs.write_json(source_check, {"manifest_sha256": fingerprint, "source_audit_seconds": perf_counter() - began,
                                           "workers": workers, "coverage": cohort})
        inner = sum(map(len, schedule.values()))
        outer_jobs = sum(len(list(jobs.fit_schedule(f, exp.eligible(f, "test"), (0.01,)))) for f in exp.memberships)
        print(f"Frozen workload: {inner} validation (including 3 General), {outer_jobs} outer", flush=True)
        if phase == "preflight":
            return
        selection = WORK / "validation/selection.json"
        if phase in {"full", "validate"} and not selection.with_name("selection.sha256.json").exists():
            data.require(not (WORK / "outer").exists(), "Cannot fit validation after outer evaluation")
            full.validate(exp, schedule, WORK, MODELS, fingerprint, workers)
        freeze, policies, selection_hash = full.frozen_policy(selection, fingerprint, config)
        if phase in {"full", "outer"} and not (WORK / "outer/complete.json").exists():
            full.outer(exp, freeze, policies, WORK, MODELS, fingerprint, selection_hash, workers)
        if phase in {"full", "report"}:
            from .personalization_report import publish
            from .causal_personalization_report import supplement
            publish(exp, freeze, policies, selection_hash, WORK, MODELS, REPORT, full.BOOTSTRAP)
            supplement(exp, snapshot)


def cli():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("preflight", "validate", "outer", "report", "full"))
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--protected", type=Path, required=True)
    args = parser.parse_args()
    run(args.phase, args.workers, args.protected)


if __name__ == "__main__":
    cli()
