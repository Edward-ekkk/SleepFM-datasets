"""Read publisher RML clocks and native masks, and characterize all 270 nights before quality filtering."""
import argparse
from collections import Counter
from decimal import Decimal, ROUND_CEILING
import hashlib
import json
import os
from pathlib import Path
import sys
from xml.etree import ElementTree as ET
import numpy as np
from prepare_pairs import digest,put

SLEEP={"NonREM1":1,"NonREM2":1,"NonREM3":1,"REM":2,"Wake":0,"NotScored":-1,"Unscored":-1,"Unknown":-1}
STAGE=["other_unknown_transition","nrem","rem","wake","sleep_mixed"]
SUPPORT=["known_negative","apnea_only","hypopnea_only","both","adjacent_or_residual","unknown"]
def to_sample(seconds):
    return int((Decimal(str(seconds))*32).to_integral_value(rounding=ROUND_CEILING))
def fetch(r,a,registries,qc):
    from experiment_ready.common import exact_binary_targets, make_targets
    rid=r["record_id"];row=registries[r["batch"]][rid]
    assert row["signal_sha256"]==r["source_signal_sha256"] and row["plan_sha256"]==r["source_plan_sha256"]
    candidates=[]
    for directory in qc:
        f=directory/rid/"native_validation.json"
        if not f.is_file():continue
        proof=json.loads(f.read_bytes())
        if proof.get("flow_modality")!=r["registered_flow"] or proof.get("audit_script_sha256")!=r["native_adapter"]:continue
        if proof["derived_payload_sha256"]["signal_samples32.npy"]!=r["native_cache_sha256"]:continue
        if hashlib.sha256(json.dumps(proof["source_files"],sort_keys=True,separators=(",",":")).encode()).hexdigest()!=r["source_members_sha256"]:continue
        candidates.append((directory/rid,proof))
    if not candidates:raise ValueError("matching registered native cache missing")
    folder,proof=candidates[0]
    for name in ["native_intervals.jsonl","event_masks32.npz"]:
        assert digest(folder/name)==proof["derived_payload_sha256"][name]
    original=[f for f in proof["source_files"] if f["source_path"].lower().endswith(".rml")]
    assert len(original)==1
    source=original[0];rml=a.base/"quarantine/PSG_AUDIO/objects"/(source["official_md5"]+".rml");payload=rml.read_bytes()
    assert len(payload)==source["bytes"] and hashlib.sha256(payload).hexdigest()==source["sha256"] and hashlib.md5(payload).hexdigest()==source["official_md5"]
    doc=ET.fromstring(payload); ns={"n":doc.tag.split("}")[0][1:]}
    total=proof["duration_seconds"]; stages=np.full(total*32,-1,np.int8)
    parent=doc.findall(".//n:UserStaging/n:NeuroAdultAASMStaging",ns);assert len(parent)==1
    epochs=[(to_sample(e.get("Start")),e.get("Type")) for e in parent[0].findall("n:Stage",ns)]
    assert epochs and all(0<=b<total*32 and s in SLEEP for b,s in epochs) and all(e[0]<f[0] for e,f in zip(epochs,epochs[1:]))
    for i,(b,s) in enumerate(epochs):
        end=epochs[i+1][0] if i+1<len(epochs) else total*32
        stages[b:end]=SLEEP[s]
    starts=np.arange(900,total-900-80+1,10,dtype="i8")
    indices=(starts[:,None]+40)*32+np.arange(320)
    inside=stages[indices];stage=np.zeros(len(starts),"i1")
    stage[(inside>0).all(1)]=4;stage[(inside==0).all(1)]=3;stage[(inside==2).all(1)]=2;stage[(inside==1).all(1)]=1
    # Preserve time bounds in the adapter's original projected raster, including unknown intervals.
    with np.load(folder/"event_masks32.npz",allow_pickle=False) as m:
        pos=m["positive"];known=m["known"]
    y=make_targets(starts,pos,known.reshape(-1,32).all(1),np.full(total,-1,np.int8),precise_unknown_samples=~known)["respiratory_target"]
    apnea=np.zeros_like(pos);hypo=np.zeros_like(pos)
    for ev in map(json.loads,(folder/"native_intervals.jsonl").read_bytes().splitlines()):
        if not ev["positive"]:continue
        kind=ev["native_type"].lower()
        arr=hypo if "hypopnea" in kind else apnea
        assert "hypopnea" in kind or "apnea" in kind
        arr[ev["start_sample32"]:ev["end_sample32"]]=1
    assert np.array_equal(apnea|hypo,pos)
    ap=exact_binary_targets(apnea,starts).astype(bool);hy=exact_binary_targets(hypo,starts).astype(bool)
    support=np.zeros(len(y),"i1");support[y<0]=5;support[y==1]=4
    support[(y==1)&ap&~hy]=1;support[(y==1)&~ap&hy]=2;support[(y==1)&ap&hy]=3
    assert not ((y==0)&(ap|hy)).any()
    # Reproduce unaltered known/unknown respiratory targets at exact registered model starts.
    fp=a.base/"staging/dataset"/row["plan_path"];assert digest(fp)==r["source_plan_sha256"]
    with np.load(fp,allow_pickle=False) as plan:
        base_starts=plan["input_starts_seconds"];base_y=plan["v0_respiratory_target"];idx=np.searchsorted(starts,base_starts)
        assert np.array_equal(starts[idx],base_starts) and np.array_equal(y[idx],base_y)
    target=a.output/"private"/(rid+".npz")
    with target.with_suffix(".partial").open("wb") as out:np.savez_compressed(out,starts=starts,y=y,stage=stage,support=support)
    os.replace(target.with_suffix(".partial"),target)
    mix=np.bincount(stage.astype("i8")*6+support,minlength=30).reshape(5,6)
    return {"status":"VERIFIED","record_id":rid,"nominal_windows":len(starts),"known_windows":int(np.sum(y>=0)),
            "known_positive":int(np.sum(y==1)),"source_rml_sha256":source["sha256"],"private_clock_labels_sha256":digest(target),
            "stage_by_subtype_before_quality":mix.tolist()}
def main():
    p=argparse.ArgumentParser()
    for key in ["base","roster","protocol","output"]:p.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args();assert "context_protocol" in a.protocol.name
    sys.path.insert(0,str(a.base/"reference_code/dataset"))
    (a.output/"private").mkdir(parents=True,exist_ok=True)
    rows=json.loads(a.roster.read_bytes())["records"]; qc=sorted((a.base/"qc").glob("PSG_AUDIO*"))
    regs={batch:{v["record_id"]:v for v in map(json.loads,(a.base/"staging/dataset/experiment_ready"/batch/"registry.jsonl").read_bytes().splitlines())} for batch in {r["batch"] for r in rows}}
    out=[]
    for r in rows:
        try:v=fetch(r,a,regs,qc)
        except Exception as e:v={"status":"HOLD","record_id":r["record_id"],"reason":repr(e)}
        out.append(v)
        if len(out)%25==0:print("native clocks",len(out),Counter(r["status"] for r in out),flush=True)
    put(a.output/"native_summary.json",{"roster_sha256":digest(a.roster),"protocol_sha256":digest(a.protocol),
            "stage_order":STAGE,"reference_support_order":SUPPORT,"records":out,"status_counts":Counter(r["status"] for r in out)})
if __name__=="__main__":main()
