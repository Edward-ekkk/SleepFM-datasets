"""Verify the two prespecified PSG-Audio nights and the window overlap of their two airflow signals."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import numpy as np


def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        while chunk:=f.read(4*1024*1024):
            h.update(chunk)
    return h.hexdigest()


def analyze(base,dest,rid,pressure_qc,batch):
    from experiment_ready.common import exact_binary_targets,make_targets,strict_starts
    from experiment_ready.additional_v1.build_sources import normalization
    src=base/"staging/dataset"
    old=base/"qc"/pressure_qc/rid
    thermal=dest/"thermal"/rid
    p=json.loads((old/"native_validation.json").read_bytes())
    t=json.loads((thermal/"native_validation.json").read_bytes())
    reg=next(r for r in map(json.loads,(src/"experiment_ready"/batch/"registry.jsonl").open()) if r["record_id"]==rid)
    assert t["flow_modality"]=="Thermistor" and p["flow_modality"]=="Pressure"
    assert p["source_files"]==t["source_files"] and p["segments"]==t["segments"]
    assert t["all_official_MD5_and_sizes_pass"] and t["all_segment_clocks_exact_contiguous"] and t["independent_pyedflib_probe_pass"]
    assert p["native_positive_events"]==t["native_positive_events"]
    for a,b,root in [(p,"pressure",old),(t,"thermal",thermal)]:
        for name,digest in a["derived_payload_sha256"].items():
            assert sha(root/name)==digest
    assert (old/"native_intervals.jsonl").read_bytes()==(thermal/"native_intervals.jsonl").read_bytes()
    with np.load(old/"event_masks32.npz") as z,np.load(thermal/"event_masks32.npz") as zz:
        for key in ["positive","known"]:
            assert np.array_equal(z[key],zz[key])
        pos=z["positive"]
        known=z["known"]
    duration=p["duration_seconds"]
    starts=np.arange(900,duration-900-80+1,10,dtype=np.int64)
    targets=make_targets(starts,pos,known.reshape(-1,32).all(axis=1),np.full(duration,-1,np.int8),precise_unknown_samples=~known)["respiratory_target"]
    marked=exact_binary_targets(pos,starts).astype(bool)
    xs,vals,sec,st={},{},{},{}
    for name,root in [("pressure",old),("thermal",thermal)]:
        v=np.load(root/"signal_valid32.npy")
        x=np.load(root/"signal_samples32.npy")
        xs[name]=x
        vals[name]=v
        normalized,sv,_=normalization(x,v)
        starts_ok,_=strict_starts(sv,normalized)
        st[name]=np.isin(starts,starts_ok)
        sec[name]=sv
        if name=="pressure":
            xp=normalized
        else:
            xt=normalized
    assert np.array_equal(xs["pressure"][1:],xs["thermal"][1:],equal_nan=True)
    assert np.array_equal(vals["pressure"][1:],vals["thermal"][1:])
    native_normalized_companion_equality=[bool(np.array_equal(xp[i],xt[i],equal_nan=True)) for i in (1,2,3)]
    assert not np.array_equal(xp[0],xt[0],equal_nan=True)
    payload,plan=src/reg["signal_path"],src/reg["plan_path"]
    assert sha(payload)==reg["signal_sha256"] and sha(plan)==reg["plan_sha256"]
    with np.load(payload) as z:
        assert np.array_equal(xp,z["x"],equal_nan=True) and np.array_equal(sec["pressure"],z["signal_valid_1s"])
    with np.load(plan) as z:
        assert np.array_equal(z["input_starts_seconds"],starts[st["pressure"]])
        assert np.array_equal(z["v0_respiratory_target"],targets[st["pressure"]])
    pg,tg=st["pressure"],st["thermal"]
    masks={"pressure":pg,"thermal":tg,"common":pg&tg,"pressure_only":pg&~tg,"thermal_only":tg&~pg}
    counts={k:{"valid_windows":int(m.sum()),"known_windows":int((m&(targets>=0)).sum()),"known_positive":int((m&(targets==1)).sum())} for k,m in masks.items()}
    varying={k:sum(int(np.ptp(flow[s*32:(s+80)*32])>1e-9) for s in starts[pg&tg&(targets>=0)]) for k,flow in [("pressure",xp[0]),("thermal",xt[0])]}
    assert all(c[0]["native_fs_hz"]==100 for c in p["channels_by_segment"]+t["channels_by_segment"])
    summary={"record_id":rid,"source_signal_sha256":reg["signal_sha256"],"source_plan_sha256":reg["plan_sha256"],"record_seconds":duration,
             "same_edf_segments":len(t["segments"]),"full_same_clock_verified":True,"all_publisher_input_MD5_verified":True,
             "same_manual_reference":reg["references"][0]["reference"],"geometric_windows":len(starts),"counts":counts,
             "varying_flow_on_common_known_windows":varying,"source_physical_companions_and_masks_identical":True,
             "normalized_companion_equal_under_separate_native_preprocessing":native_normalized_companion_equality,
             "source":"https://doi.org/10.11922/sciencedb.00345","data_downloaded_this_round":0}
    if counts["common"]["known_windows"]:
        inputs=dest/"inputs"
        inputs.mkdir(exist_ok=True)
        outfile=inputs/(rid+".npz")
        with outfile.with_suffix(".tmp").open("wb") as f:
            np.savez_compressed(f,x_pressure=xp,thermal_flow=xt[0],geometric_starts=starts,targets=targets,
                                source_marked_positive=marked,pressure_valid=pg,thermal_valid=tg,pressure_valid_1s=sec["pressure"],thermal_valid_1s=sec["thermal"])
        os.replace(outfile.with_suffix(".tmp"),outfile)
        summary["input_npz_sha256"]=sha(outfile)
        summary["model_input_definition"]="In this paired artifact only flow is replaced. Thermal uses its original thermal normalization and quality mask. Companion outputs use original pressure-side robust scaling for both views. Separately recomputing companion scaling under thermal-side validity may change Thor/Abdo."
        outfile.with_suffix(".json").write_text(json.dumps(summary,indent=2,allow_nan=False)+"\n")
    return summary


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--base",type=Path,required=True)
    b=parser.parse_args().base
    dest=b/"teacher_briefing_20261206/psg_audio_pair"
    sys.path.insert(0,str(b/"reference_code/dataset"))
    records=[]
    for rid,q,bt in [("00001611-100507","PSG_AUDIO_quality_v2","event2000_psgaudio_b006"),("00001693-100507","PSG_AUDIO_pressure","event2000_psgaudio_b005")]:
        try:
            records.append(analyze(b,dest,rid,q,bt))
        except Exception as e:
            import traceback
            traceback.print_exc()
            records.append({"record_id":rid,"error":repr(e)})
    (dest/"two_night_feasibility.json").write_text(json.dumps({"study":"PSG-Audio","pilot":"Prespecified two older, dedup-cleared acquisition IDs; no new nights","records":records},indent=2)+"\n")
    print([(r["record_id"],r.get("counts",{}),r.get("error")) for r in records])
