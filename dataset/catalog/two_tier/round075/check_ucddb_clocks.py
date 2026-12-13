"""Validate event clock times against native oximetry in the public UCDDB release."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import warnings

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"round069"))
from thermal_quality import edf_channels, fetch

LAGS = list(range(-300,301,15))
HEADERS = {"Time":1, "Type":12, "PB/CS":19, "Duration":26, "Low":36, "%Drop":43}


def events_from(body,start,duration):
    lines = body.decode("latin1").splitlines()
    header, = [line for line in lines if "Duration" in line and "Low" in line]
    if any(header.find(name) != offset for name,offset in HEADERS.items()):
        raise ValueError("Unexpected fixed-width respiratory annotation format")
    scored = [line for line in lines if re.match(r"^\d\d:\d\d:\d\d",line)]
    events = []
    for line in scored:
        h,m,s = map(int,line[:8].split(":"))
        onset = (3600*h+60*m+s-start) % 86400
        length, low = line[26:36].strip(), line[36:43].strip()
        if onset <= duration and length and low:
            events.append((onset,float(length),float(low)))
    return events, len(scored)


def oxygen_from(body):
    channels,duration,start = edf_channels(body)
    samples,low,high = channels["spo2"]
    n = int(body[252:256])
    labels = [body[256+16*i:256+16*(i+1)].decode().strip() for i in range(n)]
    column, = [i for i,label in enumerate(labels) if label.lower()=="spo2"]
    offset = 256 + n*(16+80+8) + 8*column
    pmin = float(body[offset:offset+8])
    pmax = float(body[offset+8*n:offset+8*n+8])
    gain = (pmax-pmin)/(high-low)
    oxygen = ((samples.reshape(-1).astype(float)-low)*gain+pmin).astype(np.float32)
    if samples.shape[1]!=8:
        raise ValueError("Unexpected native oximetry sampling rate")
    return oxygen,start,duration


def errors(oxygen,events):
    result = np.full((len(events),len(LAGS)),np.nan)
    for j,lag in enumerate(LAGS):
        for i,(onset,length,low) in enumerate(events):
            a = int((onset+lag)*8)
            b = int((onset+lag+length+30)*8)
            if 0<=a<b<=len(oxygen):
                segment=oxygen[a:b]
                valid=segment[(segment>50)&(segment<=100)]
                if valid.size:
                    result[i,j]=abs(float(valid.min())-low)
    return result


def best_offset(matrix):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore",RuntimeWarning)
        curve = np.nanmedian(matrix,axis=0)
    if not np.isfinite(curve).any():
        raise ValueError("No comparable nadirs")
    tied=np.flatnonzero(np.isclose(curve,np.nanmin(curve),rtol=0,atol=1e-9))
    index=min(tied,key=lambda j:abs(LAGS[j]))
    return index,curve


def inspect(record):
    rid = record["record"]
    checks = record["source_file_sha256"]
    oxygen,start,duration = oxygen_from(fetch(rid+".rec",checks))
    events,scored = events_from(fetch(rid+"_respevt.txt",checks),start,duration)
    matrix = errors(oxygen,events)
    index,curve = best_offset(matrix)
    complete = matrix[np.isfinite(matrix).all(axis=1)]
    result = dict(record=rid,files_sha256=checks,all_scored_rows=scored,events_with_duration_nadir_in_record=len(events),
                  best_lag_s=LAGS[index],best_median_abs_error_pp=float(curve[index]),
                  zero_lag_median_abs_error_pp=float(curve[LAGS.index(0)]),
                  positive_15s_median_abs_error_pp=float(curve[LAGS.index(15)]),
                  min_events_across_lags=int(np.isfinite(matrix).sum(axis=0).min()),
                  common_events_all_lags=len(complete),
                  common_events_best_lag_s=LAGS[best_offset(complete)[0]] if len(complete) else None)
    if abs(LAGS[index])>15:
        result["leave_one_event_out_best_lag_s"]=[
            LAGS[best_offset(np.delete(matrix,i,axis=0))[0]] for i in range(len(events)) if len(events)>1
        ]
        result["scan"]=[dict(lag_s=lag,median_abs_error_pp=(float(x) if np.isfinite(x) else None),
                             events=int(np.isfinite(matrix[:,j]).sum())) for j,(lag,x) in enumerate(zip(LAGS,curve))]
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("output",type=Path)
    args=p.parse_args()
    cohort=json.loads((HERE.parent/"round069"/"ucddb_thermal_quality.json").read_bytes())
    if sha256(fetch("SHA256SUMS.txt")).hexdigest()!=cohort["official_checksum_listing_sha256"]:
        raise ValueError("Official source checksum manifest has changed")
    with ThreadPoolExecutor(4) as pool:
        records=list(pool.map(inspect,cohort["records"]))
    report=dict(raw_source="https://physionet.org/content/ucddb/1.0.0/",method="https://doi.org/10.3390/s26237431",
                recording_count=len(records),lags_seconds=LAGS,
                within_15s=sum(abs(r["best_lag_s"])<=15 for r in records),at_zero=sum(r["best_lag_s"]==0 for r in records),
                flagged=[r["record"] for r in records if abs(r["best_lag_s"])>15],rows=records)
    args.output.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n",encoding="utf8")
    print("Checked",report["recording_count"],"nights. Outside 15 s:",report["flagged"])


if __name__=="__main__":
    main()
