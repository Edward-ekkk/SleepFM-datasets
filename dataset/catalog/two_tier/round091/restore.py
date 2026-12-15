"""Rebuild only the six existing duplicate-screen probes per candidate. No signal is published."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import argparse
import json
import re
import sys

import numpy as np
from scipy.signal import resample_poly

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"round079"))
import verify_apsaa as previous
screen=previous.batch.screening
ALGORITHM=HERE.parents[2]/"experiment_ready/remaining_v1/dedup_algorithm.py"
H=np.array([float.fromhex(v) for v in json.loads((HERE.parent/"round079/fir_coefficients.json").read_bytes())],dtype="<f8")
if previous.digest(H)!=previous.KERNEL_SHA:
    raise ValueError("Unexpected filter coefficients")
H2=np.array([float.fromhex(v) for v in json.loads((HERE/"fir_coefficients.json").read_bytes())],dtype="<f8")
if previous.digest(H2)!="5a8a5a5b23127b4c027138d14ffb9bfcb46fd6e03a48ce28e456afb91f47603f":
    raise ValueError("Unexpected second filter coefficients")


def restore(q,scratch):
    name=q["record_id"]
    url=screen.MAT_ROOT+name+"/"+name
    hashes=q["source_file_sha256"]
    local_header=scratch/(name+".hea")
    header_bytes=local_header.read_bytes() if local_header.is_file() else screen.fetch(url+".hea",hashes[".hea"])
    assert sha256(header_bytes).hexdigest()==hashes[".hea"]
    header=header_bytes.decode("ascii").splitlines()
    if header[0].split()[:3]!=[name,"13","200"]:
        raise ValueError(name+" unexpected header")
    ns=int(header[0].split()[3])
    raw_cache=scratch/(name+".mat")
    content=raw_cache.read_bytes() if raw_cache.exists() else screen.fetch(url+".mat",hashes[".mat"])
    assert sha256(content).hexdigest()==hashes[".mat"]
    if len(content)!=24+26*ns:
        raise ValueError(name+" inconsistent matrix length")
    native=np.frombuffer(content,dtype="<i2",offset=24).reshape(ns,13)
    fields=[line.split() for line in header[1:] if line.strip() and not line.startswith("#")]
    n=ns//200*32
    output=np.empty((4,n),dtype="<f4")
    checks={}
    fallback=[]
    refined=[]
    for k,(role,lead) in enumerate(zip(screen.ROLES,("AIRFLOW","SaO2","CHEST","ABD"))):
        (col,)=[j for j,f in enumerate(fields) if f[-1]==lead]
        meta=fields[col]
        gain=re.fullmatch(r"([^(/]+)(?:\(([-+]?\d+)\))?/.*",meta[2])
        if len(meta)!=9 or meta[:2]!=[name+".mat","16+24"] or gain is None:
            raise ValueError(name+" unexpected lead format")
        values=(native[:,col].astype(np.float64)-int(gain[2] or meta[4]))/float(gain[1])
        output[k]=(values[np.arange(n,dtype=np.int64)*200//32] if k==1 else
                   resample_poly(values,4,25,window=H)[:n])
        checks[role]=previous.digest(output[k])
        if k!=1 and checks[role]!=q["channel_sha256"][role]:
            alternative=resample_poly(values,4,25,window=H2)[:n].astype("<f4")
            if previous.digest(alternative)==q["channel_sha256"][role]:
                diff=output[k].view("<u4")!=alternative.view("<u4")
                refined.append(dict(channel=role,initial_sha256=checks[role],
                                   differences=int(diff.sum()),max_abs=float(np.abs(output[k]-alternative).max())))
                output[k]=alternative
                checks[role]=previous.digest(output[k])
        if k!=1 and checks[role]!=q["channel_sha256"][role]:
            trial=resample_poly(values,4,25)[:n].astype("<f4")
            if previous.digest(trial)==q["channel_sha256"][role]:
                output[k]=trial
                checks[role]=previous.digest(output[k])
                fallback.append(role)
    buf=BytesIO()
    np.save(buf,output,allow_pickle=False)
    actual=sha256(buf.getvalue()).hexdigest()
    if list(output.shape)!=q["shape"] or checks!=q["channel_sha256"] or actual!=q["archive_sha256"]:
        raw_cache.write_bytes(content)
        print(name,"held restored input mismatch",[k for k,v in checks.items() if q["channel_sha256"][k]!=v],flush=True)
        return None,None
    return output,dict(record_id=name,ordinal=q["ordinal"],source_bytes=len(content),source_mat_sha256=hashes[".mat"],
        source_header_sha256=hashes[".hea"],channel_sha256=checks,reproduced_npy_sha256=actual,
        official_waveform=url+".mat",official_header=url+".hea",samples_per_channel=native.shape[0],
        samples_per_converted_channel=n,clock_offset_seconds=0,default_filter_fallback=fallback,refined_filter=refined)


def inputs():
    rows=json.loads((HERE/"inputs.json").read_bytes())
    keys=[json.loads(x)["record_key"] for x in (HERE.parent/"round058/records.jsonl").read_bytes().splitlines()][128:192]
    assert ["PHYSIONET_2018:"+r["record_id"] for r in rows]==keys
    assert [r["ordinal"] for r in rows]==list(range(128,192))
    return rows


def build(q,algo,scratch):
    name=q["record_id"]
    proof=scratch/(name+".json")
    probes=scratch/(name+".npz")
    if proof.exists() and probes.exists():
        s=json.loads(proof.read_bytes())
        if (s["reproduced_npy_sha256"]==q["archive_sha256"] and
            s["probe_file_sha256"]==sha256(probes.read_bytes()).hexdigest() and
            s["channel_sha256"]==q["channel_sha256"]):
            return s
    x,s=restore(q,scratch)
    if x is None:
        return None
    signals=previous.prepare(x,q,algo)
    buf=BytesIO()
    np.savez_compressed(buf,coarse=np.stack([t[1] for t in signals]),signal32=np.stack([t[2] for t in signals]))
    payload=buf.getvalue()
    probes.write_bytes(payload)
    digest=sha256(payload).hexdigest()
    s.update(probe_file_sha256=digest,probe_count=len(signals),archive_probes_exact=digest==q["template_archive_sha256"])
    proof.write_text(json.dumps(s),encoding="utf8")
    print(name,s["ordinal"],"full input exact; probes exact",s["archive_probes_exact"],flush=True)
    return s


def run(scratch,out,pilot):
    scratch.mkdir(exist_ok=True,parents=True)
    algo=previous.batch.load_algorithm(ALGORITHM)
    rows=inputs()
    if pilot:
        rows=rows[:2]
    with ThreadPoolExecutor(3) as pool:
        checked=list(pool.map(lambda row:build(row,algo,scratch),rows))
    held=[q["record_id"] for q,r in zip(rows,checked) if r is None]
    checked=[dict({"default_filter_fallback":[],"refined_filter":[]},**r) for r in checked if r is not None]
    result=dict(filter_sha256=previous.KERNEL_SHA,refined_filter_sha256=previous.digest(H2),
        algorithm_sha256=screen.ALGOHASH,records=checked,held=held,
        verified_inputs=len(checked),verified_channels=4*len(checked),source_mat_bytes=sum(r["source_bytes"] for r in checked),
        exact_template_archives=sum(int(r["archive_probes_exact"]) for r in checked),
        original_annotation_counts_from_round063=sum(i["verified_original_AH_intervals"] for i in rows),
        scope="Raw signal re-read. Annotation counts carried forward from round063. No subject independence inferred.")
    out.write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
    print(len(checked),result["exact_template_archives"],result["source_mat_bytes"],flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scratch",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--pilot",action="store_true")
    args=parser.parse_args()
    run(args.scratch,args.out,args.pilot)
