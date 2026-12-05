"""Join already-produced paired and native probabilities on exactly the same source clock. No new inference."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from evaluate_views import MODES, logical, require, sha


def summarize(y,p,n,cutoff):
    delta=n.astype(np.float64)-p.astype(np.float64)
    prior=p>=cutoff
    now=n>=cutoff
    return {"common_centers":len(y),"common_known_positive":int((y==1).sum()),"identical_float32_probabilities":int((p==n).sum()),
            "mean_absolute_probability_change":float(np.abs(delta).mean()),"median_absolute_probability_change":float(np.median(np.abs(delta))),
            "p95_absolute_probability_change":float(np.percentile(np.abs(delta),95)),"maximum_absolute_probability_change":float(np.abs(delta).max()),
            "paired_positive_native_negative":int((prior&~now).sum()),"paired_negative_native_positive":int((~prior&now).sum()),
            "paired_true_positives":int((prior&(y==1)).sum()),"native_true_positives":int((now&(y==1)).sum()),
            "paired_false_positives":int((prior&(y==0)).sum()),"native_false_positives":int((now&(y==0)).sum())}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("native-results","native-private","paired-scores","paired-inputs","output"):
        p.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args()
    data=json.loads(a.native_results.read_bytes())
    groups={m:[] for m in MODES}
    nights=[]
    for r in data["records"]:
        rid=r["record_id"]
        left=a.paired_scores/"receipts"/(rid+".json")
        if not left.is_file() or not all(r["views"][k].get("outcome") for k in MODES):
            continue
        pair=json.loads(left.read_bytes())
        raw=a.paired_scores/"private_predictions"/(rid+".npz")
        require(pair["status"]=="SCORED" and pair["record_id"]==rid and sha(raw)==pair["private_prediction_package_sha256"],"primary paired identity")
        original=a.paired_inputs/(rid+".npz")
        require(sha(original)==pair["paired_input_sha256"],"paired input bytes")
        with np.load(original,allow_pickle=False) as datafile:
            require(logical(datafile["x_pressure"],"<f4")==r["views"]["Pressure"]["exposure"]["normalized_four_channels_float32le_sha256"]
                    and logical(datafile["thermal_flow"],"<f4")==r["views"]["Thermistor"]["exposure"]["per_channel_normalized_sha256"][0],
                    "identical pressure four-channel array and thermal airflow")
        row={"record_id":rid,"person_group_id":r["person_group_id"],"modes":{}}
        with np.load(raw,allow_pickle=False) as z:
            starts,y=z["starts"],z["y"]
            require(len(y)==r["both_views_common_known"] and int(y.sum())==r["both_views_common_positive"],"common mask independent")
            for m,col in zip(MODES,("pressure","thermal")):
                outcome=r["views"][m]["outcome"]
                f=a.native_private/rid/(m+".predictions.npz")
                require(outcome["checkpoint_sha256"]==pair["checkpoint_sha256"] and outcome["threshold"]==pair["threshold"] and
                        sha(f)==outcome["private_prediction_file_sha256"] and pair["probability_float32_sha256"][col]==logical(z[col],"<f4"),"same fixed model")
                with np.load(f,allow_pickle=False) as n:
                    ids=np.searchsorted(n["starts"],starts)
                    require(np.array_equal(n["starts"][ids],starts) and np.array_equal(n["y"][ids],y),"same time and labels")
                    native=n["p"][ids]
                row["modes"][m]=summarize(y,z[col],native,pair["threshold"])
                groups[m].append((y,z[col],native))
        nights.append(row)
    result={"status":"COMPLETE_FOR_AVAILABLE_INTERSECTION","native_result_sha256":hashlib.sha256(a.native_results.read_bytes()).hexdigest(),
            "scored_nights_with_both_runs":len(nights),
            "matched_scope":"Compared full original paired pressure four-channel bytes and thermal airflow against the native logical input SHA-256. Same source clocks, labels, weights and cutoff. Thermal uses its own joint-validity normalization for companions in the native analysis. Inference batch boundaries can differ.",
            "aggregate":{m:summarize(*(np.concatenate(v) for v in zip(*groups[m])),0.519871711730957) for m in MODES if groups[m]},
            "records":nights}
    a.output.write_bytes((json.dumps(result,indent=2,allow_nan=False)+"\n").encode())
    print(json.dumps({"nights":len(nights),"aggregate":result["aggregate"]}))


if __name__=="__main__":
    main()
