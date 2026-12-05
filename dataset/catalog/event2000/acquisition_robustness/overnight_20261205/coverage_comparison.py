"""Quantify how a recording-level coverage selection changes representativeness, keeping H64 fixed."""
import argparse
from collections import Counter
import json
from pathlib import Path

def read(path):return json.loads(path.read_bytes())
def metrics(cm):
    tn,fp,fn,tp=[cm[k] for k in ("tn","fp","fn","tp")]
    return {"tn":tn,"fp":fp,"fn":fn,"tp":tp,"conditional_recall":tp/(tp+fn) if tp+fn else None,
            "positive_f1":2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None}
def band(x):
    if x<.50:return "below_50"
    if x<.70:return "50_to_below_70"
    if x<.80:return "70_to_below_80"
    return "80_or_more"
def summarize(rows):
    sections={}
    for level in ["all","below_50","50_to_below_70","70_to_below_80","80_or_more"]:
        sub=[r for r in rows if r["geometry"] and (level=="all" or band(r["joint_valid"]/r["geometry"])==level)]
        scored=[r for r in sub if r["model"] is not None]
        pooled={}
        for sensor in ["pressure","thermal"]:
            cm=Counter()
            for r in scored:cm.update({k:r["model"][sensor][k] for k in ["tp","tn","fp","fn"]})
            pooled[sensor]=metrics(cm) if scored else None
        sections[level]={"measurement_evaluable_nights":len(sub),"model_scored_nights":len(scored),
            "geometric_contexts":sum(r["geometry"] for r in sub),"joint_valid_contexts":sum(r["joint_valid"] for r in sub),
            "geometric_known_positive_on_measured_nights":sum(r["known_positive"] for r in sub) if all(r["known_positive"] is not None for r in sub) else None,
            "common_known_positives_on_measured_nights":sum(r["common_positive"] for r in sub),
            "conditional_on_common_known_model_windows":pooled}
    return sections
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--athens",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    a=p.parse_args();ath=read(a.athens);rows=[]
    for r in ath["records"]:
        if "counts" not in r:continue
        rows.append({"geometry":r["geometric_windows"],"joint_valid":r["counts"]["common"]["valid_windows"],"known_positive":r.get("known_positive_geometric"),
                     "common_positive":r["counts"]["common"]["known_positive"],"model":r.get("metrics")})
    summary=summarize(rows)
    assert sum(summary[s]["measurement_evaluable_nights"] for s in summary if s!="all")==len(rows)
    result={"source":"Athens PSG-Audio","roster":ath["roster_nights"],"measurement_not_verifiable_in_this_coverage_table":ath["roster_nights"]-len(rows),
        "definition":"Joint fraction of geometric contexts with valid 80-second inputs for both sensors. Measured before gating by label or model outcome.",
        "interpretation":"The familiar 70% and 80% lines are descriptive strata; this is not a threshold optimization. All registered nights remain in the main evaluation flow. Metrics use identical common known centers.",
        "by_recording_coverage":summary}
    a.output.write_bytes((json.dumps(result,indent=2,allow_nan=False)+"\n").encode())
if __name__=="__main__":main()
