"""Reconcile all window counts and compute the paired night-level uncertainty."""
import json
from collections import Counter
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent


def read(p):
    return json.loads(p.read_bytes())


def main():
    data=read(HERE/"results.json")
    existing=read(HERE.parent/"isleeps_extension/event_type_results.json")
    roster=read(HERE.parent/"india_roster/results.json")
    athens=read(HERE.parent/"athens_reference_support/sensitivity.json")
    assert data["independent_graph_and_overlap_checks"] and existing["groups"]["hypopnea_only"]["common_known_positive"]==22690
    nightly={r["record_id"]:r for r in existing["records"]}
    all_nights={r["record_id"]:r for r in roster["records"]}
    assert set(all_nights)==set(nightly)=={r["record_id"] for r in data["records"]}
    valid=[r for r in data["records"] if "lags" in r]
    assert len(data["records"])==95 and len(valid)==94 and sum(r["status"]=="scored" for r in valid)==83
    status=Counter(r["oxygen_status"] for r in valid)
    kinds=sum((Counter(r["worksheet_event_names"]) for r in valid),Counter())
    out=dict(registered_release_ids=95,canonical_nights=94,scored_nights=83,unique_source_held=11,pilot_nights_separate=5,
             oxygen_table_status=dict(status),worksheet_mark_names=dict(kinds),native_hypopneas=sum(r["native_hypopneas"] for r in valid),lags={})
    rng=np.random.default_rng(28810)
    draws=rng.multinomial(len(valid),np.full(len(valid),1/len(valid)),size=5000)
    for lag in ("0","10","20"):
        summary={}
        group_keys=sorted({k for r in valid for k in r["lags"][lag]["events"]}|{k for r in valid for k in r["lags"][lag]["windows"]})
        for r in valid:
            w=r["lags"][lag]["windows"]
            for c in w.values():
                assert c["known"]>=c["scored"]==sum(c[k] for k in ("both_fn","both_tp","pressure_only_tp","thermal_only_tp"))
            assert sum(r["lags"][lag]["events"].values())==r["native_hypopneas"]
            if r["status"]=="scored":
                prior=nightly[r["record_id"]]["groups"]["hypopnea_only"]
                assert sum(c["scored"] for c in w.values())==prior["common_known_positive"]
                for k in ("both_tp","both_fn","pressure_only_tp","thermal_only_tp"):
                    assert sum(c[k] for c in w.values())==prior[k]
            else:
                assert sum(c["scored"] for c in w.values())==0
        for g in group_keys:
            keys=("known","scored","both_tp","pressure_only_tp","thermal_only_tp","both_fn")
            arr=np.asarray([[r["lags"][lag]["windows"].get(g,{}).get(k,0) for k in keys] for r in valid],dtype=np.int64)
            known,total,both,po,to,fn=map(int,arr.sum(axis=0))
            val=dict(source_hypopneas=sum(r["lags"][lag]["events"].get(g,0) for r in valid),
                     known_positive=known,scored_positive=total,contributing_scored_nights=int(np.sum(arr[:,1]>0)),
                     both_tp=both,pressure_only_tp=po,thermal_only_tp=to,both_fn=fn,
                     pressure_tp=both+po,thermal_tp=both+to,
                     pressure_recall=(both+po)/total if total else None,thermal_recall=(both+to)/total if total else None,
                     delta_pp=100*(po-to)/total if total else None)
            if lag=="10" and g=="ge4":
                den=draws@arr[:,1]
                ok=den>0
                diff=100*((draws@(arr[:,3]-arr[:,4]))[ok])/den[ok]
                val.update(draws=5000,undefined_replicates=int((~ok).sum()),paired_night_percentile_95_pp=np.quantile(diff,[.025,.975]).tolist())
            summary[g]=val
        out["lags"][lag]=summary
        assert sum(v["scored_positive"] for v in summary.values())==22690
        assert sum(v["pressure_tp"] for v in summary.values())==9517 and sum(v["thermal_tp"] for v in summary.values())==7010
    out["athens_original_attached_ge4"]=athens["oxygen"]["ge4"]
    out["new_original_nights"]=out["existing_record_repairs"]=out["new_training_admissions"]=0
    (HERE/"summary.json").write_bytes((json.dumps(out,indent=2,allow_nan=False)+"\n").encode())
    print({lag:out["lags"][lag]["ge4"] for lag in ("0","10","20")})


if __name__=="__main__":
    main()
