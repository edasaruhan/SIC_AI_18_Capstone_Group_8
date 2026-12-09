"""Report fixed-roster and physical historical comparisons for causal personalization."""

from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd

from . import causal_personalization as run
from . import personalization_data as data
from . import personalization_experiment as jobs
from . import personalization_metrics as metrics
from . import personalization_report as report
from .dataset_v1 import sha256_file
from .personalization_full import BOOTSTRAP

HISTORICAL = Path("reports/paper_experiments/personalization_v1/full-20261206/results.json")
KEYS = ["fold", "uuid", "w_start_ms", "target_start_ms", "target_end_ms"]


def get_predictions(root):
    complete = data.read_json(root / "outer/complete.json")
    frames = []
    for name, digest in complete["prediction_files"].items():
        path = root / "outer" / name
        data.require(sha256_file(path) == digest, "Outer prediction hash differs")
        frames.append(report.read_scores(path))
    return pd.concat(frames, ignore_index=True)


def common_ids(predictions, arm):
    coverage = predictions.loc[predictions.arm.eq(arm)].groupby("uuid").days.nunique()
    return set(coverage.index[coverage.eq(len(data.HISTORIES))])


def band_alignment(exp, offsets, included):
    old = pd.read_csv(run.HISTORY / "timing/rows.csv.gz", usecols=[
        "uuid", "band", "reason", "w_start_s", "band_start_s", "information_cutoff_s"])
    old = old.loc[old.uuid.isin(included) & old.reason.eq("kept") & ~old.band.eq("archive")].copy()
    for name in ("w_start_s", "band_start_s", "information_cutoff_s"):
        old[name] = ((old[name] - old.uuid.map(offsets)) * 1000).astype("int64")
    groups = old.groupby(["uuid", "band"])
    rows = []
    for name in ("test", *(f"history_{n}" for n in data.HISTORIES)):
        same_start = same_finish = same_interval = same_keys = intersection = 0
        for uid in sorted(included):
            sub = exp.participants[uid]
            newer = sub.test if name == "test" else sub.history[int(name.split("_")[1])]
            if (uid, name) not in groups.groups or newer.empty:
                # Empty histories have no observed row-level boundary evidence.
                continue
            prior = groups.get_group((uid, name))
            start = prior.band_start_s.iloc[0] == newer.band_start_ms.iloc[0]
            finish = prior.information_cutoff_s.iloc[0] == newer.band_finish_ms.iloc[0]
            same_start += int(start)
            same_finish += int(finish)
            same_interval += int(start and finish)
            before, after = set(prior.w_start_s), set(newer.w_start_ms)
            intersection += len(before & after)
            same_keys += int(before == after)
        rows.append(dict(band=name, compared_people=len(included), aligned_start=same_start,
                         aligned_finish=same_finish, aligned_interval=same_interval,
                         identical_nonempty_row_keys=same_keys, intersecting_rows=intersection))
    return rows


def historical_comparison(exp, current, new_results):
    old = get_predictions(run.HISTORY)
    old_results = data.read_json(HISTORICAL)
    data.require(old_results["fingerprints"]["outer"] == sha256_file(run.HISTORY / "outer/manifest.json")
                 and old_results["fingerprints"]["selection"] == sha256_file(run.HISTORY / "validation/selection.json"),
                 "Historical report provenance differs")
    old_common, new_common = (common_ids(f, "personal") for f in (old, current))
    historical_common = old.loc[old.uuid.isin(old_common)]
    _, measured = metrics.summarize_predictions(historical_common)
    data.require(len(old_common) == 124 and len(new_common) == 122, "Unexpected natural common cohorts")
    references = []
    for before, after in zip(sorted(measured, key=lambda r: (r["days"], r["arm"])),
                             sorted(old_results["three_arm_common_summary"], key=lambda r: (r["days"], r["arm"])),
                             strict=True):
        data.require((before["days"], before["arm"]) == (after["days"], after["arm"]), "Historical summary misaligned")
        report.compare_numbers(before["participant_macro"], after["participant_macro"])
    primary_name = "14:weighted-general:ap"
    old_primary = old_results["three_arm_common_contrasts"][primary_name]
    report.check_primary(historical_common, old_primary, BOOTSTRAP)
    for edition, source in (("historical", old_results), ("causal_final", new_results)):
        for item in source["three_arm_common_summary"]:
            references.append(dict(edition=edition, days=item["days"], arm=item["arm"],
                                   participants=item["participants"], **item["participant_macro"]))
    offsets = (pd.read_csv(data.RAW / "pinfo.csv").set_index("uuid").timezone.fillna(1) + 1) * 3600
    old["w_start_ms"] = ((old.w_start_s - old.uuid.map(offsets)) * 1000).astype("int64")
    old["target_start_ms"] = old.w_start_ms + 1800000
    old["target_end_ms"] = old.w_start_ms + 3600000
    overlapping = set(old.uuid) & set(current.uuid)
    both = old_common & new_common
    audit = {}
    for name, roster in (("time_eligible", overlapping), ("four_histories_three_arms", both)):
        a = old.loc[old.uuid.isin(roster), KEYS].drop_duplicates()
        b = current.loc[current.uuid.isin(roster), KEYS].drop_duplicates()
        m = a.merge(b, on=KEYS, validate="one_to_one")
        counts = pd.concat([s.groupby("uuid").size() for s in (a, b, m)], axis=1).fillna(0)
        data.require(len(counts) == len(roster), "Physical match count disagrees")
        audit[name] = {"people": len(roster), "old_physical_windows": len(a), "new_physical_windows": len(b),
                       "intersection": len(m), "people_with_common_windows": int(counts.iloc[:, 2].gt(0).sum()),
                       "identical_weeks": int(counts.eq(counts.iloc[:, 2], axis=0).all(axis=1).sum()),
                       "bands": band_alignment(exp, offsets, roster)}
    match_keys = KEYS + ["days", "arm"]
    b = current.loc[current.uuid.isin(both), match_keys + ["y", "score", "prediction", "prediction_local_day"]]
    a = old.loc[old.uuid.isin(both), match_keys + ["y", "score", "prediction"]]
    paired = b.merge(a, on=match_keys, suffixes=("_new", "_old"), validate="one_to_one")
    pairs = []
    for (n, arm), group in paired.groupby(["days", "arm"]):
        differences = []
        for (_, _), person in group.groupby(["fold", "uuid"]):
            observed = {}
            for side in ("old", "new"):
                names = {f"{k}_{side}": k for k in ("y", "score", "prediction")}
                observed[side] = metrics.metrics(person[["uuid", "prediction_local_day", *names]].rename(columns=names))
            differences.append({k: (observed["new"][k] - observed["old"][k]
                                    if observed["new"][k] is not None and observed["old"][k] is not None else np.nan)
                                for k in metrics.METRICS})
        frame = pd.DataFrame(differences)
        pairs.append(dict(days=int(n), arm=arm, people=group.uuid.nunique(), physical_windows=len(group),
                          identical_targets=int(group.y_new.eq(group.y_old).sum()),
                          **{f"defined_{k}": int(frame[k].count()) for k in metrics.METRICS},
                          **{f"new_minus_old_{k}": float(v) if pd.notna(v) else None
                             for k, v in frame.mean().items()}))
    return references, pairs, audit, old_primary


def supplement(exp, snapshot):
    began = perf_counter()
    current = get_predictions(run.WORK)
    path = run.REPORT / "results.json"
    result = data.read_json(path)
    weighted = common_ids(current, "weighted")
    same = current.loc[current.uuid.isin(weighted) & current.arm.isin(("general", "weighted"))]
    people, summary = metrics.summarize_predictions(same)
    report.verify_scope(same, summary)
    contrast = {f"{n}:weighted-general:{k}": (k, [(n, "weighted", 1), (n, "general", -1)])
                for n in data.HISTORIES for k in metrics.METRICS}
    repeated = metrics.paired_intervals(people, contrast)
    rows = report.aggregate_rows("C_fixed_four_history_pair", summary, people)
    jobs.write_atomic(run.REPORT / "fixed_general_weighted_curve.csv",
                      lambda p: pd.DataFrame(rows).to_csv(p, index=False))
    individual = pd.read_csv(run.WORK / "verification/participant_metrics.csv")
    joins = ["fold", "uuid", "days"]
    paired_rows = []
    for arm, reference in (("weighted", "general"), ("personal", "general"), ("weighted", "personal")):
        left = individual.loc[individual.arm.eq(arm), joins + list(metrics.METRICS)]
        right = individual.loc[individual.arm.eq(reference), joins + list(metrics.METRICS)]
        paired = left.merge(right, on=joins, validate="one_to_one", suffixes=("_left", "_right"))
        summary_rows = paired[joins].copy().assign(comparison=f"{arm}-{reference}")
        for metric in metrics.METRICS:
            summary_rows[metric] = paired[f"{metric}_left"] - paired[f"{metric}_right"]
        paired_rows.append(summary_rows)
    jobs.write_atomic(run.WORK / "verification/paired_participant_differences.csv",
                      lambda p: pd.concat(paired_rows, ignore_index=True).to_csv(p, index=False))
    common = current.loc[current.uuid.isin(common_ids(current, "personal"))]
    p14 = common.loc[common.days.eq(14) & common.arm.isin(("general", "weighted"))]
    p, _ = metrics.summarize_predictions(p14)
    p = p.pivot(index=["fold", "uuid"], columns="arm", values="ap")
    diff = p.weighted - p.general
    folded = {str(f): {"n": int(x.count()), "difference": float(x.mean())}
              for f, x in diff.groupby(level="fold")}
    refs, paired, alignment, old_primary = historical_comparison(exp, current, result)
    jobs.write_atomic(run.REPORT / "historical_natural_comparison.csv",
                      lambda p: pd.DataFrame(refs).to_csv(p, index=False))
    jobs.write_atomic(run.REPORT / "historical_physical_comparison.csv",
                      lambda p: pd.DataFrame(paired).to_csv(p, index=False))
    protected = [path for path, stored in snapshot.items() if sha256_file(path) != stored]
    data.require(not protected, f"Protected artefacts changed: {protected[:5]}")
    archives = result["coverage_audit"]["general_archives"]
    jobs.write_json(run.WORK / "verification/general_archive_membership.json", archives)
    for entry in archives.values():
        entry["missing_members"] = len(entry.pop("missing"))
    result.update(primary_fold_differences=folded,
                  fixed_general_weighted={"people": len(weighted), "summary": summary, "contrasts": repeated},
                  historical={"primary": old_primary, "physical_alignment": alignment,
                              "full_precision_reference_verified": True},
                  causal_raw_replay=data.read_json(run.WORK / "raw_audit.json"),
                  protected_files=len(snapshot), supplemental_seconds=perf_counter() - began)
    jobs.write_json(path, result)
    outputs = {}
    for group, root in (("local", run.WORK), ("models", run.MODELS), ("report", run.REPORT)):
        outputs[group] = {str(p.relative_to(root)): sha256_file(p) for p in sorted(root.rglob("*"))
                          if p.is_file() and p.name not in {".lock", "output_manifest.json"}}
    manifest = run.WORK / "output_manifest.json"
    jobs.write_json(manifest, {"run": run.NAME, **outputs,
                              "report_code": {str(p): sha256_file(p) for p in (Path(__file__), Path(report.__file__))}})
    jobs.write_json(run.REPORT / "output_manifest.json", {"run": run.NAME,
                     "local_manifest_sha256": sha256_file(manifest), "report": outputs["report"],
                     "verified_file_counts": {key: len(value) for key, value in outputs.items()}})
