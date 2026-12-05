"""Recover reference-event families on the frozen paired APSAA scores."""
import argparse
import csv
import hashlib
import importlib.util
import io
import json
import sys
import zipfile
from decimal import Decimal, ROUND_CEILING
from pathlib import Path
import numpy as np

FAMILIES = ("apnea_only","hypopnea_only","both","cross_family_adjacent")
REF = {"Obstructive Apnea":"apnea","Mixed Apnea":"apnea","Central Apnea":"apnea","Hypopnea":"hypopnea"}

def families(payload,seconds,starts,target_fn):
    rasters={kind:np.zeros(seconds*32,np.uint8) for kind in ("apnea","hypopnea")}
    for row in csv.DictReader(io.StringIO(payload.decode("utf-8-sig"))):
        kind=REF.get(row["Event_Name"])
        if kind is None:continue
        h,m,s=map(int,row["Start_Time"].split(":"))
        lo=(3600*h+60*m+s)*32
        length=int((Decimal(row["Duration"])*32).to_integral_value(rounding=ROUND_CEILING))
        if length<0 or lo<0:raise ValueError("Invalid source time")
        rasters[kind][lo:lo+length]=1
    ap=target_fn(rasters["apnea"],starts).astype(bool)
    hy=target_fn(rasters["hypopnea"],starts).astype(bool)
    union=target_fn(rasters["apnea"]|rasters["hypopnea"],starts).astype(bool)
    return union,(ap&~hy,hy&~ap,ap&hy,union&~ap&~hy)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("paired-results","pair-script","frozen-reader","model-root","code","inputs","archive","output"):
        p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    sys.path.insert(0,str(a.code.resolve()))
    from experiment_ready.common import exact_binary_targets
    spec=importlib.util.spec_from_file_location("paired_runtime",a.pair_script)
    rt=importlib.util.module_from_spec(spec);spec.loader.exec_module(rt)
    result=rt.load(a.paired_results)
    assert rt.sha(a.paired_results)=="cdc67dfdc8d3515653be3a475f69d847e5cfad51087a54f7ea4188a165dfb943"
    assert rt.sha(a.pair_script)==result["code_sha256"]
    mod=rt.runtime(a.frozen_reader)
    assert result["frozen_checkpoint_sha256"]==mod.CHECKPOINT and result["frozen_threshold"]==mod.THRESHOLD
    predict=mod.init_frozen(a.model_root)
    out=[]
    with zipfile.ZipFile(a.archive) as z:
        for record in result["records"]:
            rid=record["record_id"];assert record["status"]=="scored"
            fp=a.inputs/(rid+".npz");mf=fp.with_suffix(".json")
            assert rt.sha(fp)==record["pair_npz_sha256"] and rt.sha(mf)==record["paired_input_audit_sha256"]
            member=f"{rid}/{rid}_Annotations.csv";data=z.read(member);meta=rt.load(mf)
            assert hashlib.sha256(data).hexdigest()==meta["source_members"][member]["sha256"]
            with np.load(fp,allow_pickle=False) as inp:
                starts=inp["geometric_starts"];truth=inp["targets"]
                union,types=families(data,meta["common_seconds"],starts,exact_binary_targets)
                assert np.array_equal(union,inp["source_marked_positive"].astype(bool))
                good=inp["pressure_valid"]&inp["thermal_valid"]&(truth>=0)
                assert np.array_equal(union[good],truth[good]) and rt.array_sha(starts[good],"<i8")==record["paired_starts_sha256"]
                assert rt.array_sha(truth[good],"i1")==record["paired_targets_sha256"]
                scores=rt.predict_pair(predict,inp["x_pressure"],inp["thermal_flow"],starts[good])
            assert all(rt.array_sha(scores[s],"<f4")==record["probability_sha256"][s] for s in rt.SENSORS)
            pp,tt=(scores[s]>=mod.THRESHOLD for s in rt.SENSORS)
            groups={}
            for name,mask in zip(FAMILIES,types):
                m=mask[good]
                groups[name]={"known_positive":int(m.sum()),"pressure_tp":int(pp[m].sum()),"thermal_tp":int(tt[m].sum()),
                    "pressure_only_tp":int(np.count_nonzero(m&pp&~tt)),"thermal_only_tp":int(np.count_nonzero(m&tt&~pp))}
            assert sum(x["known_positive"] for x in groups.values())==record["both_known_positive_windows"]
            assert all(sum(x[s+"_tp"] for x in groups.values())==record["metrics"][s]["tp"] for s in rt.SENSORS)
            out.append({"record_id":rid,"groups":groups,"annotation_sha256":meta["source_members"][member]["sha256"],
                        "verified_probability_sha256":record["probability_sha256"]})
    assert len(out)==len({r["record_id"] for r in out})==32
    a.output.write_text(json.dumps({"reference":"Original APSAA pressure-informed manual reference, identical known centers for both sensors",
        "source_paired_result_sha256":rt.sha(a.paired_results),"checkpoint_sha256":mod.CHECKPOINT,"threshold":mod.THRESHOLD,
        "code_sha256":rt.sha(Path(__file__)),"records":out},indent=2,allow_nan=False)+"\n",encoding="utf8")
    print(len(out),"nights reconciled",flush=True)
if __name__=="__main__":main()
