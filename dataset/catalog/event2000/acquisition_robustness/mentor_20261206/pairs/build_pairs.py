"""Build private paired APSAA model inputs from one verified original archive."""

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from csv import DictReader
from decimal import Decimal, ROUND_CEILING
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import zipfile
import zlib

for variable in ["OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"]:
    os.environ[variable] = "1"
import numpy as np

ORIGINAL_SHA256 = "ba2fba8b07186a8c86b6b2d52708f139068a353912c21453108a4f7aebf16877"
ORIGINAL_MD5 = "44420c64647f6b7d898d3e84ff48e910"
CHANNELS = ("Flow_EG", "Thermistor_EG", "SpO2_EG", "Thorax_EG", "Abdomen_EG")
EVENTS = {"Obstructive Apnea", "Central Apnea", "Mixed Apnea", "Hypopnea"}

def filehash(path):
    with path.open("rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()

def write_json(path, obj):
    temp = path.with_suffix(".pending")
    temp.write_text(json.dumps(obj, indent=2, allow_nan=False)+"\n",encoding="utf8")
    os.replace(temp,path)

def archive_identity(path):
    sha,md5=hashlib.sha256(),hashlib.md5()
    with path.open("rb") as handle:
        while buf:=handle.read(8*1024*1024):
            sha.update(buf)
            md5.update(buf)
    if (sha.hexdigest(), md5.hexdigest()) != (ORIGINAL_SHA256, ORIGINAL_MD5):
        raise ValueError("APSAA archive digest mismatch")

def grid32(time):
    return int((time*32).to_integral_value(rounding=ROUND_CEILING))

def native_targets(payload, end_time, duration, counts_expected):
    events=list(DictReader(io.StringIO(payload.decode("utf-8-sig"))))
    assert Counter(e["Event_Name"] for e in events)==counts_expected
    n=duration*32
    raster=np.zeros(n,np.uint8)
    known=np.ones(n,bool)
    tail=0
    for e in events:
        h,m,s=map(int,e["Start_Time"].split(":"))
        start=Decimal(h*3600+m*60+s)
        length=Decimal(e["Duration"])
        end=start+length
        kind=e["Event_Name"]
        positive=kind in EVENTS
        assert start>=0 and length>=0
        lo,hi=min(n,grid32(start)),min(n,grid32(end))
        if (positive or kind=="No Effort") and end>end_time:
            assert start>=duration-900, "Manual event truncation inside retained recording"
            known[lo:hi]=False
            tail+=1
        if positive:
            raster[lo:hi]=1
        if kind=="No Effort" or (positive and length<5):
            known[lo:hi]=False
    return raster,known,tail

def build(arguments):
    base,archive,code,folder,r,proof=arguments
    sys.path.insert(0,str(code))
    from experiment_ready.common import strict_starts,make_targets,exact_binary_targets
    from experiment_ready.additional_v1.build_sources import normalization
    from experiment_ready.remaining_v1.build_sources import resample
    rid=r["record_id"]
    input_path=folder/"inputs"/(rid+".npz")
    metadata_path=input_path.with_suffix(".json")
    proof_sha={f["member"]:f["sha256"] for f in proof["source_files"]}
    sources={}
    def read(z,key):
        info=z.getinfo(key)
        raw=z.read(info)
        digest=hashlib.sha256(raw).hexdigest()
        assert len(raw)==info.file_size and zlib.crc32(raw)==info.CRC
        if key in proof_sha:
            assert digest==proof_sha[key],(rid,key)
        sources[key]={"bytes":len(raw),"zip_crc32":f"{info.CRC:08x}","sha256":digest}
        return raw
    with zipfile.ZipFile(archive) as z:
        rates={k:int(v) for k,v in next(DictReader(io.StringIO(read(z,"Polygraph_Sampling_Rates.csv").decode("utf-8-sig")))).items()}
        arrays={k:np.loadtxt(io.BytesIO(read(z,f"{rid}/{rid}_{k}.csv")),skiprows=1,ndmin=1) for k in CHANNELS}
        event_data=read(z,f"{rid}/{rid}_Annotations.csv")
    assert all(len(a)>0 for a in arrays.values())
    end_time=min(Decimal(len(arrays[k]))/rates[k] for k in CHANNELS)
    dur=int(end_time)
    assert dur==r["duration_seconds"],(rid,dur,r["duration_seconds"])
    n=32*dur
    data,masks={},{}
    for k,arr in arrays.items():
        good=np.isfinite(arr)
        if k=="SpO2_EG":
            good &= (arr>1)&(arr<=100)
        data[k],masks[k],_=resample(arr,good,rates[k],n,oxygen=(k=="SpO2_EG"))
    del arrays
    raster,known,tail=native_targets(event_data,end_time,dur,proof["native_event_types"])
    starts=np.arange(900,dur-900-80+1,10,dtype=np.int64)
    targets=make_targets(starts,raster,known.reshape(-1,32).all(axis=1),np.full(dur,-1,np.int8),precise_unknown_samples=~known)["respiratory_target"].astype(np.int8)
    marked=exact_binary_targets(raster,starts).astype(bool)
    xp,vs,ws={}, {}, {}
    for k in CHANNELS[:2]:
        cols=(k,*CHANNELS[2:])
        x,v,_=normalization(np.stack([data[c] for c in cols]),np.stack([masks[c] for c in cols]))
        st,_=strict_starts(v,x)
        xp[k],vs[k],ws[k]=x,v,np.isin(starts,st)
    pressure,thermal=CHANNELS[:2]
    pg,tg=ws[pressure],ws[thermal]
    assert np.array_equal(xp[pressure][1:],xp[thermal][1:],equal_nan=True),"companion values differ under native normalizations"
    assert np.nanstd(xp[thermal][0])>1e-12 and not np.array_equal(xp[pressure][0],xp[thermal][0],equal_nan=True)
    payload_root=base/("apsaa_tail_private_payload_cache" if "b002" in r["signal_path"] else "apsaa_private_payload_cache")
    old=payload_root/r["signal_path"]
    assert filehash(old)==r["signal_sha256"]
    with np.load(old,allow_pickle=False) as archived:
        assert np.array_equal(xp[pressure],archived["x"],equal_nan=True) and np.array_equal(vs[pressure],archived["signal_valid_1s"]),"pressure parity"
    oldplan=payload_root/r["plan_path"]
    assert filehash(oldplan)==r["plan_sha256"]
    with np.load(oldplan,allow_pickle=False) as archived:
        assert np.array_equal(starts[pg],archived["input_starts_seconds"]) and np.array_equal(targets[pg],archived["v0_respiratory_target"]),"pressure label parity"
    counts={}
    for name,mask in [("pressure",pg),("thermal",tg),("common",pg&tg),("pressure_only",pg&~tg),("thermal_only",tg&~pg)]:
        counts[name]={"valid_windows":int(mask.sum()),"known_windows":int((mask&(targets>=0)).sum()),"known_positive":int((mask&(targets==1)).sum()),
                      "native_marked_positive":int((mask&marked).sum())}
    good=pg&tg&(targets>=0)
    by_flow={}
    for k in (pressure,thermal):
        nonconstant=[np.ptp(xp[k][0,s*32:(s+80)*32])>1e-9 for s in starts[good]]
        by_flow[k]=int(np.count_nonzero(nonconstant))
    with input_path.with_suffix(".building").open("wb") as f:
        np.savez_compressed(f,x_pressure=xp[pressure],thermal_flow=xp[thermal][0],geometric_starts=starts,targets=targets,
                            source_marked_positive=marked,pressure_valid=pg,thermal_valid=tg,
                            pressure_valid_1s=vs[pressure],thermal_valid_1s=vs[thermal])
    os.replace(input_path.with_suffix(".building"),input_path)
    meta={"record_id":rid,"record_key":"APSAA:"+rid,"status":"pair_verified","source_signal_sha256":r["signal_sha256"],
          "input_npz_sha256":filehash(input_path),"archive_sha256":ORIGINAL_SHA256,"source_members":sources,"source_plan_sha256":r["plan_sha256"],
          "common_seconds":dur,"geometric_windows":len(starts),"known_targets_before_signal_mask":int((targets>=0).sum()),
          "known_positive_before_signal_mask":int((targets==1).sum()),"native_marked_positive_before_signal_mask":int(marked.sum()),
          "flow_Hz":{"pressure":rates[pressure],"thermal":rates[thermal]},"supervision_relevant_tail_crossings":tail,
          "counts":counts,"varying_flow_in_common_known_windows":by_flow,"companion_channels_equal":True,
          "complete_pressure_values_and_mask_match_registered_input":True,"complete_pressure_targets_match_registered_plan":True}
    write_json(metadata_path,meta)
    print(rid,"ok",counts["common"],flush=True)
    return meta

def guarded(arguments):
    try:
        return build(arguments)
    except Exception as exc:
        import traceback
        detail=traceback.format_exc()
        rid=arguments[4]["record_id"]
        print(rid,detail,flush=True)
        return {"record_id":rid,"status":"held","error":str(exc),"traceback":detail}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base",type=Path,required=True)
    p.add_argument("--code",type=Path)
    p.add_argument("--workers",type=int,default=8)
    a=p.parse_args()
    folder=Path(__file__).resolve().parent
    (folder/"inputs").mkdir(parents=True,exist_ok=True)
    archive=a.base/"quarantine/APSAA/APSAA.zip"
    archive_identity(archive)
    print("official archive SHA256 and MD5 match",flush=True)
    code=a.code or a.base/"reference_code/dataset"
    assert (code/"experiment_ready/remaining_v1/build_sources.py").exists(),code
    work=[]
    for batch in sorted((a.base/"staging/dataset/experiment_ready").glob("event2000_apsaa_b00*")):
        proofs={r["record_id"]:r for r in map(json.loads,(batch/"native_source_validation.jsonl").open())}
        for r in map(json.loads,(batch/"registry.jsonl").open()):
            assert r["archive_sha256"]==ORIGINAL_SHA256
            work.append((a.base,archive,code,folder,r,proofs[r["record_id"]]))
    work.sort(key=lambda w:w[4]["record_id"])
    assert len(work)==len({w[4]["record_id"] for w in work})==32
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        rows=list(pool.map(guarded,work))
    write_json(folder/"paired_inventory.json",{"source":"https://zenodo.org/records/14096541","archive_md5":ORIGINAL_MD5,
               "archive_sha256":ORIGINAL_SHA256,"roster_nights":32,"verified":sum(r["status"]=="pair_verified" for r in rows),
               "records":rows})

if __name__=="__main__":
    main()
