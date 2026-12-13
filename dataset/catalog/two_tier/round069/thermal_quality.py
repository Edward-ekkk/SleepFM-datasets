"""Index sustained constant or at-limit native thermal airflow runs in the public UCDDB cohort."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import argparse
import json
import re

import numpy as np
import requests

ROOT="https://physionet-open.s3.amazonaws.com/ucddb/1.0.0/"
EVENT=re.compile(r"^(\d\d):(\d\d):(\d\d)\s+(APNEA-[OCM]|HYP-[OCM]|POSSIBLE|PB EVENT)\s+(?:(PB|CS)\s+)?(\d+(?:\.\d+)?)")
def fetch(name,sums=None):
    for attempt in range(3):
        try:
            r=requests.get(ROOT+name,timeout=(12,80))
            r.raise_for_status()
            if sums and sha256(r.content).hexdigest()!=sums[name]:
                raise ValueError("Official checksum differs: "+name)
            return r.content
        except (requests.ConnectionError,requests.Timeout,requests.exceptions.ChunkedEncodingError):
            if attempt==2:
                raise

def spans(mask):
    off=np.flatnonzero(np.diff(mask,prepend=False,append=False))
    return list(zip(off[::2].tolist(),off[1::2].tolist()))

def edf_channels(body):
    h=int(body[184:192]);nrec=int(body[236:244]);step=float(body[244:252]);n=int(body[252:256])
    assert step==1 and h==256*(1+n)
    at=256;cols=[]
    for width in (16,80,8,8,8,8,8,80,8,32):
        cols.append([body[at+i*width:at+(i+1)*width].decode("latin1").strip() for i in range(n)])
        at+=width*n
    samples=list(map(int,cols[8]))
    assert at==h and len(body)==h+nrec*sum(samples)*2
    raw=np.frombuffer(body,dtype="<i2",offset=h).reshape(nrec,sum(samples))
    channels={}
    for role in ("flow","ribcage","abdo","spo2"):
        k=[j for j,label in enumerate(cols[0]) if label.lower()==role]
        assert len(k)==1
        j=k[0];off=sum(samples[:j])
        channels[role]=(raw[:,off:off+samples[j]],int(cols[5][j]),int(cols[6][j]))
    h,m,s=map(int,body[176:184].decode().split("."))
    return channels,nrec,3600*h+60*m+s

def analyze(rid,sums):
    wave=fetch(rid+".rec",sums)
    channels,duration,start=edf_channels(wave)
    truth=fetch(rid+"_respevt.txt",sums)
    events=[]
    missing=0
    for line in truth.decode("latin1").splitlines():
        if not re.match(r"^\d\d:\d\d:\d\d",line):
            continue
        mt=EVENT.match(line)
        if not mt:
            missing+=1
            continue
        hh,mm,ss,kind,_,length=mt.groups()
        begin=(3600*int(hh)+60*int(mm)+int(ss)-start)%86400
        end=begin+float(length)
        if kind.startswith(("APNEA-","HYP-")) and 0<=begin<end<=duration:
            events.append((begin,end))
    flow,lo,hi=channels["flow"]
    flat=(flow.min(axis=1)==flow.max(axis=1))
    # A change from one constant second to a different constant level splits the run.
    groups=np.r_[0,np.flatnonzero((flat[1:]!=flat[:-1]) | (flat[1:] & flat[:-1] & (flow[1:,0]!=flow[:-1,0])))+1,len(flat)]
    runs=[]
    for a,b in zip(groups[:-1].tolist(),groups[1:].tolist()):
        if not flat[a] or b-a<30:
            continue
        value=int(flow[a,0])
        def belt(k):
            belt,minimum,maximum=channels[k]
            values=belt[a:b]
            keep=values[(values!=minimum)&(values!=maximum)]
            return bool(keep.size and keep.min()!=keep.max())
        overlap=[i for i,(on,off) in enumerate(events) if on<b and off>a]
        runs.append(dict(start_s=a,end_s=b,constant_adc_value=value,at_declared_digital_limit=value in [lo,hi],
                         both_belts_vary_with_intermediate_values=belt("ribcage") and belt("abdo"),overlapping_event_ordinals=overlap))
    return dict(record=rid,seconds=duration,source_file_sha256={nm:sums[nm] for nm in [rid+".rec",rid+"_respevt.txt"]},source_bytes=len(wave),
                thermal_hz=flow.shape[1],thermal_digital_range=[lo,hi],within_record_apneas_and_hypopneas=len(events),
                unparsed_timestamped_lines=missing,flow_constant_runs=runs)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("output",type=Path);args=p.parse_args()
    manifest=fetch("SHA256SUMS.txt")
    sums={path.strip().lstrip("*"):h for h,path in (s.split(maxsplit=1) for s in manifest.decode().splitlines())}
    names=sorted(k[:-4] for k in sums if re.fullmatch(r"ucddb\d{3}\.rec",k))
    assert len(names)==25
    with ThreadPoolExecutor(4) as pool:
        rows=list(pool.map(lambda r:analyze(r,sums),names))
    result=dict(source=ROOT,official_checksum_listing_sha256=sha256(manifest).hexdigest(),records=rows,
                limit="Complete 1-second blocks at exactly the same native ADC value for at least 30 seconds. Includes sleep and wake; technical failure is not inferred from constant airflow alone.")
    args.output.write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
    print("records, raw bytes, flat runs, records with runs:",len(rows),sum(r["source_bytes"] for r in rows),sum(len(r["flow_constant_runs"]) for r in rows),sum(bool(r["flow_constant_runs"]) for r in rows))
if __name__=="__main__":
    main()
