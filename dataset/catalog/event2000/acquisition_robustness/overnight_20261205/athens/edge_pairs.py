"""Rebuild registered thermal nights and the one discontinuous-clock night in their native frame."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import traceback
import numpy as np
from prepare_pairs import digest,put

def read(p):return json.loads(p.read_bytes())
def sha_rows(rows):return hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def unpack(q):
    m=read(q/"native_validation.json")
    for k,v in m["derived_payload_sha256"].items():assert digest(q/k)==v,k
    return m,np.load(q/"signal_samples32.npy",allow_pickle=False),np.load(q/"signal_valid32.npy",allow_pickle=False)
def pair(a,r):
    from experiment_ready.common import exact_binary_targets,make_targets,strict_starts
    from experiment_ready.additional_v1.build_sources import normalization
    rid=r["record_id"];ds=a.base/"staging/dataset";bt=ds/"experiment_ready"/r["batch"]
    row=next(x for x in map(json.loads,(bt/"registry.jsonl").read_bytes().splitlines()) if x["record_id"]==rid)
    proof=next(x for x in map(json.loads,(bt/"native_source_validation.jsonl").read_bytes().splitlines()) if x["record_id"]==rid)
    assert row["signal_sha256"]==r["source_signal_sha256"] and row["plan_sha256"]==r["source_plan_sha256"] and sha_rows(proof["source_files"])==r["source_members_sha256"]
    files=[a.base/d/"audit_psgaudio_native.py" for d in ("psgaudio_gap_variant_v4","psgaudio_recovery_variant_v5")]
    active=next(p for p in files if digest(p)==r["native_adapter"]==proof["audit_script_sha256"])
    work=a.output/"edge"/rid;work.mkdir(parents=True,exist_ok=True)
    manifest=work/"manifest.jsonl";manifest.write_text("".join(json.dumps({"path":f["source_path"],"official_md5":f["official_md5"],"bytes":f["bytes"]})+"\n" for f in proof["source_files"]))
    for sensor in ("Pressure","Thermistor"):
        cache=work/sensor/"native_validation.json"
        if cache.is_file():
            old=read(cache)
            if old.get("record_id")==rid and old.get("source_files")==proof["source_files"] and old.get("audit_script_sha256")==r["native_adapter"] and old.get("flow_modality")==sensor:
                continue
        cmd=[sys.executable,str(active),"--record",rid,"--root",str(a.base/"quarantine/PSG_AUDIO"),"--manifest",str(manifest),"--output",str(work/sensor),"--reference-code",str(a.base/"reference_code"),"--flow-modality",sensor]
        with (work/(sensor+".log")).open("wb") as log:
            result=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT)
        if result.returncode:raise ValueError(sensor+" raw source verification failed; private native log retained")
    mp,xp,vp=unpack(work/"Pressure");mt,xt,vt=unpack(work/"Thermistor")
    assert mp["segments"]==mt["segments"] and mp["source_files"]==mt["source_files"]==proof["source_files"]
    assert mp["duration_seconds"]==mt["duration_seconds"] and mp["flow_modality"]=="Pressure" and mt["flow_modality"]=="Thermistor"
    total=mp["duration_seconds"];starts=np.arange(900,total-900-80+1,10,dtype=np.int64)
    assert (work/"Pressure/native_intervals.jsonl").read_bytes()==(work/"Thermistor/native_intervals.jsonl").read_bytes()
    with np.load(work/"Pressure/event_masks32.npz",allow_pickle=False) as a1,np.load(work/"Thermistor/event_masks32.npz",allow_pickle=False) as b:
        known=a1["known"];pos=a1["positive"]
        assert np.array_equal(known,b["known"]) and np.array_equal(pos,b["positive"])
    assert np.array_equal(xp[1:],xt[1:],equal_nan=True) and np.array_equal(vp[1:],vt[1:])
    assert all(m["all_official_MD5_and_sizes_pass"] and m["independent_pyedflib_probe_pass"] for m in [mp,mt])
    assert all(s["EDF_RML_absolute_start_equal"] for s in mp["segments"])
    observed=np.zeros(total,dtype=bool)
    for seg in mp["segments"]:
        offset=seg["offset_seconds"];length=seg["duration_seconds"]
        assert int(offset)==offset and int(length)==length and 0<=offset<offset+length<=total
        off=int(offset);end=off+int(length);assert not observed[off:end].any();observed[off:end]=True
    if not observed.all():
        assert mp.get("all_observed_segment_starts_equal_original_RML") and mp["timeline_gaps"]==mt["timeline_gaps"]
        gap=np.repeat(~observed,32)
        assert not vp[:,gap].any() and not vt[:,gap].any() and not known[gap].any()
    else:assert mp["all_segment_clocks_exact_contiguous"] and mt["all_segment_clocks_exact_contiguous"]
    assert digest(work/r["registered_flow"]/"signal_samples32.npy")==row["native_cache_sha256"]==r["native_cache_sha256"]
    y=make_targets(starts,pos,known.reshape(-1,32).all(1),np.full(total,-1,np.int8),precise_unknown_samples=~known)["respiratory_target"]
    marked=exact_binary_targets(pos,starts).astype(bool)
    p,ps,_=normalization(xp,vp);t,ts,_=normalization(xt,vt)
    pm=np.isin(starts,strict_starts(ps,p)[0]);tm=np.isin(starts,strict_starts(ts,t)[0])
    canonical,cs,mask=(p,ps,pm) if r["registered_flow"]=="Pressure" else (t,ts,tm)
    for name in ["signal","plan"]:assert digest(ds/row[name+"_path"])==row[name+"_sha256"]
    with np.load(ds/row["signal_path"],allow_pickle=False) as z:
        assert np.array_equal(canonical,z["x"],equal_nan=True) and np.array_equal(cs,z["signal_valid_1s"])
    with np.load(ds/row["plan_path"],allow_pickle=False) as z:
        assert np.array_equal(z["input_starts_seconds"],starts[mask]) and np.array_equal(z["v0_respiratory_target"],y[mask])
    masks={"pressure":pm,"thermal":tm,"common":pm&tm,"pressure_only":pm&~tm,"thermal_only":tm&~pm}
    counts={k:{"valid_windows":int(v.sum()),"known_windows":int((v&(y>=0)).sum()),"known_positive":int((v&(y==1)).sum())} for k,v in masks.items()}
    obs={"record_id":rid,"source_signal_sha256":row["signal_sha256"],"source_plan_sha256":row["plan_sha256"],"record_seconds":total,
         "geometric_windows":len(starts),"counts":counts,"source_physical_companions_and_masks_identical":True,"full_same_clock_verified":True,
         "all_publisher_input_MD5_verified":True,"registered_flow":r["registered_flow"],"unobserved_seconds_preserved":int((~observed).sum()),
         "model_input_definition":"Each flow retains native robust normalization and quality; both use the same pressure-normalized companions."}
    if counts["common"]["known_windows"]:
        fp=a.output/"inputs"/(rid+".npz")
        with fp.with_suffix(".partial").open("wb") as f:
            np.savez_compressed(f,x_pressure=p,thermal_flow=t[0],geometric_starts=starts,targets=y,source_marked_positive=marked,pressure_valid=pm,thermal_valid=tm,pressure_valid_1s=ps,thermal_valid_1s=ts)
        os.replace(fp.with_suffix(".partial"),fp);obs["input_npz_sha256"]=digest(fp)
    return obs
def main():
    p=argparse.ArgumentParser()
    for k in ["base","output","roster"]:p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();a.base=a.base.resolve();a.output=a.output.resolve()
    sys.path.insert(0,str(a.base/"reference_code/dataset"))
    rows=[r for r in read(a.roster)["records"] if r["registered_flow"]=="Thermistor" or "timeline_gaps" in r["source_reference"]]
    assert len(rows)==5
    for r in rows:
        rid=r["record_id"];rec={"record_id":rid,"batch":r["batch"],"binding":{"roster_sha256":digest(a.roster),"edge_sha256":digest(Path(__file__))}}
        try:
            v=pair(a,r);rec.update(pair=v,status="PAIR_READY" if v["counts"]["common"]["known_windows"] else "NO_COMMON_KNOWN_CENTERS")
        except Exception as ex:
            rec.update(status="HOLD",reason=repr(ex));(a.output/"edge"/rid).mkdir(parents=True,exist_ok=True);(a.output/"edge"/rid/"diagnostic.txt").write_text(traceback.format_exc())
        # The primary job owns receipts/*; save here for a controlled merge when it finishes.
        put(a.output/"edge_receipts"/(rid+".json"),rec);print(rid,rec["status"],rec.get("reason",""),flush=True)
if __name__=="__main__":main()
