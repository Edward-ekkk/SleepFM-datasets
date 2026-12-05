"""Build a complete 95-record disposition with exact pooled probabilities and paired recording intervals."""
import argparse
from collections import Counter
import importlib.util
from pathlib import Path

import numpy as np

from prepare_extension import arrsha,check,jsonread,save,sha
from score_extension import read_gate


def filters(group,all_nights):
    if group=="all": return all_nights
    if group=="lt70":return [d for d in all_nights if d["receipt"]["thermal_window_coverage"]<.7]
    if group=="70_to_lt80":return [d for d in all_nights if .7<=d["receipt"]["thermal_window_coverage"]<.8]
    return [d for d in all_nights if d["receipt"]["thermal_window_coverage"]>=.8]


def paired_counts(array):
    tn,fp,fn,tp=array.T
    with np.errstate(divide="ignore",invalid="ignore"):
        return {"recall":tp/(tp+fn),"precision":tp/(tp+fp),"positive_f1":2*tp/(2*tp+fn+fp)}


def describe_group(batch,pair,mod,final):
    if not batch:return {"scored_nights":0}
    truth=np.concatenate([d["data"]["targets"] for d in batch])
    metrics={s:pair.stats(mod,truth,np.concatenate([d["data"][s] for d in batch])) for s in pair.SENSORS}
    center_counts={view:{k:sum(x["receipt"]["counts"][view][k] for x in batch)
                        for k in batch[0]["receipt"]["counts"][view]} for view in batch[0]["receipt"]["counts"]}
    pos=[d["receipt"] for d in batch if d["receipt"]["metrics"]["pressure"]["positive_windows"]>0]
    diffs=np.array([r["pressure_minus_thermal"]["sensitivity"] for r in pos],dtype=float)
    macro={s:float(np.mean([r["metrics"][s]["sensitivity"] for r in pos])) for s in pair.SENSORS} if pos else {}
    out=dict(scored_nights=len(batch),with_positives=len(pos),source_coverage=center_counts,pooled=metrics,
         pressure_minus_thermal=pair.delta(metrics["pressure"],metrics["thermal"]),
         pressure_minus_thermal_true_positives=metrics["pressure"]["tp"]-metrics["thermal"]["tp"],
         pressure_minus_thermal_false_positives=metrics["pressure"]["fp"]-metrics["thermal"]["fp"],
         equal_night_macro_recall_among_positive_nights=macro,
         per_night_recall_direction={"greater":int((diffs>0).sum()),"same":int((diffs==0).sum()),"less":int((diffs<0).sum())})
    by_sensor={s:np.array([[r["receipt"]["metrics"][s][k] for k in ["tn","fp","fn","tp"]] for r in batch],dtype=np.int64)
               for s in pair.SENSORS}
    if len(batch)>1 and pos:
        loo={s:paired_counts(m.sum(0,keepdims=True)-m)["recall"] for s,m in by_sensor.items()}
        contrast=loo["pressure"]-loo["thermal"]; finite=contrast[np.isfinite(contrast)]
        if len(finite):
            out["leave_one_night_out_pooled_recall_diff_range"]=[float(finite.min()),float(finite.max())]
    if final and len(batch)>=2 and pos:
        n=len(batch); rng=np.random.default_rng(42)
        weights=np.stack([np.bincount(indices,minlength=n) for indices in rng.integers(0,n,(10000,n))])
        sample={s:paired_counts(weights@cm) for s,cm in by_sensor.items()}
        ci={}
        for metric in ["recall","precision","positive_f1"]:
            vv=sample["pressure"][metric]-sample["thermal"][metric]
            vv=vv[np.isfinite(vv)]
            if vv.size:
                ci[metric]={"draws_defined":len(vv),"low":float(np.quantile(vv,.025)),"high":float(np.quantile(vv,.975))}
        out["paired_night_bootstrap_95_intervals"]=ci
    return out


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ["roster","native","gate","analysis-protocol","pair-runtime","frozen-runtime","scored","output"]:
        parser.add_argument("--"+key,type=Path,required=True)
    a=parser.parse_args()
    spec=importlib.util.spec_from_file_location("paired_runtime",a.pair_runtime)
    pair=importlib.util.module_from_spec(spec); spec.loader.exec_module(pair)
    mod=pair.runtime(a.frozen_runtime)
    fixed=jsonread(a.roster); registry=jsonread(a.native); gate=jsonread(a.gate)
    observed={r["record_id"]:r for r in registry["records"]}
    gate_rows=read_gate(gate,observed,sha(a.roster))
    gate_details={r.get("record_id") or r["record_key"].split(":")[-1]:r for r in gate["records"]}
    all_nights=[]; disposition=[]
    for r in fixed["records"]:
        rid=r["record_id"]; note=observed[rid]; public={"record_id":rid}
        if note["status"]!="source_verified":
            public.update(status="source_held",reasons=note.get("reasons",[note.get("reason")]),
                          adapter_issues=note.get("source_adapter_issues",[]),canonical_id=note.get("canonical_id"))
        elif rid not in gate_rows:
            row=gate_details.get(rid) or {}
            public.update(status="overlap_held" if gate["status"]=="COMPLETE" or row.get("terminal_hold") else "overlap_pending",
                disposition_detail=row.get("recording_level_status") or row.get("status") or row.get("hold_reason"),
                common_known=note["counts"]["common"]["known"])
        else:
            file=a.scored/(rid+".json")
            if not file.exists():
                public.update(status="released_pending_frozen_inference")
            else:
                receipt=jsonread(file)
                f=a.scored/"private_predictions"/(rid+".npz")
                check(sha(f)==receipt["scores_file_sha256"] and receipt["source_signal_sha256"]==gate_rows[rid]["source_signal_sha256"]
                       and receipt["analysis_protocol_sha256"]==sha(a.analysis_protocol),"stored receipt/probability input")
                with np.load(f,allow_pickle=False) as z:
                    d={k:z[k] for k in z.files}
                check(sha(a.roster)==receipt["fixed_roster_sha256"] and arrsha(d["targets"],"i1")==note["common_targets_sha256"]
                    and np.isin(d["targets"],[0,1]).all() and all(arrsha(d[s],"<f4")==receipt["probability_sha256"][s] for s in pair.SENSORS),
                    "frozen comparable source and predicted windows")
                for s in pair.SENSORS:
                    check(pair.stats(mod,d["targets"],d[s])==receipt["metrics"][s],"per-night score replay")
                public.update(status="scored",known=len(d["targets"]),positive=int(np.sum(d["targets"])),metrics=receipt["metrics"],
                    probability_sha256=receipt["probability_sha256"],source_plan_sha256=receipt["source_plan_sha256"],
                    thermal_window_coverage=receipt["thermal_window_coverage"],same_clock_counts=note["counts"])
                all_nights.append({"receipt":receipt,"data":d})
        disposition.append(public)
    statuses=Counter(v["status"] for v in disposition)
    final=gate["status"]=="COMPLETE" and not any(k.endswith("pending") or "pending_" in k for k in statuses)
    summary={"status":"complete" if final else "partial","canonical_denominator":len(fixed["records"]),"source":"iSLEEPS nonpilot NIMHANS",
          "model_checkpoint_sha256":mod.CHECKPOINT,"threshold":mod.THRESHOLD,"roster_sha256":sha(a.roster),"native_summary_sha256":sha(a.native),
          "overlap_gate_sha256":sha(a.gate),"protocol_sha256":sha(a.analysis_protocol),"disposition_counts":dict(statuses),
          "groups":{g:describe_group(filters(g,all_nights),pair,mod,final) for g in ["all","lt70","70_to_lt80","ge80"]},
          "records":disposition,"counting":"Existing source extension; new original recordings acquired=0. No new training admissions.",
          "interpretation":"All subject-night comparisons use identical manually referenced centers and companion channels within a single device environment; paired differences remain conditional on common valid windows, this stroke population and its clinical scoring protocol. Window totals are not patient counts."}
    save(a.output,summary)
    print(summary["status"],dict(statuses),flush=True)


if __name__=="__main__":
    main()
