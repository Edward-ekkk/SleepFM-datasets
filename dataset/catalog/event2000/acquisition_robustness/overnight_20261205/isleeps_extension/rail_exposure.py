"""Measure original digital endpoint runs and their exact intersection with the frozen model clock."""
import argparse
from collections import Counter,defaultdict
from fractions import Fraction
from pathlib import Path
import sys

import numpy as np

from prepare_extension import arrsha,check,iterjsonl,jsonread,save,sha


def runs(signal,code,min_samples):
    edge=np.flatnonzero(np.diff(signal==code,prepend=False,append=False))
    begin,end=edge[::2],edge[1::2]
    keep=(end-begin)>=min_samples
    return begin[keep],end[keep]


def overlap(first,last,starts,stops):
    if len(starts)==0:return np.zeros(len(first),bool)
    idx=np.searchsorted(stops,first,side="right")
    return (idx<len(starts)) & (starts[np.minimum(idx,len(starts)-1)]<last)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ["dataset","raw","roster","source","protocol","output"]:
        parser.add_argument("--"+key,type=Path,required=True)
    a=parser.parse_args()
    fixed=jsonread(a.roster); native=jsonread(a.source); rule=jsonread(a.protocol)
    check(sha(a.roster)==native["fixed_roster_sha256"]==rule["fixed95_sha256"],"fixed 95 source")
    work=a.output; work.mkdir(exist_ok=True,parents=True); masks_dir=work/"private"; masks_dir.mkdir(exist_ok=True)
    ds=a.dataset.resolve(); sys.path[:0]=[str(ds/"scripts"),str(ds)]
    import qc_isleeps as qc
    orig={r["record_id"]:r for r in iterjsonl(ds/"catalog/records_isleeps_combined.jsonl")}
    tech={r["record_id"]:r for r in iterjsonl(ds/"experiment_ready/registry.jsonl") if r["dataset_id"]=="isleeps_combined"}
    by_id={r["record_id"]:r for r in native["records"]}
    out=[]
    for r in fixed["records"]:
        rid=r["record_id"]; ref=by_id[rid]; df=a.raw/(rid+".edf")
        check(sha(df)==ref["EDF_sha256"]==r["publisher_EDF_SHA256"],"EDF hash "+rid)
        layout=qc.edf_layout(df); duration=layout["duration"]; geometry=np.arange(900,int(duration)-980+1,10,dtype="i8")
        fields={c["name"]:c for c in layout["channels"]}
        qc_data={d["name"]:d for d in orig[rid]["full_signal_qc"]["channels"]}
        raw=np.memmap(df,mode="r",dtype="<i2",offset=layout["header_bytes"],shape=(layout["records"],layout["block_samples"]))
        offsets=np.cumsum([0]+[c["count"] for c in layout["channels"]])
        exposure={}; overview={}
        for alias,name in [("pressure","Pressure Flow"),("thermal","Flow Th")]:
            if name not in fields:continue
            ch=fields[name]; i=ch["index"]; rate=Fraction(str(ch["fs"]))
            check(rate.denominator==1,"fractional native frequency requires rational overlap handling")
            hz=rate.numerator
            vec=np.asarray(raw[:,offsets[i]:offsets[i+1]]).reshape(-1)
            check(arrsha(vec,"<i4")==qc_data[name]["digital_samples_sha256"] and len(vec)==duration*hz,"decoded digital source identity")
            overview[alias]={"native_hz":hz,"min":ch["digital_min"],"max":ch["digital_max"],"whole_night_constant":qc_data[name]["all_constant"]}
            for length in [1,10]:
                flags={}
                ent={}
                for side,code in [("lower",ch["digital_min"]),("upper",ch["digital_max"])]:
                    begin,end=runs(vec,code,length*hz)
                    ent[side]={"runs":len(begin),"seconds":float((end-begin).sum()/hz),"longest_seconds":float((end-begin).max(initial=0)/hz)}
                    for domain,offset,width in [("input",0,80),("center",40,10)]:
                        onset=(geometry+offset)*hz
                        affected=overlap(onset,onset+width*hz,begin,end)
                        flags[domain]=affected if domain not in flags else flags[domain]|affected
                overview[alias][str(length)]=ent
                for domain,mask in flags.items():exposure[f"{alias}_{length}_{domain}"]=mask
        del raw
        record={"record_id":rid,"source_status":ref["status"],"canonical_id":ref.get("canonical_id"),
            "EDF_sha256":ref["EDF_sha256"],"geometric_windows":len(geometry),"source_endpoints":overview}
        if ref["status"]=="source_verified":
            p=ds/tech[rid]["plan_path"]
            check(sha(p)==ref["registered_thermal_plan_sha256"],"thermal plan")
            with np.load(p,allow_pickle=False) as plan:
                valid=plan["input_starts_seconds"]; y=plan["respiratory_target"]
            released=valid[y>=0]; truth=y[y>=0]
            check(arrsha(released,"<i8")==ref["common_starts_sha256"] and arrsha(truth,"i1")==ref["common_targets_sha256"],
                "common center positions or known targets differ from the verified thermal plan")
            mask= np.isin(geometry,released)
            check(np.array_equal(geometry[mask],released),"strict geometric grid")
            payload={}; groups={}
            for length in [1,10]:
                for domain in ["input","center"]:
                    key=f"rail_{length}s_{domain}"
                    cls=exposure[f"pressure_{length}_{domain}"].astype("u1")+2*exposure[f"thermal_{length}_{domain}"].astype("u1")
                    chosen=cls[mask];payload[key]=chosen
                    groups[key]={name:{"geometry":int(np.sum(cls==k)),"supervised":int(np.sum(chosen==k)),
                        "positive":int(np.sum((chosen==k)&(truth==1)))} for k,name in enumerate(["neither","pressure_only","thermal_only","both"])}
            np.savez_compressed(masks_dir/(rid+".npz"),**payload)
            record.update(common_targets_sha256=ref["common_targets_sha256"],common_starts_sha256=ref["common_starts_sha256"],
                        masks_sha256=sha(masks_dir/(rid+".npz")),groups=groups)
        out.append(record)
    save(work/"source_endpoint_exposure.json",dict(scope="95 announced, prefit historical five excluded; original channel endpoint runs",
        thresholds_seconds=[1,10],fixed_roster_sha256=sha(a.roster),protocol_sha256=sha(a.protocol),native_summary_sha256=sha(a.source),
        reader_sha256=sha(Path(__file__)),records=out,status_counts=dict(Counter(r["source_status"] for r in out))))
    print("source endpoint audit complete",len(out))


if __name__=="__main__":
    main()
