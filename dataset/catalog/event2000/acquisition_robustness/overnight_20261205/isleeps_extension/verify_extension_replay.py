"""Compare complete source-checked inference runs, independent of which batch released a recording first."""
import argparse
from pathlib import Path
from prepare_extension import check,jsonread,sha,save


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ["results","first","second","output"]:
        p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args(); report=jsonread(a.results)
    ids=[r["record_id"] for r in report["records"] if r["status"]=="scored"]
    check(ids and report["canonical_denominator"]==95,"original patient roster")
    identical=[]
    for rid in ids:
        x = jsonread(a.first/(rid+".json")); y = jsonread(a.second/(rid+".json"))
        for name in ["fixed_roster_sha256","source_signal_sha256","source_plan_sha256","common_targets_sha256","common_starts_sha256",
                     "thermal_window_coverage","counts","model_sha256","threshold","analysis_protocol_sha256","scoring_code_sha256",
                     "probability_sha256","metrics","pressure_minus_thermal","switches"]:
            check(x[name]==y[name],f"second pass differs for {rid} {name}")
        for folder,row in [(a.first,x),(a.second,y)]:
            check(sha(folder/"private_predictions"/(rid+".npz"))==row["scores_file_sha256"],"private score archive checksum")
        identical.append({"record_id":rid,"probability_sha256":x["probability_sha256"],"common_targets_sha256":x["common_targets_sha256"]})
    save(a.output,dict(scope=report["status"],fixed95_sha256=report["roster_sha256"],canonical_denominator=95,
        scored_and_independently_replayed=len(ids),published_result_sha256=sha(a.results),all_compared_probabilities_and_labels_exact=True,
        all_nightly_metrics_exact=True,comparison="Independent local GPU processes with separate reads of the original EDF and XLSX; model and CPU source runtimes pinned in the run evidence. Per-batch gate receipts can differ while binding the same original recording.",
        records=identical))
    print(report["status"],len(ids),"identical")


if __name__=="__main__":
    main()
