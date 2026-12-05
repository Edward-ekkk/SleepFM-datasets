"""Verify device-recorded failure intervals and measure their overlap with actual sensor-specific missingness."""
import argparse
from collections import Counter,defaultdict
from decimal import Decimal
import hashlib
import json
from pathlib import Path
from xml.etree import ElementTree as ET
import numpy as np
from context_report import raw_mask
from prepare_pairs import digest,put

NS_PER_SECOND=10**9
LABELS=("CanFlow","TFlow","SpO2","THO","ABD")
def read(p):return json.loads(p.read_bytes())
def ns(value):
    n=Decimal(value)*NS_PER_SECOND
    assert n==n.to_integral_value()
    return int(n)
def merged(intervals):
    out=[]
    for lo,hi in sorted(intervals):
        if hi<=lo:continue
        if out and lo<=out[-1][1]:out[-1]=(out[-1][0],max(hi,out[-1][1]))
        else:out.append((lo,hi))
    return out
def intersects(intervals,starts,seconds,left=0):
    lo=np.array([v[0] for v in intervals],dtype="i8"); hi=np.array([v[1] for v in intervals],dtype="i8")
    begin=(starts+left)*NS_PER_SECOND;end=begin+seconds*NS_PER_SECOND
    return np.searchsorted(lo,end,side="left")>np.searchsorted(hi,begin,side="right")
def masks(a,r,prep,starts,qc):
    rid=r["record_id"];g=prep["pair"];npz=a.prepared/"inputs"/(rid+".npz")
    if g["counts"]["common"]["known_windows"]:
        assert digest(npz)==g["input_npz_sha256"]
        with np.load(npz,allow_pickle=False) as z:
            assert np.array_equal(starts,z["geometric_starts"])
            return z["pressure_valid"],z["thermal_valid"]
    edge=a.prepared/"edge"/rid
    if (edge/"Pressure/native_validation.json").exists():p=edge/"Pressure";t=edge/"Thermistor"
    else:
        t=a.prepared/"thermal"/rid
        p=next(d/rid for d in qc if (d/rid/"native_validation.json").is_file() and
               read(d/rid/"native_validation.json").get("derived_payload_sha256",{}).get("signal_samples32.npy")==r["native_cache_sha256"])
    return raw_mask(p,starts),raw_mask(t,starts)
def run_night(a,r,raw,native,qc):
    rid=r["record_id"];src=[f for f in raw["source_files"] if f["source_path"].lower().endswith(".rml")]
    assert len(src)==1
    f=src[0];path=a.base/"quarantine/PSG_AUDIO/objects"/(f["official_md5"]+".rml");data=path.read_bytes()
    assert len(data)==f["bytes"] and hashlib.sha256(data).hexdigest()==f["sha256"] and hashlib.md5(data).hexdigest()==f["official_md5"]
    root=ET.fromstring(data); n={"n":root.tag.split("}")[0][1:]}
    channel={int(c.get("EdfSignal")):c.findtext("n:Label",namespaces=n) for c in root.findall(".//n:ChannelConfig/n:Channels/n:Channel",n)}
    duration=raw["duration_seconds"];limit=int(duration)*NS_PER_SECOND
    flags=defaultdict(list);outside=Counter();other_provenance=Counter()
    for e in root.findall(".//n:ScoringData/n:Events/n:Event",n):
        if e.get("Type")!="ChannelFail":continue
        ident=e.find("n:ChannelFail",n);assert ident is not None
        ch=channel[int(ident.get("EdfSignal"))]
        if (e.get("Family"),e.get("Machine"))!=("User","true"):
            other_provenance[(e.get("Family") or "unspecified")+"/"+(e.get("Machine") or "unspecified")+"/"+ch]+=1
            continue
        lo=ns(e.get("Start"));hi=lo+ns(e.get("Duration"));assert hi>=lo
        if lo<0 or hi>limit:outside[ch]+=1
        flags[ch].append((max(lo,0),min(hi,limit)))
    audited=Counter(f["original_channel_label"] for f in raw["device_channel_failure_intervals"])
    # Some variant parsers drop zero-length or wholly out-of-record flags. Report exact registry agreement.
    record={"record_id":rid,"source_rml_sha256":f["sha256"],"original_flags_on_required_channels":{ch:len(flags[ch]) for ch in LABELS},
            "channel_failure_entries_outside_specified_marker_provenance":other_provenance,
            "original_other_channel_flags":sum(len(v) for k,v in flags.items() if k not in LABELS),"clipped_to_record":sum(outside.values()),
            "published_native_flag_count_difference":{ch:len(flags[ch])-audited[ch] for ch in LABELS},
            "union_flagged_seconds":{ch:sum(hi-lo for lo,hi in merged(flags[ch]))/NS_PER_SECOND for ch in LABELS}}
    lp=a.context/"private"/(rid+".npz");assert digest(lp)==native["private_clock_labels_sha256"]
    with np.load(lp,allow_pickle=False) as z:starts=z["starts"];yy=z["y"]
    record["all_known_positive"]=int(np.sum(yy==1));fp=a.prepared/"receipts"/(rid+".json")
    if not fp.exists() or "pair" not in (prep:=read(fp)):
        record["outcome"]="NO_BOUND_PAIRED_MASKS";return record
    pm,tm=masks(a,r,prep,starts,qc)
    for ch,m in [("pressure",pm),("thermal",tm)]:
        assert m.sum()==prep["pair"]["counts"][ch]["valid_windows"] and np.sum(m&(yy==1))==prep["pair"]["counts"][ch]["known_positive"]
    record["outcome"]="COMPLETE";record["exposure"]={}
    for ch in LABELS:
        iv=merged(flags[ch]);ctx=intersects(iv,starts,80);cen=intersects(iv,starts,10,40);out={}
        for label,mask in [("pressure_only",pm&~tm),("thermal_only",tm&~pm),("both",pm&tm),("neither",~pm&~tm)]:
            out[label]={}
            for status,cond in [("known_positive",yy==1),("known_negative",yy==0),("unknown",yy<0)]:
                mm=mask&cond
                out[label][status]={"centers":int(mm.sum()),"flag_within_80s":int(np.sum(mm&ctx)),"flag_within_central_10s":int(np.sum(mm&cen))}
        record["exposure"][ch]=out
    return record
def main():
    p=argparse.ArgumentParser()
    for key in ["base","roster","protocol","prepared","context","output"]:p.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args();rows=read(a.roster)["records"];native=read(a.context/"native_summary.json");sources={r["record_id"]:r for r in native["records"]}
    ds=a.base/"staging/dataset/experiment_ready";audits={b:{r["record_id"]:r for r in map(json.loads,(ds/b/"native_source_validation.jsonl").read_bytes().splitlines())} for b in {r["batch"] for r in rows}}
    qc=sorted((a.base/"qc").glob("PSG_AUDIO*"));out=[];totals=defaultdict(Counter)
    for r in rows:
        rid=r["record_id"]
        try:v=run_night(a,r,audits[r["batch"]][rid],sources[rid],qc)
        except Exception as e:v={"record_id":rid,"outcome":"HOLD","reason":repr(e)}
        out.append(v)
        for ch,conditions in v.get("exposure",{}).items():
            for condition,labels in conditions.items():
                for label,counts in labels.items():totals["/".join([ch,condition,label])].update(counts)
    put(a.output,{"roster_sha256":digest(a.roster),"protocol_sha256":digest(a.protocol),"status_counts":Counter(r["outcome"] for r in out),
                  "all_paired_rows":dict(totals),"records":out})
    print("Fault exposure",Counter(r["outcome"] for r in out),flush=True)
if __name__=="__main__":main()
