"""Evaluate the eight additional registered V1 nights separately from the released 270."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys

import numpy as np
from run_athens import grade, load, reference, sha, write
import run_athens


def main():
    base = Path("/mnt/data2/home_yimiao_store/sleep_public_event2000_20261130")
    work = base/"ahi_external_20261205/athens/legacy"
    work.mkdir(exist_ok=True)
    dataset = base/"staging/dataset"
    src = base/"reference_code/dataset"
    sys.path.insert(0,str(src))
    sys.path.insert(0,str(work.parent.parent))
    from experiment_ready.common import strict_starts
    from experiment_ready.additional_v1.build_sources import normalization
    from frozen_night import FrozenNight
    model = FrozenNight()
    scripts = {sha(p):p for p in work.parent.glob("audit_legacy*.py")}
    run_athens.TYPES.update({"ObstructiveHypopnea","CentralHypopnea","Apnea"})
    roots = sorted((base/"quarantine").glob("PSG_AUDIO*"))
    objects = work/"quarantine/PSG_AUDIO/objects"
    objects.mkdir(exist_ok=True,parents=True)
    results = []
    for i in range(8):
        folder = dataset/"experiment_ready"/f"event2000_psgaudio_legacy_b{i:03d}"
        reg, = map(json.loads,(folder/"registry.jsonl").read_bytes().splitlines())
        proof, = map(json.loads,(folder/"native_source_validation.jsonl").read_bytes().splitlines())
        rid, dur = reg["record_id"], proof["duration_seconds"]
        assert reg["flow_modality"]=="Pressure" and proof["official_source_version"]=="V1"
        assert reg["source_files"] == proof["source_files"]
        result = {"record_id":rid}
        try:
            signal, plan = dataset/reg["signal_path"],dataset/reg["plan_path"]
            assert sha(signal) == reg["signal_sha256"] and sha(plan)==reg["plan_sha256"]
            with np.load(signal,allow_pickle=False) as z:
                x,valid = z["x"],z["signal_valid_1s"]
            starts, _ = strict_starts(valid,x)
            with np.load(plan,allow_pickle=False) as z:
                assert np.array_equal(starts,z["input_starts_seconds"])
            result["Pressure"] = model.score(x,starts,dur)
            missing = []
            for f in reg["source_files"]:
                name=f["official_md5"]+Path(f["source_path"]).suffix.lower()
                src_file=next((root/"objects"/name for root in roots if (root/"objects"/name).is_file() and (root/"objects"/name).stat().st_size==f["bytes"]),None)
                if src_file is None:
                    missing.append(name)
                    continue
                link=objects/name
                if not link.exists(): link.symlink_to(src_file)
                assert link.stat().st_size==f["bytes"]
            result["reference"] = reference(work,reg,dur)
            assert result["reference"]["event_counts"].get("manual",0)==proof["native_positive_events"]
            if missing:
                raise ValueError(f"Missing {len(missing)} source EDF members")
            thermal = work/"thermal"/rid
            audit = thermal/"native_validation.json"
            if not audit.exists():
                script = scripts[proof["audit_script_sha256"]]
                manifest = work/(rid+".jsonl")
                manifest.write_text("".join(json.dumps(dict(path=s["source_path"],bytes=s["bytes"],official_md5=s["official_md5"]))+"\n" for s in reg["source_files"]))
                with (work/(rid+".log")).open("wb") as log:
                    subprocess.run([sys.executable,str(script),"--record",rid,"--root",str(objects.parent),
                        "--manifest",str(manifest),"--output",str(thermal),"--reference-code",str(src.parent),
                        "--source-version","V1","--flow-modality","Thermistor"],check=True,stdout=log,stderr=subprocess.STDOUT)
            second=load(audit)
            assert second["source_files"]==proof["source_files"] and second["duration_seconds"]==dur and second["flow_modality"]=="Thermistor"
            assert all([c["canonical_channel"] for c in seg]==["Flow","SpO2","Thor","Abdo"] and seg[0]["transducer"]=="Thermistor" for seg in second["channels_by_segment"])
            x,va,_=normalization(np.load(thermal/"signal_samples32.npy"),np.load(thermal/"signal_valid32.npy"))
            s,_=strict_starts(va,x)
            result["Thermistor"] = model.score(x,s,dur)
        except Exception as e:
            import traceback
            (work/(rid+"_error.log")).write_text(traceback.format_exc())
            result["error"]=type(e).__name__ + ": " + str(e)
        results.append(result)
        write(work/"records.json",results)
        print("evaluated",i+1, result.get("error",""),flush=True)
    from collections import Counter
    summary={"registered":len(results),"released_to_270_gate":0,"scope":"additional eight unique source nights, descriptive; separate from 270-night V3 gate"}
    ref=[r for r in results if r.get("reference",{}).get("manual_ahi") is not None]
    stable=[r for r in ref if len({grade(r["reference"][k]) for k in ("manual_ahi","sleep_onset_only_ahi","including_machine_ahi")})==1]
    matched=[r for r in stable if all(r.get(m,{}).get("status")=="SUCCESS" for m in ("Pressure","Thermistor"))]
    summary["uses_reconstructed_reference"]=len(ref)
    summary["stable_reference_class"]=len(stable)
    summary["paired_evaluable"]=len(matched)
    summary["errors"]=Counter(r.get("error","none") for r in results)
    for m in ("Pressure","Thermistor"):
        accepted=[r for r in stable if r.get(m,{}).get("status")=="SUCCESS"]
        summary[m]=dict(evaluable=len(accepted), attempted=sum(m in r for r in results),
            correct=sum(grade(r["reference"]["manual_ahi"])==r[m]["original_grade"] for r in accepted),
            paired_correct=sum(grade(r["reference"]["manual_ahi"])==r[m]["original_grade"] for r in matched))
    write(work/"summary.json",summary)
    print(json.dumps(summary,indent=2),flush=True)


if __name__=="__main__":
    main()
