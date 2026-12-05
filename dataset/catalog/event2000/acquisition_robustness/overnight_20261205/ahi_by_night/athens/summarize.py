"""Cross-check per-night source reconstructions and aggregate paired observations."""
from collections import Counter
from pathlib import Path
import argparse
import hashlib
import json

import numpy as np
from run_athens import MODES, SLEEP, UNKNOWN, grade, load, write


def dist(values):
    if not values:
        return None
    low, mid, high = np.percentile(values, [25,50,75])
    return dict(q1=float(low), median=float(mid), q3=float(high))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--base",type=Path,default=Path("/mnt/data2/home_yimiao_store/sleep_public_event2000_20261130"))
    p.add_argument("--require-complete",action="store_true")
    a = p.parse_args()
    base = a.base
    work = base/"ahi_external_20261205/athens"
    roster = load(base/"overnight_20261205_0420/athens/roster.json")
    proof = {}
    for r in roster["records"]:
        batch = r["batch"]
        if batch not in proof:
            f = base/"staging/dataset/experiment_ready"/batch/"native_source_validation.jsonl"
            proof[batch] = {n["record_id"]:n for n in map(json.loads,f.read_bytes().splitlines())}
    cases = []
    qc = Counter()
    gaps = Counter()
    tag_names = set()
    for r in roster["records"]:
        rid = r["record_id"]
        fn = work/"refs"/(rid+".json")
        if not fn.exists():
            qc["absent_reference_file"] += 1
            continue
        ref = load(fn)
        if "error" in ref:
            qc["source_error_"+ref["exception"]] += 1
            continue
        native = proof[r["batch"]][rid]
        counts = Counter(ref["event_counts"])
        # Independently derived native source event count from the EDF/RML admission audit.
        if counts["manual"] != native["native_positive_events"]:
            qc["disagree_with_native_count"] += 1
        assert counts["manual"] + counts["duplicate"] >= 0
        ref["native_count"] = native["native_positive_events"]
        tag_names.update(ref["automatic_ahi_or_summary_tags"])
        if abs(sum(ref["stage_seconds"].values())-native["duration_seconds"]) > 1e-4:
            qc["stage_clock_mismatch"] += 1
            continue
        if ref["total_sleep_seconds"] <= 0:
            qc["zero_manual_TST"] += 1
            continue
        if counts["manual"] == 0:
            qc["no_manual_events"] += 1
        if ref["manual_ahi"] is None:
            continue
        refgrade = grade(ref["manual_ahi"])
        alt = [grade(ref["sleep_onset_only_ahi"]),grade(ref["including_machine_ahi"])]
        qc["reconstructed_reference_available"] += 1
        for k in ("duplicate","manual_outside_sleep","machine","manual_under_10s"):
            qc[k+"_nights"] += bool(counts[k])
            qc[k+"_events"] += counts[k]
        qc["grade_changed_restrict_to_onset_sleep"] += int(alt[0] != refgrade)
        qc["grade_changed_include_machine"] += int(alt[1] != refgrade)
        qc["explicit_unscored_stage_nights"] += int(any(ref["stage_seconds"].get(k,0)>0 for k in UNKNOWN))
        modes = {}
        for m in MODES:
            path = work/"scores"/(rid+"_"+m+".json")
            if path.exists():
                s = load(path)
                assert s["record_id"] == rid and s["view"] == m
                modes[m] = s
            else:
                gaps["missing_"+m] += 1
        cases.append((refgrade, ref, modes))
    matched = [(g,ref,v) for g,ref,v in cases if all(v.get(m,{}).get("status")=="SUCCESS" for m in MODES)]
    sensor = {}
    for m in MODES:
        available = [v[m] for _,_,v in cases if m in v]
        failures = Counter("+".join(v["failure_reasons"]) for v in available if v["status"]!="SUCCESS")
        denom = [(g, v[m]) for g,_,v in cases if v.get(m,{}).get("status") == "SUCCESS"]
        matrix = np.zeros((4,4),int)
        for g,ref,v in matched:
            matrix[g,v[m]["original_grade"]] += 1
        sensor[m] = dict(scored_views=len(available), failures=failures, successful_with_reference=len(denom),
            correct_on_all_success=sum(g==s["original_grade"] for g,s in denom),paired_correct=int(matrix.trace()),
            paired_accuracy=(float(matrix.trace()/len(matched)) if matched else None), paired_confusion=matrix.tolist(),
            paired_observed_hours=dist([v[m]["observed_seconds"]/3600 for _,_,v in matched]),
            paired_coverage=dist([v[m]["coverage_fraction"] for _,_,v in matched]),
            paired_sleep_hours=dist([v[m]["predicted_sleep_seconds"]/3600 for _,_,v in matched]))
    reference = {**qc, "found_summary_tag_names":sorted(tag_names)}
    summary = dict(roster=len(roster["records"]), reference=reference, missing_score_files=gaps,
        paired_evaluable=len(matched), paired_reference_grade_counts=np.bincount([g for g,_,_ in matched],minlength=4).tolist(),
        paired_agreement=Counter("".join("1" if v[m]["original_grade"]==g else "0" for m in MODES) for g,_,v in matched),
        sensor=sensor, reference_tst_hours=dist([r["total_sleep_seconds"]/3600 for _,r,_ in matched]),
        grade_sensitivity_stable_both=sum(grade(r["sleep_onset_only_ahi"])==g==grade(r["including_machine_ahi"]) for g,r,_ in matched))
    obs4=[(g,v) for g,_,v in matched if min(v[m]["observed_seconds"] for m in MODES)>=4*3600]
    summary["both_observed_at_least_four_hours"] = dict(n=len(obs4),
        correct={m:sum(v[m]["original_grade"]==g for g,v in obs4) for m in MODES})
    summary["model_success_pattern_pressure_thermal"] = Counter("".join("1" if v.get(m,{}).get("status")=="SUCCESS" else "0" for m in MODES) for _,_,v in cases)
    if matched:
        delta = np.array([(v["Pressure"]["original_grade"]==g)-(v["Thermistor"]["original_grade"]==g) for g,_,v in matched])
        rng = np.random.default_rng(30420)
        lower,upper = np.quantile(delta[rng.integers(len(delta),size=(10000,len(delta)))].mean(1), [.025,.975])
        summary["paired_accuracy_pressure_minus_thermistor"] = dict(difference=float(delta.mean()),
             paired_night_bootstrap_95=[float(lower),float(upper)], n_resamples=10000,seed=30420)
    if a.require_complete:
        assert not gaps and len(cases)==270
        write(work/"summary.json", summary)
    print(json.dumps(summary,indent=2,allow_nan=False))


if __name__=="__main__":
    main()
