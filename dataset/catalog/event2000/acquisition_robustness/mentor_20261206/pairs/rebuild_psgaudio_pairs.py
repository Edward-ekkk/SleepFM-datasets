"""Rebuild the two PSG-Audio pairs from original ScienceDB files in a private directory.

Requires a dataset checkout containing the real Git LFS pressure signals and plans.
Place the two nights' original EDF and RML under --publisher-root/V3 (or provide
an existing publisher MD5-keyed folder using --objects-root). Writes data only to
a new local output directory. Downloaded audio channels are not exported.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from check_psgaudio_pairs import analyze

ROWS = [
    ("00001611-100507","event2000_psgaudio_b006","PSG_AUDIO_quality_v2","quality"),
    ("00001693-100507","event2000_psgaudio_b005","PSG_AUDIO_pressure","standard"),
]
def digest(path):
    with path.open("rb") as stream:
        d=hashlib.sha256()
        while block:=stream.read(4*1024**2):
            d.update(block)
        return d.hexdigest()

def link(src,dst):
    dst.parent.mkdir(parents=True,exist_ok=True)
    try:
        os.link(src,dst)
    except OSError:
        try:
            dst.symlink_to(src.resolve())
        except OSError:
            shutil.copyfile(src,dst)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--checkout",required=True,type=Path,help="SleepFM-datasets repository root")
    raw=p.add_mutually_exclusive_group(required=True)
    raw.add_argument("--publisher-root",type=Path,help="Directory containing V3/APNEA_RML and V3/APNEA_EDF")
    raw.add_argument("--objects-root",type=Path,help="Directory containing original files named <publisher MD5>.edf/.rml")
    p.add_argument("--output",required=True,type=Path,help="New private writable directory")
    a=p.parse_args()
    base=a.output.resolve()
    base.mkdir(parents=True,exist_ok=False)
    if "experiment_ready" in base.parts:
        raise ValueError("Choose a private working area outside experiment_ready.")
    checkout=a.checkout.resolve()
    ds=checkout/"dataset";sys.path.insert(0,str(ds))
    scripts={"standard":ds/"scripts/audit_psgaudio_native.py","quality":Path(__file__).with_name("audit_psgaudio_quality_native.py")}
    staged=base/"staging/dataset"
    dest=base/"teacher_briefing_20261206/psg_audio_pair"
    dest.mkdir(parents=True)
    objects=base/"originals/objects"
    manifest=base/"source_manifest.jsonl"
    files=[]
    for rid,batch,_,version in ROWS:
        directory=ds/"experiment_ready"/batch
        audit_path=directory/"native_source_validation.jsonl"
        proof=next(r for r in map(json.loads,audit_path.open(encoding="utf8")) if r["record_id"]==rid)
        assert digest(scripts[version])==proof["audit_script_sha256"],f"Adapter changed for {rid}"
        for source in proof["source_files"]:
            key=source["source_path"]
            md5=source["official_md5"]
            name=md5+Path(key).suffix.lower()
            src=(a.publisher_root/key.lstrip("/")) if a.publisher_root is not None else a.objects_root/name
            if not src.is_file() or src.stat().st_size!=source["bytes"]:
                raise ValueError(f"Missing or truncated original: {src}")
            link(src,objects/name)
            files.append({"path":key,"official_md5":md5,"bytes":source["bytes"]})
        registry=directory/"registry.jsonl"
        r=next(row for row in map(json.loads,registry.open(encoding="utf8")) if row["record_id"]==rid)
        for name in ["signal","plan"]:
            rel=r[name+"_path"]
            if digest(ds/rel)!=r[name+"_sha256"]:
                raise ValueError(f"Materialize the exact Git LFS payload: dataset/{rel}")
            link(ds/rel,staged/rel)
        link(registry,staged/registry.relative_to(ds))
        link(audit_path,staged/audit_path.relative_to(ds))
    manifest.write_text("".join(json.dumps(f)+"\n" for f in files),encoding="utf8")
    results=[]
    for rid,batch,cache,version in ROWS:
        for modality,out in [("Pressure",base/"qc"/cache/rid),("Thermistor",dest/"thermal"/rid)]:
            subprocess.run([sys.executable,str(scripts[version]),"--root",str(objects.parent),"--manifest",str(manifest),
                            "--output",str(out),"--reference-code",str(checkout),"--record",rid,"--flow-modality",modality],check=True)
        results.append(analyze(base,dest,rid,cache,batch))
    (dest/"two_night_feasibility.json").write_text(json.dumps({"records":results},indent=2)+"\n",encoding="utf8")
    print(dest/"two_night_feasibility.json")

if __name__=="__main__":
    main()
