"""Aggregate native ADC endpoint exposure and conditional frozen predictions with the identical scored roster."""
import argparse
import importlib.util
from pathlib import Path

import numpy as np

from prepare_extension import arrsha,check,jsonread,save,sha


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ["results","source-rails","private-rails","scored","pair-runtime","frozen-runtime","output"]:
        p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    report=jsonread(a.results); verified=jsonread(a.source_rails)
    check(report["status"]=="complete" and verified["fixed_roster_sha256"]==report["roster_sha256"],"completed, source-bound frozen roster required")
    spec=importlib.util.spec_from_file_location("pair_runtime",a.pair_runtime)
    pair=importlib.util.module_from_spec(spec); spec.loader.exec_module(pair); mod=pair.runtime(a.frozen_runtime)
    levels=["neither","pressure_only","thermal_only","both"]
    rec={r["record_id"]:r for r in verified["records"]}
    fixed=[r["record_id"] for r in report["records"] if r["status"]=="scored"]
    tables={}; native={}
    for sens in pair.SENSORS:
        native[sens]={}
        for sec in [1,10]:
            totals=[x for rid in fixed for x in [rec[rid]["source_endpoints"][sens][str(sec)]]]
            native[sens][str(sec)]={"records_any_run":sum(sum(v["runs"] for v in x.values())>0 for x in totals),
                "runs_by_side":{s:sum(x[s]["runs"] for x in totals) for s in ["upper","lower"]},
                "seconds":sum(v["seconds"] for x in totals for v in x.values()),
                "longest_run_seconds":max((v["longest_seconds"] for x in totals for v in x.values()),default=None)}
    loaded=[]
    for rid in fixed:
        detail=jsonread(a.scored/(rid+".json"))
        pred=a.scored/"private_predictions"/(rid+".npz"); idx=a.private_rails/(rid+".npz")
        check(sha(idx)==rec[rid]["masks_sha256"] and sha(pred)==detail["scores_file_sha256"] and
              detail["common_starts_sha256"]==rec[rid]["common_starts_sha256"] and
              detail["common_targets_sha256"]==rec[rid]["common_targets_sha256"],"same model/scored-source window masks")
        with np.load(idx,allow_pickle=False) as z: masks={k:z[k] for k in z.files}
        with np.load(pred,allow_pickle=False) as z: scores={k:z[k] for k in z.files}
        check(arrsha(scores["targets"],"i1")==detail["common_targets_sha256"],"scored truth")
        loaded.append((rid,masks,scores))
    for sec in [1,10]:
        for domain in ["input","center"]:
            key=f"rail_{sec}s_{domain}"; out={}
            for code,name in enumerate(levels):
                ys=[]; prs={s:[] for s in pair.SENSORS}; geom_n=0; nn=0; pos_n=0
                for rid,masks,scores in loaded:
                    take=masks[key]==code; y=scores["targets"][take]
                    truth=rec[rid]["groups"][key][name]
                    check(len(y)==truth["supervised"] and int(y.sum())==truth["positive"],"source exposure denominator")
                    geom_n+=truth["geometry"]; nn+=int(len(y)>0); pos_n+=int(np.any(y==1))
                    ys.append(y)
                    for sensor in pair.SENSORS:prs[sensor].append(scores[sensor][take])
                yy=np.concatenate(ys)
                vals={s:pair.stats(mod,yy,np.concatenate(prs[s])) for s in pair.SENSORS} if len(yy) else None
                out[name]={"geometric_windows":geom_n,"supervised_windows":len(yy),"positive_windows":int(yy.sum()),
                    "nights_with_supervised_window":nn,"nights_with_positive_window":pos_n,"sensor_metrics":vals,
                    "pressure_minus_thermal":pair.delta(vals["pressure"],vals["thermal"]) if vals else None}
            check(sum(g["supervised_windows"] for g in out.values())==report["groups"]["all"]["source_coverage"]["common"]["known"],
                  "groups must partition all scored centers")
            tables[key]=out
    save(a.output,{"status":"complete","source_rail_report_sha256":sha(a.source_rails),"frozen_report_sha256":sha(a.results),
        "fixed95_sha256":report["roster_sha256"],"protocol_sha256":verified["protocol_sha256"],"scored_nights":len(fixed),
        "native_endpoint_runs":native,"exposure_and_performance":tables,
        "scope":"Exact native EDF digital boundaries, not independent equipment-failure labels. The four exposure groups partition the same pair-comparable scored patient windows. Very small positive counts are retained; input and center conditions are distinct, overlapping views of the same records."})
    print("Complete endpoint analysis",len(fixed))


if __name__=="__main__":
    main()
