"""Compare two airflow representations of the same record on the same clock."""
from collections import Counter
import argparse
import csv
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"round070"))
from recover_pairs import fetch

PIN="1036ff7177f9cf117f7a22cedc0bd8aa843d05ef"
PUBLIC="https://media.githubusercontent.com/media/Edward-ekkk/SleepFM-datasets/"+PIN+"/dataset/"


def record(spec,root):
    body=(root/spec["registry"]).read_bytes().replace(b"\r\n",b"\n")
    assert sha256(body).hexdigest()==spec["registry_sha256"]
    row,=[r for r in map(json.loads,body.splitlines()) if r["native_cache_sha256"]==spec["native_cache_sha256"]]
    assert row["plan_path"]==spec["plan"] and row["plan_sha256"]==spec["plan_sha256"]
    return row


def plan(spec,row,cache):
    checksum=spec["plan_sha256"]
    raw=(cache/(checksum+".npz")).read_bytes() if cache else fetch(PUBLIC+spec["plan"],checksum)
    assert sha256(raw).hexdigest()==checksum
    with np.load(BytesIO(raw),allow_pickle=False) as z:
        starts=z["input_starts_seconds"]
        y=z["v0_respiratory_target"]
        ref,=row["references"]
        assert ref["reference"] in {"original_RML_manual_events_v1","original_RML_manual_events_all_ChannelFail_unknown_v2"}
        assert not ref["automatic_is_gold_standard"]
        assert np.all((y>=0)==z["v0_center_event_all_known"]) and np.isin(y,[-1,0,1]).all()
        assert not z["v0_center_manual_sleep_known"].any()
        assert len(starts)==len(y)==row["strict_inference_windows"]
        assert np.all(starts>=900) and np.all(starts+80<=row["duration_seconds"]-900)
        assert np.all(starts%10==0) and np.all(np.diff(starts)>0)
        assert int((y>=0).sum())==ref["supervised_windows"]
        assert [int((y==n).sum()) for n in (0,1)]==ref["class_counts"]
        return dict(zip(map(int,starts),map(int,y)))


def compare(key,pair,root,cache):
    a,b=(record(pair[k],root) for k in ("Pressure","Thermistor"))
    assert a["flow_modality"]=="Pressure" and b["flow_modality"]=="Thermistor"
    assert a["record_id"]==b["record_id"]==key
    for field in ("source_files","source_clock","duration_seconds","normalized_shape","source_intervals_sha256","input_geometry"):
        assert a[field] and a[field]==b[field]
    for field in ("source_channel_sha256","trimmed_channel_sha256"):
        assert a[field]["Flow"]!=b[field]["Flow"]
        for channel in ("SpO2","Thor","Abdo"):
            assert a[field][channel]==b[field][channel]
    for v in (a,b):
        assert all(s[0]["transducer"]==v["flow_modality"] for s in v["channels_by_segment"])
        assert all(c["EDF_RML_absolute_start_equal"] for c in v["source_clock"])
    T=len(range(900,a["duration_seconds"]-900-80+1,10))
    p=plan(pair["Pressure"],a,cache)
    h=plan(pair["Thermistor"],b,cache)
    common=p.keys()&h.keys()
    assert all(p[t]==h[t] for t in common)
    row=dict(record_id=key,candidate_starts=T,pressure_input=len(p),thermal_input=len(h),
        common_inputs=len(common),pressure_only_inputs=len(p)-len(common),thermal_only_inputs=len(h)-len(common),
        neither=T-len(p.keys()|h.keys()),common_label_differences=sum(p[t]!=h[t] for t in common),
        label_rules_differ=a["references"][0]["reference"]!=b["references"][0]["reference"])
    for k,d in (("pressure",p),("thermal",h),("common",{t:p[t] for t in common})):
        n=sum(x>=0 for x in d.values())
        row[k+"_known"]=n
        row[k+"_seconds"]=10*n
        row[k+"_positive"]=sum(x==1 for x in d.values())
        row[k+"_fraction"]=len(d)/T
        row[k+"_coverage_duration_pass"]=bool(len(d)>=.8*T and n>=.8*len(d) and n>=1440)
    return row


def run(root,out,cache):
    paired=json.loads((HERE/"athens_inputs.json").read_bytes())
    rows=[compare(k,spec,root,cache) for k,spec in paired.items()]
    assert len(rows)==len(paired)==15
    out.mkdir(exist_ok=True,parents=True)
    with (out/"athens_by_night.csv").open("w",encoding="utf8",newline="") as stream:
        w=csv.DictWriter(stream,fieldnames=rows[0].keys(),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    counts={k:sum(r[k] for r in rows) for k in rows[0] if k!="record_id" and not k.endswith("_fraction")}
    result=dict(nights=len(rows),verified_plans=2*len(rows),totals=counts,
                source="Pressure and thermal representations both registered in the frozen public duplicate-screen plan.",
                selection="These 15 candidate entries use thermal airflow. Do not generalize the yield difference.",
                scope="No changes to candidates or admission. Input availability and original RML targets only. No AHI or classifier predictions.")
    (out/"athens.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
    print(counts)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("output",type=Path)
    p.add_argument("--dataset",type=Path,default=HERE.parents[2])
    p.add_argument("--cache",type=Path)
    args=p.parse_args()
    run(args.dataset,args.output,args.cache)
