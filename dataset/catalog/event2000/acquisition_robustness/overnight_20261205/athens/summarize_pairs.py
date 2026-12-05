"""Recheck private score vectors, pool matched centers and bootstrap by source person key."""
import argparse
from collections import Counter, defaultdict
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np

def read(p):
    return json.loads(p.read_bytes())
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def array_sha(x,dtype):
    return hashlib.sha256(np.asarray(x,dtype=dtype).tobytes()).hexdigest()

def summarize(completed,lib,mod,draws):
    if not completed:return {"scored_nights":0}
    ids=[r[0]["record_id"] for r in completed];people=[r[0]["person_group_id"] for r in completed]
    unique,clusters=np.unique(people,return_inverse=True);n=len(unique)
    labels=np.concatenate([r[1] for r in completed])
    scores={s:np.concatenate([r[j] for r in completed]) for j,s in [(2,"pressure"),(3,"thermal")]}
    membership=np.concatenate([np.full(len(r[1]),c) for r,c in zip(completed,clusters)])
    cutoff=mod.THRESHOLD
    m={s:lib.stats(mod,labels,v) for s,v in scores.items()}
    result={"scored_nights":len(ids),"distinct_source_person_keys":n,"common_known":len(labels),"common_positive":int(labels.sum()),"metrics":m,
            "pressure_minus_thermal":lib.delta(m["pressure"],m["thermal"]),"paired_true_positive_net":m["pressure"]["tp"]-m["thermal"]["tp"],
            "paired_false_positive_net":m["pressure"]["fp"]-m["thermal"]["fp"]}
    sign=Counter();macro=[]
    for obj,y,p,t in completed:
        if y.sum():
            d=(int(((p>=cutoff)&(y==1)).sum())-int(((t>=cutoff)&(y==1)).sum()))/int(y.sum())
            macro.append(d);sign["higher" if d>0 else "lower" if d<0 else "equal"]+=1
        else:sign["undefined_no_common_positive"]+=1
    result.update(nightly_recall_directions=sign,unweighted_mean_defined_night_recall_difference=float(np.mean(macro)) if macro else None)
    if n<2 or draws==0:return result
    rng=np.random.default_rng(27842)
    weights=np.stack([np.bincount(x,minlength=n) for x in rng.integers(0,n,size=(draws,n))])
    boot={}
    for s in scores:
        predicted=scores[s]>=cutoff
        cm=np.bincount(membership*4+labels.astype(int)*2+predicted,minlength=4*n).reshape(n,4)
        tn,fp,fn,tp=(weights@cm).T
        with np.errstate(invalid="ignore",divide="ignore"):
            f1=2*tp/(2*tp+fp+fn);sensitivity=tp/(tp+fn)
        # Sorting once per sensor preserves tied probabilities, with all people resampled jointly.
        order=np.argsort(-scores[s],kind="stable");sortscore=scores[s][order];ys=labels[order];grp=membership[order]
        ends=np.r_[np.flatnonzero(sortscore[1:]!=sortscore[:-1]),len(sortscore)-1]
        aps=[]
        for w in weights:
            win=w[grp]
            pos=np.cumsum(win*ys)[ends];count=np.cumsum(win)[ends]
            newpos=np.diff(np.r_[0,pos])
            precisions=np.divide(pos,count,out=np.zeros(len(pos),dtype="f8"),where=count>0)
            aps.append(float(np.sum(newpos*precisions)/pos[-1]) if pos[-1]>0 else np.nan)
        boot[s]={"sensitivity":sensitivity,"positive_f1":f1,"average_precision":np.asarray(aps)}
    boot["pressure_minus_thermal"]={k:boot["pressure"][k]-boot["thermal"][k] for k in boot["pressure"]}
    def ci(x):
        valid=x[np.isfinite(x)]
        return {"defined_draws":len(valid),"interval":np.percentile(valid,[2.5,97.5]).tolist() if len(valid) else None}
    result["paired_cluster_bootstrap"]={"draws":draws,"seed":27842,"unit":"source person key",
            "intervals":{s:{k:ci(v) for k,v in metrics.items()} for s,metrics in boot.items()}}
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ["roster","gate","prepared","scored","output","frozen-runtime","pair-runtime"]:
        p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--draws",type=int,default=2000);a=p.parse_args()
    if not 0<=a.draws<=10000:raise ValueError("bootstrap draw count")
    sp=importlib.util.spec_from_file_location("pair_eval",a.pair_runtime);lib=importlib.util.module_from_spec(sp);sp.loader.exec_module(lib)
    mod=lib.runtime(a.frozen_runtime)
    assert sha(a.pair_runtime)=="f5e880a57143448549a89d38557ec8306b9afdc9c7cad3dfddfa683aa164af13"
    frame=read(a.roster)["records"];gate=read(a.gate);gr={x["record_id"]:x for x in gate["records"]}; assert set(gr)=={r["record_id"] for r in frame}
    gatecounts=Counter(); categories=Counter();prepcounts=Counter();rows=[];completed=[]
    coverage=defaultdict(Counter)
    for r in frame:
        rid=r["record_id"];g=gr[rid];gatecounts[g["status"]]+=1
        assert g["source_signal_sha256"]==r["source_signal_sha256"]
        prep=a.prepared/"receipts"/(rid+".json"); score=a.scored/"receipts"/(rid+".json")
        src=read(prep) if prep.is_file() else {}; status=src.get("status","PENDING");prepcounts[status]+=1
        outcome="PENDING"
        item={"record_id":rid,"person_group_id":r["person_group_id"],"binding":r["source_signal_sha256"],"gate_status":g["status"],
              "gate_release":bool(g["release_for_frozen_inference"]),"preparation_status":status}
        if "pair" in src:
            pair=src["pair"];item.update(geometric_windows=pair["geometric_windows"],counts=pair["counts"])
            for ss,v in pair["counts"].items():coverage[ss].update(v)
            coverage["all"]["geometric_windows"]+=pair["geometric_windows"]
        if score.exists():
            assert status=="PAIR_READY" and g["release_for_frozen_inference"] and g["fitted_and_extra_unresolved_waveform_alerts"]==0
            s=read(score);assert s["record_id"]==rid and s["checkpoint_sha256"]==mod.CHECKPOINT and s["threshold"]==mod.THRESHOLD
            raw=a.scored/"private_predictions"/(rid+".npz");assert sha(raw)==s["private_prediction_package_sha256"]
            with np.load(raw,allow_pickle=False) as z:y=z["y"];pressure=z["pressure"];thermal=z["thermal"];starts=z["starts"]
            assert array_sha(starts,"<i8")==s["common_starts_sha256"] and array_sha(y,"i1")==s["common_targets_sha256"]
            for col,v in [("pressure",pressure),("thermal",thermal)]:
                assert array_sha(v,"<f4")==s["probability_float32_sha256"][col] and lib.stats(mod,y,v)==s["window_metrics"][col]
            item.update(metrics=s["window_metrics"],common_starts_sha256=s["common_starts_sha256"],common_targets_sha256=s["common_targets_sha256"],
                        probability_float32_sha256=s["probability_float32_sha256"],known_positive_geometric=s["known_positive_geometric"],
                        source_marked_geometric=s["source_marked_geometric"],known_geometric=s["known_geometric"])
            completed.append((r,y,pressure,thermal));outcome="SCORED"
        elif not g["release_for_frozen_inference"]:outcome="TRAINING_GATE_"+g["status"]
        elif status!="PAIR_READY":outcome=status
        item["outcome"]=outcome;categories[outcome]+=1;rows.append(item)
    original_pilot={"00001611-100507","00001693-100507"}
    output={"roster_nights":len(frame),"roster_sha256":sha(a.roster),"training_manifest_sha256":mod.TRAIN_MANIFEST,"training_gate_snapshot_sha256":sha(a.gate),
            "checkpoint_sha256":mod.CHECKPOINT,"threshold":mod.THRESHOLD,"coverage_counting_scope":"All native pair rebuilds with counts, including training-held and no-common nights; inference metrics use only released common-known rows.",
            "gate_status":gatecounts,"preparation_status":prepcounts,"night_outcomes":categories,"reconstructed_exposure":coverage,
            "primary_all":summarize(completed,lib,mod,a.draws),
            "expansion_excluding_two_previous_pilot_nights":summarize([s for s in completed if s[0]["record_id"] not in original_pilot],lib,mod,0),
            "records":rows}
    a.output.write_text(json.dumps(output,indent=2,allow_nan=False)+"\n",encoding="utf8")
    print(json.dumps({k:output[k] for k in ["roster_nights","night_outcomes","preparation_status"]}))
if __name__=="__main__":
    main()
