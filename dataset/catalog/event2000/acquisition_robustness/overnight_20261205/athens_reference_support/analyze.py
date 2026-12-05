"""Audit original Athens RML hypopnea fields against the frozen paired predictions."""
from bisect import bisect_left
from collections import Counter, defaultdict
from decimal import Decimal
from hashlib import sha256, md5
import argparse
import json
from pathlib import Path
from xml.etree import ElementTree as ET
import numpy as np

HERE=Path(__file__).resolve().parent
def read(p): return json.loads(p.read_bytes())
def digest(p): return sha256(p.read_bytes()).hexdigest()
def arrhash(x,dtype): return sha256(x.astype(dtype,copy=False).tobytes()).hexdigest()
def indexed(items): return {x["record_id"]:x for x in items}

def oxygen(e):
    try:
        before=float(e.findtext("{*}O2Before")); low=float(e.findtext("{*}O2Min"))
    except (ValueError,TypeError):
        return "unknown"
    if not (0<low<=before<=100): return "unknown"
    drop=before-low
    if drop>=4: return "ge4"
    if drop>=3: return "3_to_lt4"
    return "lt3"

def source_intervals(base,qc,row,source):
    rid=row["record_id"]
    for parent in qc:
        folder=parent/rid
        if not (folder/"native_validation.json").is_file(): continue
        proof=read(folder/"native_validation.json")
        if (proof["derived_payload_sha256"]["signal_samples32.npy"]==row["native_cache_sha256"]
                and proof["audit_script_sha256"]==row["native_adapter"]
                and sha256(json.dumps(proof["source_files"],sort_keys=True,separators=(",",":")).encode()).hexdigest()==row["source_members_sha256"]):
            break
    else: raise ValueError("missing source binding "+rid)
    [f]=[f for f in proof["source_files"] if f["source_path"].lower().endswith(".rml")]
    data=(base/"quarantine/PSG_AUDIO/objects"/(f["official_md5"]+".rml")).read_bytes()
    assert len(data)==f["bytes"] and sha256(data).hexdigest()==source["source_rml_sha256"]==f["sha256"] and md5(data).hexdigest()==f["official_md5"]
    xml=ET.fromstring(data); events=xml.findall(".//{*}Events/{*}Event")
    arousals=sorted(Decimal(e.get("Start")) for e in events if e.get("Family")=="Neuro" and e.get("Type")=="Arousal" and (e.get("Machine") or "").lower()!="true")
    lookup=defaultdict(list)
    for e in events:
        if e.get("Family")=="Respiratory" and e.get("Type")=="Hypopnea":
            lookup[(Decimal(e.get("Start")),Decimal(e.get("Duration")),(e.get("Machine") or "").lower()=="true")].append(e)
    p=folder/"native_intervals.jsonl";assert digest(p)==proof["derived_payload_sha256"][p.name]
    spans=[];native=Counter()
    for iv in map(json.loads,p.read_bytes().splitlines()):
        if iv["native_type"]!="Hypopnea":continue
        onset=Decimal(iv["onset_decimal_seconds"]);dur=Decimal(iv["duration_decimal_seconds"])
        key=(onset,dur,iv["source_marked_machine"]);e=lookup[key].pop()
        if not iv["positive"] or iv["exclude_from_supervision"] or key[2]:
            native["excluded_interval"]+=1;continue
        end=onset+dur;index=bisect_left(arousals,end)
        flag="unknown" if not arousals else "yes" if index<len(arousals) and arousals[index]<=end+5 else "no_tag"
        band=oxygen(e); spans.append((iv["start_sample32"],iv["end_sample32"],band,flag))
        native[band]+=1
    assert not any(lookup.values()),rid
    return spans,native,len(arousals)

def strata(centers,spans):
    groups=[[] for c in centers]
    for lo,hi,band,flag in spans:
        if hi-lo<160:continue
        first=centers.searchsorted(lo-160);last=centers.searchsorted(hi-160,side="right")
        for i in range(first,last):groups[i].append((band,flag))
    # An independently expressed overlap-length test is applied on every positive center.
    ordered=sorted(spans);cursor=0;active=[]
    for c,entries in zip(centers,groups):
        while cursor<len(ordered) and ordered[cursor][0]<c+320:
            active.append(ordered[cursor]);cursor+=1
        active=[s for s in active if s[1]>c]
        direct=[(b,f) for lo,hi,b,f in active if min(hi,c+320)-max(lo,c)>=160]
        assert Counter(direct)==Counter(entries)
        def agree(j):
            vals={e[j] for e in entries}
            return next(iter(vals)) if len(vals)==1 else "mixed" if vals else "unresolved"
        yield agree(0),agree(1)

METRICS=["all_native","paired","pressure_tp","thermal_tp","pressure_only_tp","thermal_only_tp"]
def run(base,output):
    shift=base/"overnight_20261205_0420/athens";protocol=read(HERE/"protocol.json")
    for name,value in protocol["parent_hashes"].items():assert digest(shift/name)==value
    roster=read(shift/"roster.json")["records"];sources=indexed(read(shift/"context/native_summary.json")["records"])
    matched=read(shift/"final_matched.json");pred=indexed(matched["records"]);ref=read(shift/"final_context.json")
    qc=sorted((base/"qc").glob("PSG_AUDIO*")); totals=defaultdict(Counter); raw=Counter();records=[]
    for row in roster:
        rid=row["record_id"];src=sources[rid];orig=pred[rid]
        assert orig["gate_release"] and src["status"]=="VERIFIED"
        spans,source_counts,n_arousals=source_intervals(base,qc,row,src);raw.update(source_counts)
        p=shift/"context/private"/(rid+".npz");assert digest(p)==src["private_clock_labels_sha256"]
        with np.load(p,allow_pickle=False) as z:starts=z["starts"];y=z["y"];ids=np.flatnonzero(z["support"]==2)
        assert (y[ids]==1).all()
        pressure=np.zeros(len(starts),bool);thermal=pressure.copy();valid=pressure.copy()
        if orig["outcome"]=="SCORED":
            p=shift/"scored/private_predictions"/(rid+".npz")
            assert digest(p)==read(shift/"scored/receipts"/(rid+".json"))["private_prediction_package_sha256"]
            with np.load(p,allow_pickle=False) as z:
                ix=np.searchsorted(starts,z["starts"])
                assert np.array_equal(z["starts"],starts[ix]) and np.array_equal(z["y"],y[ix])
                assert arrhash(z["starts"],"<i8")==orig["common_starts_sha256"] and arrhash(z["y"],"i1")==orig["common_targets_sha256"]
                valid[ix]=True
                for key,det in [("pressure",pressure),("thermal",thermal)]:
                    assert arrhash(z[key],"<f4")==orig["probability_float32_sha256"][key]
                    det[ix]=z[key]>=matched["threshold"]
        else:assert orig["outcome"]=="NO_COMMON_KNOWN_CENTERS" and orig["counts"]["common"]["known_windows"]==0
        by=defaultdict(Counter)
        for i,(band,flag) in zip(ids,strata((starts[ids]+40)*32,spans),strict=True):
            c=by[band+"/"+flag]
            for k,val in zip(METRICS,[1,valid[i],pressure[i],thermal[i],pressure[i] and not thermal[i],thermal[i] and not pressure[i]]):
                c[k]+=int(val)
        for k,v in by.items():totals[k].update(v)
        records.append(dict(record_id=rid,outcome=orig["outcome"],source_rml_sha256=src["source_rml_sha256"],eligible_arousal_tags=n_arousals,source_hypopneas=source_counts,oxygen_by_arousal=dict(by)))
    by_oxygen=defaultdict(Counter)
    for k,v in totals.items():by_oxygen[k.split("/")[0]].update(v)
    overall=sum(by_oxygen.values(),Counter())
    check=[sum(row[2] for row in ref["stage_and_reference_support_counts"][k]) for k in ["all_native","scored"]]
    check.extend(sum(row[2] for row in ref["positive_model_calls_by_stage_and_reference_support_on_scored"][k]) for k in ["pressure","thermal"])
    assert [overall[k] for k in METRICS[:4]]==check and overall["pressure_tp"]-overall["thermal_tp"]==overall["pressure_only_tp"]-overall["thermal_only_tp"]
    result=dict(protocol_sha256=digest(HERE/"protocol.json"),code_sha256=digest(Path(__file__)),registered_nights=len(records),scored_nights=sum(r["outcome"]=="SCORED" for r in records),raw_hypopneas=raw,all_hypopnea_only=overall,oxygen=by_oxygen,oxygen_by_arousal=totals,records=records)
    output.write_text(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n",encoding="utf8")
    print(dict(overall),flush=True)

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base",type=Path);parser.add_argument("output",type=Path)
    a=parser.parse_args();run(a.base,a.output)
