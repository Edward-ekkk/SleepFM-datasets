"""Check independent local prediction runs and build the public aggregate verification record."""
import argparse
from pathlib import Path
from build_pairs import ensure,load,sha,write


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ["first","replay","output"]:
        p.add_argument("--"+key,required=True,type=Path)
    a=p.parse_args()
    x,y=load(a.first),load(a.replay)
    ensure(x["status"]=="complete" and x==y and sha(a.first)==sha(a.replay),"different complete results")
    rows=x["roster"]
    total={k:sum(r["current_minus_historic_thermal_confusion"][k] for r in rows) for k in ["tn","fp","fn","tp"]}
    nightly=[{"record_id":r["record_id"],"positive_windows":r["metrics"]["pressure"]["positive_windows"],
              "thermal_probability_hash_matches_old_gpu":r["old_thermal_probabilities_reproduced_exactly"],
              "local_minus_historic_thermal_counts":r["current_minus_historic_thermal_confusion"],
              "paired_pressure_minus_thermal_true_positives":r["metrics"]["pressure"]["tp"]-r["metrics"]["thermal"]["tp"],
              "paired_pressure_minus_thermal_false_positives":r["metrics"]["pressure"]["fp"]-r["metrics"]["thermal"]["fp"]} for r in rows]
    write(a.output,{"status":"PASS","comparison":"Two complete runs on the same GPU in distinct processes, including both sensors",
         "report_sha256":sha(a.first),"second_report_sha256":sha(a.replay),"same_device_full_reports_and_prediction_digests_exact":True,
         "old_4090_probability_hash_matches_out_of_five":sum(r["old_thermal_probabilities_reproduced_exactly"] for r in rows),
         "local_minus_historic_thermal_confusion":total,"by_night":nightly,
         "scope":"Historical and local hardware/CUDA toolchains differ. Aggregate differences cannot reconstruct per-window disagreement counts. The paired comparison always evaluated both sensors on the same local GPU."})


if __name__=="__main__":
    main()
