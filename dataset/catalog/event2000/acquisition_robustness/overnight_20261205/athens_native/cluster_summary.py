"""Descriptive paired source-person bootstrap for the deployment denominators, using public summaries."""
from collections import defaultdict
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np


def ratio(a,b):
    with np.errstate(divide="ignore",invalid="ignore"):
        return np.where(b>0,a/b,np.nan)


def estimate(x):
    # One row per resample: common geometric positive, pressure eligible, pressure TP, thermal eligible, thermal TP.
    return {"positive_coverage":(ratio(x[...,1],x[...,0]),ratio(x[...,3],x[...,0])),
            "conditional_recall":(ratio(x[...,2],x[...,1]),ratio(x[...,4],x[...,3])),
            "detected_over_all_known_positive":(ratio(x[...,2],x[...,0]),ratio(x[...,4],x[...,0]))}


def dist(z):
    values=z[np.isfinite(z)]
    return {"draws_defined":len(values),"percentile_2_5_to_97_5":np.percentile(values,[2.5,97.5]).tolist() if len(values) else None}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--results",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    data=json.loads(a.results.read_bytes())
    keys=defaultdict(lambda:np.zeros(5,np.int64))
    for record in data["records"]:
        modes=[record["views"][s].get("outcome") for s in ["Pressure","Thermistor"]]
        if any(o is None for o in modes):
            continue
        p,t=modes
        if p["known_positive_geometric"]!=t["known_positive_geometric"]:
            raise ValueError("Reference denominator")
        keys[record["person_group_id"]]+=np.array([p["known_positive_geometric"],p["strict_known_positive"],p["known_positive_detected"],
                                                 t["strict_known_positive"],t["known_positive_detected"]])
    counts=np.stack(list(keys.values()))
    merged=counts.sum(axis=0)
    actual=estimate(merged)
    rng=np.random.default_rng(5120526)
    boot=counts[rng.integers(0,len(counts),(5000,len(counts)))].sum(axis=1)
    intervals=estimate(boot)
    persons=estimate(counts)
    metrics={}
    for key,(bp,bt) in intervals.items():
        c1,c2=persons[key]
        finite=np.isfinite(c1)&np.isfinite(c2)
        p0,t0=actual[key]
        formats=lambda x:float(x) if np.isfinite(x) else None
        metrics[key]={"pressure":formats(p0),"thermal":formats(t0),"pressure_minus_thermal":formats(p0-t0),
                      "descriptive_source_key_bootstrap_pressure":dist(bp),"descriptive_source_key_bootstrap_thermal":dist(bt),
                      "descriptive_paired_pressure_minus_thermal":dist(bp-bt),
                      "source_keys_direction":{"pressure_higher":int(np.sum((c1>c2)&finite)),
                                               "thermal_higher":int(np.sum((c1<c2)&finite)),
                                               "equal":int(np.sum((c1==c2)&finite)),"undefined":int(np.sum(~finite))}}
    result={"study":"Exploratory descriptive paired bootstrap, specified after an interim 48-night look, before full-cohort results. Source-person keys are resampled together across sensor views. This describes uncertainty under within-cohort resampling; it cannot establish a causal sensor difference.",
            "source_result_sha256":hashlib.sha256(a.results.read_bytes()).hexdigest(),"draws":5000,"seed":5120526,
            "source_person_keys":len(counts),"metrics":metrics}
    a.output.write_bytes((json.dumps(result,indent=2,allow_nan=False)+"\n").encode())
    print(json.dumps({k:v["descriptive_paired_pressure_minus_thermal"] for k,v in metrics.items()}))


if __name__=="__main__":
    main()
