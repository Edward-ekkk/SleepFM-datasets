"""Measure five native PSG channels in every marked disconnect of the archived calibrated BOAS pairs."""

import argparse
import csv
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import time
import numpy as np
import requests


BASE="https://raw.githubusercontent.com/Edward-ekkk/SleepFM-datasets/8ef1fe43fb940b71c77b3115abbf8e24120bd459/dataset/catalog/two_tier/round002/"
ROLES=("PSG_CAN","PSG_THER","PSG_THOR","PSG_ABD","PSG_SPO2")


def fetch(url,headers=None):
    for attempt in range(3):
        try:
            r=requests.get(url,headers=headers,timeout=(15,45))
            r.raise_for_status()
            return r
        except (requests.Timeout,requests.ConnectionError):
            if attempt==2:
                raise
            time.sleep(2**attempt)


def grouped(starts):
    out=[]
    for s in sorted(starts):
        if out and s==out[-1][-1]+30:
            out[-1].append(s)
        else:
            out.append([s])
    return out


def inspect_record(job):
    selection,rec=job
    rid=selection["record"]
    receipts=rec["receipts"]
    def file(suffix):return next(r for r in receipts if r["path"].endswith(suffix))
    edf=file("_eeg.edf")
    events=file("_events.tsv")
    evt=fetch(events["url"]).content
    assert sha256(evt).hexdigest()==events["sha256"]
    def ranged(a,b):
        r=fetch(edf["url"],{"Range":f"bytes={a}-{b}","If-Match":edf["etag"],"Accept-Encoding":"identity"})
        if not (r.status_code==206 and r.headers["Content-Range"]==f"bytes {a}-{b}/{edf['bytes']}"
                and r.headers["ETag"]==edf["etag"] and len(r.content)==b-a+1):
            raise ValueError("Unexpected ranged object")
        return r.content
    fixed=ranged(0,255)
    h=int(fixed[184:192])
    header=ranged(256,h-1)
    n=int(fixed[252:256])
    step=float(fixed[244:252])
    assert step==int(step) and step>0
    step=int(step)
    def fields(i,w,cast):
        return [cast(header[i*n+j*w:i*n+(j+1)*w].decode("latin1").strip()) for j in range(n)]
    labels=fields(0,16,str)
    ns=fields(216,8,int)
    lower,upper=fields(120,8,int),fields(128,8,int)
    width=sum(ns)
    assert h+int(fixed[236:244])*width*2==edf["bytes"]
    table={}
    for row in csv.DictReader(StringIO(evt.decode("utf-8-sig")),delimiter="\t"):
        onset=float(row["onset"])
        duration=float(row["duration"])
        assert duration==30 and onset==int(onset) and int(onset) not in table
        onset=int(onset)
        assert int(row["begsample"])==onset*256+1 and int(row["endsample"])==(onset+30)*256
        table[onset]=str(row["stage_hum"])
    runs=grouped([s for s,v in table.items() if v=="8"])
    assert sum(map(len,runs))*30==selection["human_disconnection_seconds"]
    def epoch(s):
        start=h+(s//step)*width*2
        assert s%step==0 and 30%step==0
        end=start+width*2*(30//step)-1
        data=np.frombuffer(ranged(start,end),dtype="<i2").reshape(-1,width)
        channels={}
        constant={}
        for name in ROLES:
            k=labels.index(name)
            fs=ns[k]//step
            assert fs==256
            off=sum(ns[:k])
            vals=data[:,off:off+ns[k]].reshape(30,fs).astype(np.int32)
            p2p=np.ptp(vals,axis=1)
            constant[name]=p2p==0
            rails=(vals==lower[k])|(vals==upper[k])
            channels[name]=dict(constant_seconds=int((p2p==0).sum()),all_samples_on_endpoints_seconds=int(rails.all(axis=1).sum()),
                endpoint_samples=int(rails.sum()),digital_peak_to_peak=int(np.ptp(vals)),
                median_within_second_digital_peak_to_peak=float(np.median(p2p)))
        cannula,thermal=constant["PSG_CAN"],constant["PSG_THER"]
        return dict(start_s=s,stage=table[s],channels=channels,
            both_airflows_constant_seconds=int((cannula & thermal).sum()),
            only_cannula_constant_seconds=int((cannula & ~thermal).sum()),
            only_thermal_constant_seconds=int((~cannula & thermal).sum()),
            both_airflows_and_belts_constant_seconds=int(np.logical_and.reduce([constant[k] for k in ROLES[:4]]).sum()),
            all_five_channels_constant_seconds=int(np.logical_and.reduce([constant[k] for k in ROLES]).sum()))
    visited={}
    episodes=[]
    for run in runs:
        left=[s for s in table if table[s] in ("0","1","2","3","4") and run[0]-900<=s<run[0]]
        right=[s for s in table if table[s] in ("0","1","2","3","4") and run[-1]<s<=run[-1]+900]
        controls=[s for s in [max(left,default=None),min(right,default=None)] if s is not None]
        for s in run+controls:
            if s not in visited:visited[s]=epoch(s)
        episodes.append(dict(first_s=run[0],end_s=run[-1]+30,disconnect_epoch_starts=run,flanking_annotated_epoch_starts=controls))
    return dict(record=rid,participant=selection["author_pid"],native_file_sha256_previous_full_read=edf["sha256"],
                source_url=edf["url"],object_etag=edf["etag"],events_sha256=events["sha256"],episodes=episodes,
                epochs=[visited[s] for s in sorted(visited)])


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("output",type=Path)
    args=ap.parse_args()
    selection=fetch(BASE+"BOAS_selected20_dedup.json").json()
    details={r["record"]:r for r in fetch(BASE+"BOAS_expansion.json").json()["records"]}
    pilot=fetch(BASE.replace("/round002/","/round001/")+"BOAS_pilot.json").json()
    for r in pilot["records"]:
        key=r["record"]
        details[key]={"receipts":[f for f in pilot["receipts"] if f"/{key}/" in f["path"]]}
    eligible=[v for v in selection["records"] if v["calibrated_dual_airflow_quartet"]]
    chosen=[v for v in eligible if v["human_disconnection_seconds"]]
    with ThreadPoolExecutor(3) as pool:
        results=list(pool.map(inspect_record,[(v,details[v["record"]]) for v in chosen]))
    out=dict(sample_hz=256,scope_calibrated_pair_nights=len(eligible),scope_distinct_people=len({v["author_pid"] for v in eligible}),
        nights_with_marked_disconnections=len(results),distinct_people_with_marks=len({v["participant"] for v in results}),records=results)
    args.output.write_text(json.dumps(out,indent=2)+"\n",encoding="utf8")
    print(len(results),Counter(e["stage"] for r in results for e in r["epochs"]))


if __name__=="__main__":
    main()
