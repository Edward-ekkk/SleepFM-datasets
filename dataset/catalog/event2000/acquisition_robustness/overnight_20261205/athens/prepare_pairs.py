"""Rebuild the two flow channels of the frozen PSG-Audio roster against the original EDF/RML."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import traceback

def digest(path):
    h=hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda:stream.read(4*1024*1024),b""):
            h.update(chunk)
    return h.hexdigest()

def put(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(".partial")
    tmp.write_text(json.dumps(value,indent=2,allow_nan=False)+"\n",encoding="utf8")
    os.replace(tmp,path)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ["base","output","roster","pair-library"]:
        p.add_argument("--"+key,required=True,type=Path)
    p.add_argument("--workers",type=int,default=3)
    p.add_argument("--limit",type=int)
    p.add_argument("--use-existing",action="store_true",help="Continue only receipts generated with the same roster and preparation code.")
    a=p.parse_args()
    base=a.base.resolve(); dest=a.output.resolve(); dest.mkdir(parents=True,exist_ok=True)
    if not 1<=a.workers<=6:raise ValueError("Expected 1 to 6 private read workers")
    sys.path.insert(0,str(a.pair_library)); sys.path.insert(0,str(base/"reference_code/dataset"))
    from check_psgaudio_pairs import analyze
    reg_dir=base/"staging/dataset/experiment_ready"
    roster=json.loads(a.roster.read_bytes())
    rows=roster["records"][:a.limit]
    bind={"roster_sha256":digest(a.roster),"prepare_sha256":digest(Path(__file__)),"pair_library_sha256":digest(a.pair_library/"check_psgaudio_pairs.py")}
    original=base/"quarantine/PSG_AUDIO"
    qcdirs=sorted((base/"qc").glob("PSG_AUDIO*"))
    scripts={digest(s):s for s in [base/f/"audit_psgaudio_native.py" for f in ("scripts","psgaudio_quality_variant","psgaudio_recovery_variant_v5","psgaudio_gap_variant_v4")]}
    sources={}; regs={}
    for bt in sorted(set(r["batch"] for r in rows)):
        sources[bt]={r["record_id"]:r for r in map(json.loads,(reg_dir/bt/"native_source_validation.jsonl").read_bytes().splitlines())}
        regs[bt]={r["record_id"]:r for r in map(json.loads,(reg_dir/bt/"registry.jsonl").read_bytes().splitlines())}
    (dest/"inputs").mkdir(exist_ok=True)
    def process(r):
        rid=r["record_id"]; bt=r["batch"]; state=dest/"receipts"/(rid+".json")
        if a.use_existing and state.is_file():
            prev=json.loads(state.read_bytes())
            if prev["binding"]!=bind:raise RuntimeError("Receipt derivation changed")
            return prev["status"]
        receipt={"record_id":rid,"batch":bt,"binding":bind}
        try:
            if r["registered_flow"]!="Pressure":
                raise ValueError("Registered thermal record requires reverse input parity check")
            rr=regs[bt][rid]; proof=sources[bt][rid]
            assert (rr["signal_sha256"],rr["plan_sha256"],rr["native_cache_sha256"],rr["person_group_id"])==(r["source_signal_sha256"],r["source_plan_sha256"],r["native_cache_sha256"],r["person_group_id"])
            assert hashlib.sha256(json.dumps(proof["source_files"],sort_keys=True,separators=(",",":")).encode()).hexdigest()==r["source_members_sha256"]
            assert proof["audit_script_sha256"]==r["native_adapter"]
            candidates=[]
            for q in qcdirs:
                path=q/rid/"native_validation.json"
                if path.exists():
                    info=json.loads(path.read_bytes())
                    if info.get("flow_modality")=="Pressure" and info.get("audit_script_sha256")==r["native_adapter"] and info["source_files"]==proof["source_files"] and digest(q/rid/"signal_samples32.npy")==r["native_cache_sha256"]:
                        candidates.append(q)
            if not candidates:raise ValueError("No exact pressure native cache")
            s=scripts[r["native_adapter"]]
            manifest=dest/"manifests"/(rid+".jsonl"); manifest.parent.mkdir(exist_ok=True)
            manifest.write_text("".join(json.dumps({"path":f["source_path"],"bytes":f["bytes"],"official_md5":f["official_md5"]})+"\n" for f in proof["source_files"]))
            t=dest/"thermal"/rid
            cmd=[sys.executable,str(s),"--root",str(original),"--manifest",str(manifest),"--output",str(t),
                 "--reference-code",str(base/"reference_code"),"--record",rid,"--flow-modality","Thermistor"]
            env=dict(os.environ,OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="1",MKL_NUM_THREADS="1")
            run=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env=env)
            log=dest/"logs"/(rid+".txt");log.parent.mkdir(exist_ok=True);log.write_bytes(run.stdout)
            if run.returncode:raise ValueError("Original dual sensor/clock validation failed; inspect private log")
            pair=analyze(base,dest,rid,candidates[0].name,bt)
            receipt.update(status="PAIR_READY" if pair["counts"]["common"]["known_windows"] else "NO_COMMON_KNOWN_CENTERS",pair=pair)
        except Exception as exc:
            receipt.update(status="HOLD",reason=type(exc).__name__+": "+str(exc))
            detail=dest/"diagnostics"/(rid+".txt");detail.parent.mkdir(exist_ok=True);detail.write_text(traceback.format_exc())
        put(state,receipt)
        print(rid,receipt["status"],receipt.get("reason",""),flush=True)
        return receipt["status"]
    with ThreadPoolExecutor(a.workers) as ex:
        from collections import Counter
        print(dict(Counter(ex.map(process,rows))),flush=True)
if __name__=="__main__":
    main()
