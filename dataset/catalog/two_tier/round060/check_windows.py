"""Audit oxygen-limited coverage and repeat native event-window counts. No signals are exported."""

import argparse
import csv
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal, ROUND_CEILING
from hashlib import sha256
from io import BytesIO, StringIO
from http.client import IncompleteRead
import json
from pathlib import Path
import struct
import time
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen
from zipfile import ZipFile
import zlib

import numpy as np

REV = "2b8e95dbde852cc13390382ccae83a242aa326fd"
ZIP_URL = "https://zenodo.org/records/14096541/files/APSAA.zip"
ZIP_SIZE = 3927427834
ROLES = ("Flow", "SpO2", "Thor", "Abdo")
RESP = {"Obstructive Apnea", "Central Apnea", "Mixed Apnea", "Hypopnea"}


def get(url, interval=None):
    headers = {"Accept-Encoding": "identity"}
    if interval:
        a, b = interval
        headers["Range"] = f"bytes={a}-{b}"
        url += ("&" if "?" in url else "?") + f"start={a}&end={b}"
    for attempt in range(4):
        try:
            with urlopen(Request(url, headers=headers), timeout=60) as response:
                if interval:
                    if response.status != 206 or response.headers.get("Content-Range") != f"bytes {a}-{b}/{ZIP_SIZE}":
                        raise ValueError("Server did not return the requested ZIP byte range")
                    data = response.read()
                    if len(data) != b-a+1:
                        raise OSError("Incomplete ZIP byte range")
                    return data
                return response.read()
        except (TimeoutError, OSError, IncompleteRead) as error:
            if attempt == 3 or (isinstance(error, HTTPError) and error.code not in (429, 500, 502, 503, 504)):
                raise
            delay = error.headers.get("Retry-After") if isinstance(error, HTTPError) else None
            time.sleep(max(3 * (attempt+1), int(delay) if delay and delay.isdigit() else 0))


class ApsaaArchive:
    def __init__(self, path=None):
        self.path = path
        if path:
            with ZipFile(path) as archive:
                self.files = {z.filename: z for z in archive.infolist()}
            return
        start = ZIP_SIZE - 256 * 1024
        tail = get(ZIP_URL + "?download=1&part=directory", (start, ZIP_SIZE - 1))
        with ZipFile(BytesIO(tail)) as archive:
            self.files = {z.filename: z for z in archive.infolist()}
        for z in self.files.values():
            z.header_offset += start

    def member(self, info):
        name = info["member"]
        if self.path:
            with ZipFile(self.path) as archive:
                data = archive.read(name)
        else:
            z = self.files[name]
            start = z.header_offset
            end = min(ZIP_SIZE - 1, start + z.compress_size + len(name.encode()) + 4096)
            blob = get(ZIP_URL + "?download=1&part=" + quote(name, safe=""), (start, end))
            assert blob[:4] == b"PK\x03\x04" and z.compress_type == 8
            filename_size, extra_size = struct.unpack_from("<HH", blob, 26)
            assert blob[30:30+filename_size].decode() == name
            offset = 30 + filename_size + extra_size
            data = zlib.decompress(blob[offset:offset+z.compress_size], -15)
            assert zlib.crc32(data) == z.CRC
        assert len(data) == info["bytes"] and sha256(data).hexdigest() == info["sha256"]
        return data


def good_contexts(sec, starts):
    prefix = np.r_[0,np.cumsum(~sec,dtype=np.int64)]
    return prefix[starts+80] == prefix[starts]


def count_targets(positive, known, starts):
    # 80 s input, target [start+40, start+50), positive for a continuous 5 s or more.
    center = (starts[:, None] + 40)*32 + np.arange(320)
    mask = known[center].all(axis=1)
    hits = positive[center]
    cumulative = np.pad(np.cumsum(hits, axis=1),((0,0),(1,0)))
    yes = np.any(cumulative[:,160:]-cumulative[:,:-160] == 160, axis=1)
    return [int((mask & ~yes).sum()), int((mask & yes).sum()), int((~mask).sum())]


def apsaa_intervals(body, duration):
    positive = np.zeros(duration*32, bool)
    known = np.ones_like(positive)
    for e in csv.DictReader(StringIO(body.decode("utf-8-sig"))):
        hh, mm, ss = map(int,e["Start_Time"].split(":"))
        onset = Decimal(hh*3600+mm*60+ss)
        length = Decimal(e["Duration"])
        lo = int((onset*32).to_integral_value(rounding=ROUND_CEILING))
        hi = int(((onset+length)*32).to_integral_value(rounding=ROUND_CEILING))
        kind = e["Event_Name"]
        if kind in RESP:
            positive[lo:hi] = True
        if kind == "No Effort" or (kind in RESP and (length < 5 or hi > len(positive))):
            known[lo:hi] = False
    return positive, known


def check_apsaa(record, metrics, starts, archive, annotation_dir):
    rid = record["record_id"]
    files = {f["member"].split("_",1)[1]: f for f in record["source_files"]}
    source = files["SpO2_EG.csv"]
    oxygen = np.loadtxt(BytesIO(archive.member(source)), skiprows=1, ndmin=1)
    channel = next(c for c in record["channels"] if c["canonical_channel"]=="SpO2")
    assert len(oxygen) == channel["native_samples"] and channel["native_fs_hz"] == 3
    assert sha256(oxygen.astype("<f8").tobytes()).hexdigest() == channel["native_float64_sha256"]
    valid = np.isfinite(oxygen) & (oxygen>1) & (oxygen<=100)
    duration = metrics["record_duration_seconds"]
    sec = valid[np.arange(duration*32)*3//32].reshape(duration,32).all(axis=1)
    permitted = good_contexts(sec, starts)
    assert permitted.sum() >= metrics["signal_valid_windows"]
    annotation = files["Annotations.csv"]
    local = annotation_dir / annotation["member"].replace("/","__") if annotation_dir else None
    body = local.read_bytes() if local and local.exists() else archive.member(annotation)
    assert sha256(body).hexdigest() == annotation["sha256"]
    positive, known = apsaa_intervals(body,duration)
    counts = count_targets(positive,known,starts[permitted])
    # Every valid four-channel input necessarily has valid oxygen. If the counts
    # agree the sets of start times coincide, so labels can be directly compared.
    if permitted.sum() == metrics["signal_valid_windows"]:
        assert counts == [metrics["negative_windows"],metrics["positive_windows"],metrics["unknown_target_windows"]]
    return dict(oxygen_source_member_sha256=source["sha256"], event_input_sha256=annotation["sha256"],
                oxygen_valid_contexts=int(permitted.sum()),other_channel_additional_exclusions=int(permitted.sum())-metrics["signal_valid_windows"],
                oxygen_invalid_seconds_in_retained_span=int((~sec[900:-900]).sum()),
                negatives_positives_unknown_on_oxygen_valid_contexts=counts,
                label_counts_independently_reproduced=bool(permitted.sum()==metrics["signal_valid_windows"]))


def check_osasud(record, metrics, starts, root):
    url=f"https://media.githubusercontent.com/media/Edward-ekkk/SleepFM-datasets/{REV}/dataset/"+quote(record["signal_path"])
    body=get(url)
    assert sha256(body).hexdigest()==record["signal_sha256"]==metrics["source_signal_sha256"]
    with np.load(BytesIO(body),allow_pickle=False) as archive:
        x=archive["x"]
        joint=archive["signal_valid_1s"]
    duration=metrics["record_duration_seconds"]
    assert x.shape==(4,duration*32) and joint.shape==(duration,) and joint.dtype==bool
    sec=np.isfinite(x).reshape(4,duration,32).all(axis=2)
    assert np.array_equal(sec.all(axis=0),joint)
    permitted=np.stack([good_contexts(v,starts) for v in sec])
    usable=permitted.all(axis=0)
    assert usable.sum()==metrics["signal_valid_windows"]
    events=(root/record["source_intervals_path"]).read_bytes()
    assert sha256(events).hexdigest()==record["source_intervals_sha256"]
    positive=np.zeros(duration*32,bool)
    known=np.zeros_like(positive)
    prev=0
    for e in map(json.loads,events.splitlines()):
        a,b=e["start_sample32"],e["end_sample32"]
        assert a==prev and a%32==0 and b%32==0 and a<b and e["known"] and e["positive"]==(e["native_type"]!="NONE")
        positive[a:b]=e["positive"]
        known[a:b]=True
        prev=b
    assert prev==len(positive)
    counts=count_targets(positive,known,starts[usable])
    assert counts==[metrics["negative_windows"],metrics["positive_windows"],metrics["unknown_target_windows"]]
    loss=Counter()
    for mask in (~permitted).T:
        if mask.any():
            loss["+".join(role for role,bad in zip(ROLES,mask) if bad)]+=1
    return dict(signal_payload_sha256=record["signal_sha256"],event_input_sha256=record["source_intervals_sha256"],
                oxygen_valid_contexts=int(permitted[1].sum()), oxygen_invalid_seconds_in_retained_span=int((~sec[1,900:-900]).sum()),
                other_channel_additional_exclusions=int(permitted[1].sum()-usable.sum()),
                windows_lost_by_observed_invalid_channels=dict(loss), negatives_positives_unknown_on_four_channel_contexts=counts,
                label_counts_independently_reproduced=True)


def run(args):
    root=args.dataset_dir
    corpus=(root/"experiment_ready/training_ready_v2/ALL_RECORD_METRICS.jsonl").read_bytes()
    assert sha256(corpus).hexdigest()=="8043be10884919eec535f00a2deba88999ae268c59e18305b3abd28f4b819c9a"
    rows=[r for r in map(json.loads,corpus.splitlines()) if r["dataset_id"]==args.source]
    assert len(rows)==(32 if args.source=="APSAA" else 30)
    registries={}
    for reference in {r["source_registry"] for r in rows}:
        payload=(root/reference).read_bytes()
        assert {r["source_registry_sha256"] for r in rows if r["source_registry"]==reference}=={sha256(payload).hexdigest()}
        registries[reference]={r["record_id"]:r for r in map(json.loads,payload.splitlines())}
    archive=ApsaaArchive(args.apsaa_zip) if args.source=="APSAA" else None
    def one(m):
        r=registries[m["source_registry"]][m["record_id"]]
        starts=np.arange(900,m["record_duration_seconds"]-900-80+1,10,dtype=np.int64)
        assert len(starts)==m["geometric_windows"] and m["supervised_windows"]==m["negative_windows"]+m["positive_windows"]
        result=check_apsaa(r,m,starts,archive,args.annotation_dir) if archive else check_osasud(r,m,starts,root)
        details={k:m[k] for k in ("record_key","dataset_id","record_duration_seconds","geometric_windows","signal_valid_windows",
            "signal_window_coverage","supervised_windows","unique_supervised_target_seconds","positive_windows","negative_windows",
            "unknown_target_windows","rejection_reasons","quantitative_quality_pass")}
        return dict(**details,**result)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(one,rows))
    args.out.mkdir(parents=True,exist_ok=True)
    (args.out/(args.source.lower()+".jsonl")).write_text("".join(json.dumps(r)+"\n" for r in results),encoding="utf8",newline="\n")
    print(args.source,len(results),"records;",sum(r["label_counts_independently_reproduced"] for r in results),"label-count matches")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source",choices=("APSAA","OSASUD"))
    cli.add_argument("dataset_dir",type=Path)
    cli.add_argument("out",type=Path)
    cli.add_argument("--apsaa-zip",type=Path)
    cli.add_argument("--annotation-dir",type=Path)
    run(cli.parse_args())
