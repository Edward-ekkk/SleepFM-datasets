"""Independently verify private per-window outputs and publish only record-level aggregates and checksums."""
from collections import Counter
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from evaluate_views import MODES, ROSTER, PROTOCOL, load, logical, require, sha


def frame(episodes):
    totals=Counter()
    for e in episodes:
        s,x,o=e
        totals.update({"nights":1,"geometric":s["geometric_centers"],"known_geometric":s["known_geometric_centers"],
                       "marked_positive_including_unknown":s["marked_positive_geometric_including_unknown"],
                       "known_positive":s["known_positive_geometric"],"able_to_output_known_positive":x["strict_known_positive"],
                       "known_positive_no_output":x["known_positive_no_valid_context"],"strict_known_windows":x["strict_known_windows"],
                       "zero_output_nights":int(not x["strict_known_windows"]),"zero_known_positive_nights":int(not s["known_positive_geometric"]),
                       "zero_output_positive_nights":int(not x["strict_known_positive"]),
                       "constant_flow_eligible":x["exact_constant_flow_on_known_contexts"],
                       "constant_flow_eligible_positive":x["known_positive_on_constant_flow"]})
        if o is not None:
            totals.update({"scored_or_released_empty":1,"detected":o["metrics"]["tp"],"on_output_false_negative":o["metrics"]["fn"],
                           "correct_negative":o["metrics"]["tn"],"false_positive":o["metrics"]["fp"],
                           "constant_flow_detected":o["constant_flow_metrics"]["tp"],
                           "constant_flow_false_positive":o["constant_flow_metrics"]["fp"]})
    out=dict(totals)
    out["source_person_keys"]=len({s["person_group_id"] for s,x,o in episodes})
    def div(n,d):
        return n/d if d else None
    out["positive_coverage"]=div(totals["able_to_output_known_positive"],totals["known_positive"])
    if episodes and totals["scored_or_released_empty"]==len(episodes):
        require(totals["known_positive"]==totals["known_positive_no_output"]+totals["detected"]+totals["on_output_false_negative"],"positive partition")
        out["conditional_recall"]=div(totals["detected"],totals["able_to_output_known_positive"])
        out["conditional_precision"]=div(totals["detected"],totals["detected"]+totals["false_positive"])
        out["conditional_positive_f1"]=div(2*totals["detected"],2*totals["detected"]+totals["on_output_false_negative"]+totals["false_positive"])
        out["detected_over_all_known_positive"]=div(totals["detected"],totals["known_positive"])
    return out


def check_private(root, mode, s, x, o):
    rd=root/"private"/s["record_id"]
    p=rd/(mode+".plan.npz")
    require(sha(p)==x["view_plan_sha256"],"retained plan")
    with np.load(p,allow_pickle=False) as z:
        valid,starts,y,constant=z["valid"],z["eligible_starts"],z["eligible_targets"],z["constant"]
    with np.load(rd/"labels.npz",allow_pickle=False) as z:
        original,full=z["starts"],z["targets"]
    keep=valid&(full>=0)
    require(np.array_equal(starts,original[keep]) and np.array_equal(y,full[keep]) and
            int(np.sum((full==1)&~valid))==x["known_positive_no_valid_context"] and
            logical(starts,"<i8")==x["strict_known_starts_sha256"] and int(constant.sum())==x["exact_constant_flow_on_known_contexts"],
            "common original clock, exclusions and eligible target")
    if o is not None:
        file=rd/(mode+".predictions.npz")
        require(sha(file)==o["private_prediction_file_sha256"] and o["view_plan_sha256"]==x["view_plan_sha256"]
                and o["normalized_input_sha256"]==x["normalized_four_channels_float32le_sha256"],"run identity")
        with np.load(file,allow_pickle=False) as z:
            q=z["p"]
            require(np.array_equal(z["y"],y) and np.array_equal(z["starts"],starts) and np.array_equal(z["constant"],constant) and
                    logical(q,"<f4")==o["probability_f32le_sha256"],"predictions target and clock")
        called=(q>=0.519871711730957)
        for mask,source in [(np.ones(len(y),bool),"metrics"),(constant,"constant_flow_metrics"),(~constant,"varying_flow_metrics")]:
            m=o[source]
            require((m["tp"],m["fp"],m["fn"],m["tn"])==(np.sum(called&mask&(y==1)),np.sum(called&mask&(y==0)),
                    np.sum(~called&mask&(y==1)),np.sum(~called&mask&(y==0))),"independent confusion")
    return valid,full


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("root","roster","gate","protocol","output"):
        p.add_argument("--"+key,required=True,type=Path)
    a=p.parse_args()
    require(sha(a.roster)==ROSTER and sha(a.protocol)==PROTOCOL,"study freeze")
    gbytes=a.gate.read_bytes()
    gate=json.loads(gbytes)
    gs={r["record_id"]:r for r in gate["records"]}
    roster=load(a.roster)["records"]
    require(len(gs)==len(roster)==270,"gate scope")
    samples={k:{m:[] for m in MODES} for k in ("all_rebuilt_view_exposure","each_released_assessed","same_nights_both_released_assessed")}
    each_state={m:Counter() for m in MODES}
    paired=Counter()
    evidence=Counter()
    all_scopes=[]
    records=[]
    by_gate=Counter()
    for r in roster:
        rid=r["record_id"]
        dr=a.root/"receipts"/rid
        g=gs[rid]
        by_gate[g["status"]]+=1
        rec={"record_id":rid,"person_group_id":r["person_group_id"],"registered_modality":r["registered_flow"],"training_gate":g["status"],"views":{}}
        scope=None
        if (dr/"scope.json").is_file():
            scope=load(dr/"scope.json")
            require(scope["protocol_sha256"]==PROTOCOL and scope["person_group_id"]==r["person_group_id"] and
                    scope["source_members_sha256"]==r["source_members_sha256"] and
                    sha(a.root/"private"/rid/"labels.npz")==scope["private_labels_sha256"],"record and label identity")
            rec["reference"]={k:scope[k] for k in ("record_seconds","geometric_centers","known_geometric_centers","known_positive_geometric",
                                                   "marked_positive_geometric_including_unknown","targets_int8_sha256","source_members_sha256")}
            all_scopes.append(scope)
        actual={}
        plans={}
        for mode in MODES:
            out=dr/(mode+".exposure.json")
            score=dr/(mode+".score.json")
            if not scope:
                state="REFERENCE_NOT_YET_VERIFIED"
            elif not out.is_file():
                state="NATIVE_VIEW_NOT_YET_VERIFIED"
            else:
                x=load(out)
                require(x["mode"]==mode and x["source_members_sha256"]==r["source_members_sha256"] and
                        x["targets_int8_sha256"]==scope["targets_int8_sha256"],"same verified reference")
                o=None
                if not g["release_for_frozen_inference"]:
                    state="TRAINING_GATE_"+g["status"]
                elif not score.is_file():
                    state="RELEASED_PENDING_INFERENCE"
                else:
                    o=load(score)
                    require(o["checkpoint_sha256"]=="7907cf40748054549bbf998f80537aa9ba7a3eb1058c232768feb3381e1ad8da"
                            and o["threshold"]==0.519871711730957 and o["protocol_sha256"]==PROTOCOL and
                            g["fitted_and_extra_unresolved_waveform_alerts"]==0 and g["fitted_nights_screened"]==6173
                            and g["additional_visits_of_training_people_screened"]==122,"released frozen scoring")
                    state=o["status"]
                plans[mode]=check_private(a.root,mode,scope,x,o)
                triple=(scope,x,o)
                samples["all_rebuilt_view_exposure"][mode].append((scope,x,None))
                if o is not None:
                    samples["each_released_assessed"][mode].append(triple)
                    actual[mode]=triple
                rec["views"][mode]={"exposure":x,"outcome":o}
            each_state[mode][state]+=1
            rec["views"].setdefault(mode,{})["state"]=state
        if len(plans)==2:
            p,y=plans["Pressure"]; t,y2=plans["Thermistor"]
            require(np.array_equal(y,y2),"equal original geometric labels")
            xp,xt=[rec["views"][k]["exposure"] for k in MODES]
            if "physical_companion_segment_fingerprints_sha256" in xp and "physical_companion_segment_fingerprints_sha256" in xt:
                require(xp["physical_companion_segment_fingerprints_sha256"]==xt["physical_companion_segment_fingerprints_sha256"],"same three physical companions")
                evidence["both_physical_companion_headers_identical"]+=1
                require(xp["per_channel_normalized_sha256"][1]==xt["per_channel_normalized_sha256"][1],"SpO2 native normalization")
                for idx,name in ((2,"Thor"),(3,"Abdo")):
                    evidence[name+"_normalized_differs"]+=int(xp["per_channel_normalized_sha256"][idx]!=xt["per_channel_normalized_sha256"][idx])
            common=(p&t)&(y>=0)
            rec["both_views_common_known"]=int(common.sum())
            rec["both_views_common_positive"]=int(np.sum(common & (y==1)))
        if len(actual)==2:
            for mode in MODES:
                samples["same_nights_both_released_assessed"][mode].append(actual[mode])
            p,y=plans["Pressure"];t,_=plans["Thermistor"];known=y>=0
            status=("shared_known" if np.any(p&t&known) else "separate_nonoverlapping_known" if np.any(p&known) and np.any(t&known)
                    else "only_pressure_known" if np.any(p&known) else "only_thermal_known" if np.any(t&known) else "neither_known")
            paired[status]+=1
        records.append(rec)
    sessions={k:{m:frame(v) for m,v in groups.items()} for k,groups in samples.items()}
    out={"status":"ALL_SOURCES_REVIEWED" if len(all_scopes)==270 else "PARTIAL_SOURCE_REVIEW",
         "protocol_sha256":PROTOCOL,"roster_sha256":ROSTER,"gate_snapshot_sha256":hashlib.sha256(gbytes).hexdigest(),
         "roster_nights":len(roster),"roster_person_keys":len({r["person_group_id"] for r in roster}),"gate_states":by_gate,
         "reference_verified_nights":len(all_scopes),"known_positive_across_all_verified_references":sum(s["known_positive_geometric"] for s in all_scopes),
         "verified_reference_geometric_centers":sum(s["geometric_centers"] for s in all_scopes),
         "view_states":each_state,"same_released_nights_availability":paired,"native_companion_verification":evidence,
         "populations":sessions,"records":records}
    a.output.write_bytes((json.dumps(out,indent=2,allow_nan=False)+"\n").encode())
    print(json.dumps({"reference_verified":len(all_scopes),"states":each_state,"same_released":sessions["same_nights_both_released_assessed"]}))


if __name__=="__main__":
    main()
