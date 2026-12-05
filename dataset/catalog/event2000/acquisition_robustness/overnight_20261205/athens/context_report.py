"""Recount stage and event-type exposure and fixed-model detections from hash-bound clocks."""
import argparse
from collections import Counter
import json
from pathlib import Path
import numpy as np
from prepare_pairs import digest,put
from score_pairs import module

def read(p):return json.loads(p.read_bytes())
def raw_mask(folder,starts):
    proof=read(folder/"native_validation.json"); raw=folder/"signal_samples32.npy";v=folder/"signal_valid32.npy"
    for p in (raw,v):assert digest(p)==proof["derived_payload_sha256"][p.name]
    x=np.load(raw,allow_pickle=False,mmap_mode="r");valid=np.load(v,allow_pickle=False,mmap_mode="r")
    sec=(valid & np.isfinite(x)).reshape(4,-1,32).all(axis=(0,2))
    bad=np.r_[0,np.cumsum(~sec)]
    return bad[starts+80]==bad[starts]

def main():
    p=argparse.ArgumentParser()
    for k in ["base","roster","context","prepared","scored","gate","pair-runtime","frozen-runtime","output"]:p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    native=read(a.context/"native_summary.json");roster=read(a.roster)["records"];assert native["roster_sha256"]==digest(a.roster)
    sources={r["record_id"]:r for r in native["records"]}; gates={r["record_id"]:r for r in read(a.gate)["records"]}
    lib=module(a.pair_runtime);mod=lib.runtime(a.frozen_runtime)
    names=("all_native","pressure","thermal","common","pressure_only","thermal_only","neither","scored")
    cnt={k:np.zeros((5,6),dtype=np.int64) for k in names}
    hits={k:np.zeros((5,6),dtype=np.int64) for k in ["pressure","thermal"]}
    unknown_counts=Counter();part={i:[] for i in range(5)}
    qc=sorted((a.base/"qc").glob("PSG_AUDIO*"))
    def count(st,su,mask):return np.bincount(st[mask].astype("i8")*6+su[mask],minlength=30).reshape(5,6)
    for r in roster:
        rid=r["record_id"]; src=sources[rid]
        if src["status"]!="VERIFIED":unknown_counts["native_not_verified"]+=1;continue
        labelpack=a.context/"private"/(rid+".npz");assert digest(labelpack)==src["private_clock_labels_sha256"]
        with np.load(labelpack,allow_pickle=False) as z:
            st=z["stage"];su=z["support"];yy=z["y"];starts=z["starts"]
        allmask=np.ones(len(yy),bool); table=count(st,su,allmask)
        assert np.array_equal(table,src["stage_by_subtype_before_quality"]);cnt["all_native"]+=table
        prep=a.prepared/"receipts"/(rid+".json")
        if not prep.is_file():unknown_counts["pair_not_prepared"]+=1;continue
        prep=read(prep)
        if "pair" not in prep:unknown_counts["pair_without_both_native_views"]+=1;continue
        proof=prep["pair"];fp=a.prepared/"inputs"/(rid+".npz")
        if proof["counts"]["common"]["known_windows"]:
            assert digest(fp)==proof["input_npz_sha256"]
            with np.load(fp,allow_pickle=False) as z:
                assert np.array_equal(z["targets"],yy) and np.array_equal(z["geometric_starts"],starts)
                pm=z["pressure_valid"];tm=z["thermal_valid"]
        else:
            edge=a.prepared/"edge"/rid
            if (edge/"Pressure/native_validation.json").exists():pp=edge/"Pressure";tt=edge/"Thermistor"
            else:
                tt=a.prepared/"thermal"/rid
                pp=next(d/rid for d in qc if (d/rid/"native_validation.json").is_file()
                         and read(d/rid/"native_validation.json").get("flow_modality")=="Pressure"
                         and read(d/rid/"native_validation.json").get("derived_payload_sha256",{}).get("signal_samples32.npy")==r["native_cache_sha256"])
            pm=raw_mask(pp,starts);tm=raw_mask(tt,starts)
        masks={"pressure":pm,"thermal":tm,"common":pm&tm,"pressure_only":pm&~tm,"thermal_only":tm&~pm,"neither":~pm&~tm}
        for k,mask in masks.items():
            cnt[k]+=count(st,su,mask)
            if k!="neither":
                expect=proof["counts"][k]
                assert expect["valid_windows"]==int(mask.sum()) and expect["known_windows"]==int((mask&(yy>=0)).sum()) and expect["known_positive"]==int((mask&(yy==1)).sum())
        s=a.scored/"receipts"/(rid+".json")
        if not s.is_file():continue
        assert gates[rid]["release_for_frozen_inference"]
        s=read(s);pr=a.scored/"private_predictions"/(rid+".npz");assert digest(pr)==s["private_prediction_package_sha256"]
        known=pm & tm & (yy>=0)
        with np.load(pr,allow_pickle=False) as z:
            assert np.array_equal(starts[known],z["starts"]) and np.array_equal(yy[known],z["y"])
            probs={k:z[k] for k in hits}
        sst=st[known];ssu=su[known];ys=yy[known];cnt["scored"]+=count(st,su,known)
        for k,zz in probs.items():hits[k]+=count(sst,ssu,zz>=mod.THRESHOLD)
        for i in part:
            ix=sst==i
            if ix.any():part[i].append((ys[ix],probs["pressure"][ix],probs["thermal"][ix]))
    stats={}
    for i,runs in part.items():
        if runs:
            y,p,t=map(np.concatenate,zip(*runs));stats[native["stage_order"][i]]={"contributing_nights":len(runs),"pressure":lib.stats(mod,y,p),"thermal":lib.stats(mod,y,t)}
    result={"roster_nights":len(roster),"roster_sha256":digest(a.roster),"context_protocol_sha256":native["protocol_sha256"],
            "stage_order":native["stage_order"],"reference_support_order":native["reference_support_order"],"unresolved":unknown_counts,
            "stage_and_reference_support_counts":{k:v.tolist() for k,v in cnt.items()},
            "positive_model_calls_by_stage_and_reference_support_on_scored":{k:v.tolist() for k,v in hits.items()},
            "pooled_stage_metrics_on_scored_common":stats}
    put(a.output,result);print("Verified exposure",int(cnt["all_native"].sum()),"candidate centers,",int(cnt["scored"].sum()),"scored.",flush=True)
if __name__=="__main__":main()
