"""Check SHHS fit membership and thermal overlays on the authorized host. Writes aggregates only.

Run with frozen model's data/MANIFEST.json, the private SHHS dedup plan.json and
the respiratory checkpoint's TRAINING_POOL.json. Enable --compare-flow to compare
all aligned source samples in the 472 thermal-overlay nights. This checks input
identity, not duplicate correlations against any external patient.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import h5py
import numpy as np

MANIFEST="84a0010ee7bf16fcb3ddeb01d429efb641d245db222038991b46c55add80f9c8"
PARENT="d470181f55a2b36009d22ece8c0b3ce25d37631a254735e3fabea58446d49372"
PLAN="8fca4271dab0aee79b999d78723196a23f75075f8bc3504c57a6f2f056174361"
POOL="295d23305f2853dac0add23020b25b9a078b9c20d4c098bd542763c62afd553d"


def require(ok,msg):
    if not ok:
        raise ValueError(msg)


def file_digest(path):
    h=sha256()
    with path.open("rb") as f:
        for b in iter(lambda:f.read(8*1024**2),b""):
            h.update(b)
    return h.hexdigest()


def verified_json(path,expected):
    body=path.read_bytes();require(sha256(body).hexdigest()==expected,"Frozen input digest differs")
    return json.loads(body)


def signature(path):
    s=path.stat()
    return s.st_size,s.st_mtime_ns


def compare_aligned(hdf,overlay,trim_seconds):
    step=262144;count=0;different=0
    with h5py.File(hdf,"r") as h:
        require(int(h["info"].attrs["target_fs"])==32 and int(h["info"].attrs["trim_seconds"])==trim_seconds,"Unverified source clock")
        flow=h["Flow/signal_samples"];offset=trim_seconds*32
        require(flow.ndim==1 and flow.shape[0]+offset<=overlay.shape[1],"Overlay does not cover the entire registered HDF timeline")
        for first in range(0,len(flow),step):
            last=min(first+step,len(flow))
            a=np.asarray(flow[first:last],dtype="<f4");b=np.asarray(overlay[1,offset+first:offset+last],dtype="<f4")
            different+=int(np.count_nonzero(a.view("<u4")!=b.view("<u4")));count+=len(a)
    return count,different


def evaluate(paths,compare):
    man,plan,pool=(verified_json(p,k) for p,k in zip(paths,(MANIFEST,PLAN,POOL)))
    rows=[r for r in man["rows"] if r["status"]=="READY" and r["usage_role"]=="train"]
    require(pool["identity"]["data_manifest_sha256"]==MANIFEST,"Fitted pool points to another manifest")
    require(sorted({r["canonical_person_id"] for r in rows})==pool["train_people"],"Fit people differ")
    require(plan["current_SHHS_manifest_sha256"]==PARENT,"Reference inventory belongs to another parent")
    refs={r["record_key"]:r for r in plan["baselines"]};require(len(refs)==len(plan["baselines"])==8080,"Reference keys differ")
    require(len(rows)==6173 and len(pool["train_people"])==4316,"Unexpected fit population")
    keys=set();counts=Counter();total=0;different=0
    for row in rows:
        cohort=row["cohort"].lower();rid=str(row["record_id"]).lower().removeprefix(cohort+"-")
        key=cohort+":"+rid
        require(key not in keys and key in refs,"Fitted record missing from reference inventory or repeated");keys.add(key)
        ref=refs[key];source=Path(ref["source_path"]);s=row["source_hdf_signature"]
        require(Path(s["path"]).resolve()==source.resolve(),"Fit and reference use different HDF paths")
        require((s["size"],s["mtime_ns"])==(ref["source_size"],ref["source_mtime_ns"]),"Stored HDF identities differ")
        require(int(ref["fs"])==32 and int(ref["trim_seconds"])==900,"Unexpected reference clock")
        correction=row.get("flow_override")
        if correction is None:
            counts["fit_records_without_flow_override"]+=1
            continue
        counts["fit_records_with_flow_override"]+=1
        require(correction["sensor_type"]=="thermal_oronasal" and correction["raw_channel"]==1 and
                correction["raw_time_origin_seconds"]==0 and correction["observation_offset_seconds"]==900,"Unexpected thermal input binding")
        if compare:
            op=Path(correction["raw_path"]);osig=correction["raw_signature"];srcsig=(s["size"],s["mtime_ns"])
            require(Path(osig["path"]).resolve()==op.resolve() and signature(op)==(osig["size"],osig["mtime_ns"]),"Changed overlay input")
            require(signature(source)==srcsig and file_digest(op)==correction["raw_sha256"],"Source identity differs")
            overlay=np.load(op,mmap_mode="r",allow_pickle=False)
            require(overlay.dtype==np.float32 and overlay.shape==(4, round(float(row["recording_seconds"])*32)),"Overlay geometry differs")
            n,delta=compare_aligned(source,overlay,900)
            require(signature(source)==srcsig and signature(op)==(osig["size"],osig["mtime_ns"]),"Source changed during comparison")
            counts["corrected_flow_differs_from_reference" if delta else "corrected_flow_equals_reference"]+=1;total+=n;different+=delta
    require(len(keys)==6173 and counts["fit_records_with_flow_override"]==472,"Unexpected fit-to-reference intersection")
    return dict(manifest_sha256=MANIFEST,training_pool_sha256=POOL,shhs_plan_sha256=PLAN,fit_key_matches=len(keys),
                checked_metadata=dict(counts),corrected_waveform_comparison_enabled=compare,compared_flow_samples=total,
                bit_different_flow_samples=different,external_duplicate_comparisons_performed=0)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("manifest",type=Path);p.add_argument("dedup_plan",type=Path)
    p.add_argument("training_pool",type=Path);p.add_argument("--compare-flow",action="store_true");a=p.parse_args()
    print(json.dumps(evaluate([a.manifest,a.dedup_plan,a.training_pool],a.compare_flow),indent=2))
