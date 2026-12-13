"""Inventory accessible EDF header geometry and small event tables, without requesting waveforms."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import io
import json
from pathlib import Path
from urllib.parse import quote

import requests


MANIFEST = "https://data.nemar.org/on007181/v1.0.0/manifest.json"
BUCKET = "https://s3.amazonaws.com/openneuro.org/ds007181/"


def check(job):
    edf, events = job
    url=BUCKET+quote(edf["path"])
    r=requests.get(url,headers={"Range":"bytes=0-16383","Accept-Encoding":"identity"},timeout=35)
    r.raise_for_status()
    if r.status_code!=206 or r.headers.get("Content-Range")!=f"bytes 0-16383/{edf['size']}":
        raise ValueError(f"Unexpected range for {edf['path']}")
    data=r.content
    ns=int(data[252:256])
    h=int(data[184:192])
    assert len(data)==16384 and h==256*(ns+1) and h<=len(data)
    declared=int(data[236:244])
    step=float(data[244:252])
    names=[data[256+i*16:272+i*16].decode("latin1").strip() for i in range(ns)]
    samples=[int(data[256+216*ns+i*8:264+216*ns+i*8]) for i in range(ns)]
    width=2*sum(samples)
    assert declared>0 and step>0 and width>0
    full,residual=divmod(edf["size"]-h,width)
    t=requests.get(BUCKET+quote(events["path"]),timeout=30)
    t.raise_for_status()
    body=t.content
    algo=events["checksum_algorithm"]
    digest=(hashlib.sha1(f"blob {len(body)}\0".encode()+body) if algo=="git" else hashlib.new(algo,body))
    assert len(body)==events["size"] and digest.hexdigest()==events["checksum"]
    reader=csv.DictReader(io.StringIO(body.decode("utf-8-sig")),delimiter="\t")
    rows=list(reader)
    end=[float(x["onset"])+float(x["duration"]) for x in rows]
    return dict(path=edf["path"],header_sha256=hashlib.sha256(data[:h]).hexdigest(),file_bytes=edf["size"],
                header_bytes=h,record_bytes=width,record_seconds=step,declared_records=declared,
                available_complete_records=full,remainder_bytes=residual,channels=names,
                event_columns=reader.fieldnames,stage_counts=dict(Counter(x["stage"] for x in rows)),
                annotations_ending_after_last_complete_record=sum(v>full*step for v in end),
                last_annotation_end_s=max(end,default=None))


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("output",type=Path)
    args=ap.parse_args()
    r=requests.get(MANIFEST,timeout=45)
    r.raise_for_status()
    by_path={e["path"]:e for e in r.json()}
    edfs=sorted(p for p in by_path if p.endswith("_eeg.edf"))
    tasks=[(by_path[p],by_path[p.removesuffix("eeg.edf")+"events.tsv"]) for p in edfs]
    assert len(edfs)==len({p.split("/")[0] for p in edfs})
    with ThreadPoolExecutor(5) as pool:
        result=list(pool.map(check,tasks))
    output=dict(manifest=MANIFEST,source=BUCKET,psg_count=len(result),records=result)
    args.output.write_text(json.dumps(output,indent=2)+"\n",encoding="utf8")
    print("PSGs",len(result),"size disagreements",sum(r["available_complete_records"]!=r["declared_records"] or r["remainder_bytes"]!=0 for r in result))


if __name__=="__main__":
    main()
