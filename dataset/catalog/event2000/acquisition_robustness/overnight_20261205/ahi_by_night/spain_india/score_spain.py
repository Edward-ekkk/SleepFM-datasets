"""Spain has no per-night PSG AHI. Evaluate a separate recording-hour reference."""
import csv
from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import sys
import zipfile
import numpy as np

BASE=Path("/mnt/data2/home_yimiao_store/sleep_public_event2000_20261130")
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from frozen_night import FrozenNight, WEIGHTS
EVENTS={"Obstructive Apnea","Central Apnea","Mixed Apnea","Hypopnea"}


def load(path):
    return json.loads(path.read_bytes())


def main():
    pair=BASE/"teacher_briefing_20261206/pairs"
    inv=load(pair/"paired_inventory.json")
    gate=load(HERE/"public_gate.json")
    released={r["record_key"]:r for r in gate["records"] if r["release_for_frozen_inference"]}
    assert gate["status"]=="COMPLETE" and gate["error_references"]==0
    assert len(inv["records"])==len(released)==32
    model=FrozenNight(device="cuda:0")
    records=[]
    with zipfile.ZipFile(BASE/"quarantine/APSAA/APSAA.zip") as archive:
        alltypes=sorted({f.split("/")[-1].split("_",1)[-1] for f in archive.namelist() if "/" in f and f.endswith(".csv")})
        for entry in inv["records"]:
            rid=entry["record_id"]
            assert entry["source_signal_sha256"]==released["APSAA:"+rid]["source_signal_sha256"]
            signal=pair/"inputs"/(rid+".npz")
            assert hashlib.sha256(signal.read_bytes()).hexdigest()==entry["input_npz_sha256"]
            key=f"{rid}/{rid}_Annotations.csv"
            ann=archive.read(key)
            assert hashlib.sha256(ann).hexdigest()==entry["source_members"][key]["sha256"]
            n=entry["common_seconds"]
            counted=0; outside=0; crossing=0
            for event in csv.DictReader(io.StringIO(ann.decode("utf-8-sig"))):
                if event["Event_Name"] not in EVENTS:
                    continue
                h,m,s=map(float,event["Start_Time"].split(":"))
                start=h*3600+m*60+s
                assert start>=0 and float(event["Duration"])>=0
                if start>=n:
                    outside+=1
                    continue
                counted+=1
                crossing+=int(start+float(event["Duration"])>n)
            with np.load(signal,allow_pickle=False) as z:
                x=z["x_pressure"]; geom=z["geometric_starts"]
                pressure=model.score(x,geom[z["pressure_valid"]],n)
                x[0]=z["thermal_flow"]
                thermal=model.score(x,geom[z["thermal_valid"]],n)
            records.append({"record_id":rid,"released_duration_seconds":n,"reference_count":counted,
                 "reference_released_recording_event_rate":counted*3600/n,"events_starting_after_trace":outside,
                 "events_crossing_end":crossing,"pressure":pressure,"thermal":thermal})
            print(len(records),rid,flush=True)
    out=HERE/"private_spain.json"
    out.write_text(json.dumps({"weights":WEIGHTS,"archive_root_files":[f for f in archive.namelist() if "/" not in f],
        "signal_member_types":alltypes,"records":records},allow_nan=False),encoding="utf8")


if __name__=="__main__":
    main()
