"""Reconcile score-independent fallback with original Athens device markers and native predictions."""
import argparse
from collections import Counter
from decimal import Decimal
from hashlib import md5,sha256
import json
from pathlib import Path
from xml.etree import ElementTree as ET
import numpy as np

HERE=Path(__file__).resolve().parent
MODES=("Pressure","Thermistor");CHANNELS=("CanFlow","TFlow")
def read(p):return json.loads(p.read_bytes())
def digest(p):return sha256(p.read_bytes()).hexdigest()
def arr(x,typ):return sha256(np.asarray(x,dtype=typ).tobytes()).hexdigest()
def index(rows):return {r["record_id"]:r for r in rows}
def count(mask):return int(np.count_nonzero(mask))

def get_faults(base,meta,clock,reference):
    [f]=[f for f in meta["source_files"] if f["source_path"].lower().endswith(".rml")]
    raw=(base/"quarantine/PSG_AUDIO/objects"/(f["official_md5"]+".rml")).read_bytes()
    assert len(raw)==f["bytes"] and md5(raw).hexdigest()==f["official_md5"] and sha256(raw).hexdigest()==f["sha256"]==reference["source_rml_sha256"]
    root=ET.fromstring(raw)
    channels={int(c.get("EdfSignal")):c.findtext("{*}Label") for c in root.findall(".//{*}ChannelConfig/{*}Channels/{*}Channel")}
    intervals={ch:[] for ch in CHANNELS}
    for e in root.findall(".//{*}ScoringData/{*}Events/{*}Event"):
        if (e.get("Type"),e.get("Family"),e.get("Machine"))!=("ChannelFail","User","true"):continue
        ident=e.find("{*}ChannelFail");chan=channels[int(ident.get("EdfSignal"))]
        if chan in intervals:
            lo=Decimal(e.get("Start"))*10**9;hi=lo+Decimal(e.get("Duration"))*10**9
            assert lo==int(lo) and hi==int(hi) and hi>=lo
            intervals[chan].append((int(lo),int(hi)))
    result={}
    for ch,iv in intervals.items():
        assert len(iv)==reference["original_flags_on_required_channels"][ch]
        def intersect(offset,length):
            starts=(clock+offset)*10**9;ends=starts+length*10**9
            changes=np.zeros(len(clock)+1,dtype=np.int32)
            for lo,hi in iv:
                if hi>lo:
                    first=ends.searchsorted(lo,side="right");last=starts.searchsorted(hi,side="left")
                    if last>first:changes[first]+=1;changes[last]-=1
            return changes.cumsum()[:-1]>0
        ctx=intersect(0,80);cen=intersect(40,10);assert not np.any(cen&~ctx)
        result[ch]=(ctx,cen)
    return result

def counts(y,valid,called):
    known=y>=0;pos=y==1;neg=y==0
    assert not (called&(~valid|~known)).any()
    return dict(geometric=len(y),unknown=count(~known),eligible_unknown=count(valid&~known),
        all_positive=count(pos),all_negative=count(neg),eligible_positive=count(pos&valid),eligible_negative=count(neg&valid),
        unavailable_positive=count(pos&~valid),unavailable_negative=count(neg&~valid),
        tp=count(pos&called),fp=count(neg&called),fn_on_output=count(pos&valid&~called),tn_on_output=count(neg&valid&~called))

def read_view(folder,rec,mode,clock,y,protocol):
    v=rec["views"][mode];ex=v["exposure"];o=v["outcome"];path=folder/(mode+".plan.npz")
    assert rec["training_gate"]=="RELEASED" and o["threshold"]==protocol["cutoff"] and o["checkpoint_sha256"]==protocol["checkpoint"]
    assert digest(path)==o["view_plan_sha256"]==ex["view_plan_sha256"]
    with np.load(path,allow_pickle=False) as z:
        vmask=z["valid"];starts=z["eligible_starts"]
        assert vmask.shape==y.shape and vmask.dtype==bool and np.array_equal(clock[vmask&(y>=0)],starts) and np.array_equal(z["eligible_targets"],y[vmask&(y>=0)])
    path=folder/(mode+".predictions.npz");assert digest(path)==o["private_prediction_file_sha256"]
    with np.load(path,allow_pickle=False) as z:
        assert np.array_equal(z["starts"],starts) and np.array_equal(z["y"],y[vmask&(y>=0)]) and arr(z["p"],"<f4")==o["probability_f32le_sha256"]
        pred=np.zeros(len(y),bool);pred[vmask&(y>=0)]=z["p"]>=o["threshold"]
    c=counts(y,vmask,pred)
    assert [c[k] for k in ("tp","fp","fn_on_output","tn_on_output")]==[o["metrics"][k] for k in ("tp","fp","fn","tn")]
    return vmask,pred,c

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("base","native","output"):p.add_argument(key,type=Path)
    a=p.parse_args();shift=a.base/"overnight_20261205_0420";ath=shift/"athens";proto=read(HERE/"protocol.json")
    assert digest(a.native)==proto["athens_native_sha256"] and digest(ath/"final_faults.json")==proto["source_faults_sha256"]
    assert digest(ath/"roster.json")==proto["roster_sha256"];native=read(a.native);roster=read(ath/"roster.json")["records"]
    fault=index(read(ath/"final_faults.json")["records"]);by_id=index(native["records"])
    assert len(roster)==len(by_id)==len(fault)==270
    batch_root=a.base/"staging/dataset/experiment_ready"
    audit={b:index(map(json.loads,(batch_root/b/"native_source_validation.jsonl").read_bytes().splitlines())) for b in {r["batch"] for r in roster}}
    totals={};records=[]
    for row in roster:
        rid=row["record_id"];r=by_id[rid];f=fault[rid];assert f["outcome"]=="COMPLETE"
        folder=shift/"athens_native/run/private"/rid;reference=r["reference"]
        with np.load(folder/"labels.npz",allow_pickle=False) as z:y=z["targets"];clock=z["starts"]
        assert arr(y,"i1")==reference["targets_int8_sha256"] and np.array_equal(clock,np.arange(900,reference["record_seconds"]-900-80+1,10))
        assert np.isin(y,[-1,0,1]).all() and count(y==1)==f["all_known_positive"]
        flags=get_faults(a.base,audit[row["batch"]][rid],clock,f)
        views={m:read_view(folder,r,m,clock,y,proto) for m in MODES};v1,v2=[views[m][0] for m in MODES]
        cells={"both":v1&v2,"neither":~v1&~v2,"pressure_only":v1&~v2,"thermal_only":~v1&v2}
        night={"record_id":rid,"source_person_key":r["person_group_id"],"policies":{},"single":{},"fault_bands":{}}
        for j,m in enumerate(MODES):
            vm,pm,single=views[m];vb,pb,_=views[MODES[1-j]];ctx,cen=flags[CHANNELS[j]]
            for label,mc in cells.items():
                for typ,ym in [("known_positive",y==1),("known_negative",y==0),("unknown",y<0)]:
                    previous=f["exposure"][CHANNELS[j]][label][typ];mask=mc&ym
                    assert (count(mask),count(mask&ctx),count(mask&cen))==(previous["centers"],previous["flag_within_80s"],previous["flag_within_central_10s"])
            backup=~vm&vb;use=vm|backup
            selected=np.where(vm,pm,pb)&use;policy=counts(y,use,selected)
            bands={}
            for name,band in [("central10",cen),("outer_only",ctx&~cen),("no_flow_flag",~ctx)]:
                bands[name]=dict(primary_unavailable_positive=count(~vm&(y==1)&band),
                       backup_eligible_positive=count(backup&(y==1)&band),backup_eligible_negative=count(backup&(y==0)&band),
                       recovered_tp=count(backup&pb&(y==1)&band),additional_fp=count(backup&pb&(y==0)&band),
                       both_unavailable_positive=count(~use&(y==1)&band))
            assert sum(b["recovered_tp"] for b in bands.values())==policy["tp"]-single["tp"] and sum(b["additional_fp"] for b in bands.values())==policy["fp"]-single["fp"]
            assert sum(b["primary_unavailable_positive"] for b in bands.values())==single["unavailable_positive"]
            night["fault_bands"][m]=bands;night["policies"][m]=policy;night["single"][m]=single
        records.append(night)
    assert len({r["source_person_key"] for r in records})==270
    for name in ("policies","single"):
        totals[name]={m:dict(sum((Counter(r[name][m]) for r in records),Counter())) for m in MODES}
    totals["fault_bands"]={m:{k:dict(sum((Counter(r["fault_bands"][m][k]) for r in records),Counter())) for k in ("central10","outer_only","no_flow_flag")} for m in MODES}
    for m,v in native["populations"]["same_nights_both_released_assessed"].items():
        c=totals["single"][m];assert [c[k] for k in ("tp","fp","eligible_positive","all_positive")]==[v[k] for k in ("detected","false_positive","able_to_output_known_positive","known_positive")]
    result=dict(registered_nights=len(records),protocol_sha256=digest(HERE/"protocol.json"),code_sha256=digest(Path(__file__)),totals=totals,records=records)
    a.output.write_bytes((json.dumps(result,indent=2,allow_nan=False)+"\n").encode());print(json.dumps(totals),flush=True)
if __name__=="__main__":main()
