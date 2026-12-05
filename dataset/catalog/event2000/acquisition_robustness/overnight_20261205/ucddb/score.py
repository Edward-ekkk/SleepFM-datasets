"""Use the registered Dublin reader with the frozen H64 model and verified per-night gate."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

import numpy as np

FAMILIES=("apnea_only","hypopnea_only","both","cross_family_adjacent")

def load(p):
    return json.loads(p.read_bytes())

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def arr(a,t):
    return hashlib.sha256(np.asarray(a,dtype=t).tobytes()).hexdigest()

def ratio(a,b):
    return a/b if b else None

def metrics(y,p,cut,rt):
    cm=np.bincount(y.astype(np.int64)*2+(p>=cut),minlength=4)
    m=rt.metric(cm)
    m["average_precision"]=rt.average_precision(y,p)
    return m

def family_report(code,p,cut):
    out={}
    for i,name in enumerate(FAMILIES,1):
        m=code==i
        n=int(m.sum());tp=int((p[m]>=cut).sum())
        out[name]=dict(positive_windows=n,detected_windows=tp,recall=ratio(tp,n))
    return out

def run(a):
    here=Path(__file__).resolve().parent
    protocol=load(here/"protocol.json");rows=load(here/"roster.json")
    gate=load(here/"training_gate.json")
    assert gate["roster_sha256"]==sha(here/"roster.json") and rows["protocol_sha256"]==sha(here/"protocol.json")
    assert gate["model_manifest_sha256"]==protocol["training_manifest_sha256"] and (gate["fitted_nights"],gate["additional_visits"])==(6173,122)
    gates={r["record_key"]:r for r in gate["records"]}
    assert set(gates)=={r["record_key"] for r in rows["records"]} and len(gates)==25
    sys.path.insert(0,str(a.dataset.resolve()))
    from experiment_ready.reader import WindowDataset
    spec=importlib.util.spec_from_file_location("frozen_runtime",a.runtime)
    rt=importlib.util.module_from_spec(spec);spec.loader.exec_module(rt)
    assert sha(a.runtime)=="85149f8754f5074b36e210bfc33d33e47fe9bbde26935f93fed0e113a03dcc21"
    assert rt.CHECKPOINT==protocol["checkpoint_sha256"] and rt.THRESHOLD==protocol["threshold"]
    if a.local_receipt:
        sys.path.insert(0,str(here.parent/"isleeps"))
        from evaluate_pairs import local_frozen_prediction
        predict=local_frozen_prediction(rt,a.model,load(a.local_receipt))
    else:
        predict=rt.init_frozen(a.model)
    reg=a.dataset/"experiment_ready/registry.jsonl"
    assert sha(reg)==rows["registry_sha256"]
    records=[];ps=[];ys=[];fs=[]
    for row in rows["records"]:
        rid,key=row["record_id"],row["record_key"];g=gates[key]
        assert (g["source_signal_sha256"],g["plan_sha256"])==(row["source_signal_sha256"],row["plan_sha256"])
        if not g["released"]:
            records.append(dict(record_id=rid,status="held_overlap_review"));continue
        assert g["unresolved"]==0 and g["distinct_starts"]>=2
        ds=WindowDataset(reg,dataset_id="UCDDB",person_ids=[key],mode="supervised",dataset_root=a.dataset)
        with np.load(a.private/(rid+".npz"),allow_pickle=False) as z:
            good=z["eligible"] & (z["labels"]>=0);y=z["labels"][good];fam=z["family"][good]
            assert arr(z["labels"],"i1")==row["all_target_sha256"] and arr(z["family"],"i1")==row["family_sha256"]
            starts=z["starts"][good]
            assert np.array_equal(y,ds.targets[0]) and np.array_equal(starts,ds.starts[0])
        assert arr(y,"i1")==row["eligible_targets_sha256"] and arr(starts,"<i8")==row["eligible_known_starts_sha256"]
        predictions=[]
        try:
            for j in range(0,len(ds),64):
                samples=[ds[k] for k in range(j,min(j+64,len(ds)))]
                assert np.array_equal([s[1] for s in samples],y[j:j+len(samples)])
                predictions.append(predict(np.stack([s[0] for s in samples])))
        finally:
            ds.close()
        p=np.concatenate(predictions)
        assert p.dtype==np.float32 and p.shape==y.shape and np.isfinite(p).all() and np.all((p>=0)&(p<=1))
        m=metrics(y,p,rt.THRESHOLD,rt);family=family_report(fam,p,rt.THRESHOLD)
        assert sum(r["detected_windows"] for r in family.values())==m["tp"]
        np.save(a.private/(rid+".scores.npy"),p,allow_pickle=False)
        records.append(dict(record_id=rid,status="scored",metrics=m,families=family,all_known_positive=row["known_positive"],
            detected_over_all_known_positive=ratio(m["tp"],row["known_positive"]),probabilities_sha256=arr(p,"<f4")))
        ps.append(p);ys.append(y);fs.append(fam)
    y,p,f=np.concatenate(ys),np.concatenate(ps),np.concatenate(fs)
    m=metrics(y,p,rt.THRESHOLD,rt)
    keys=("geometric_windows","known_centers","unknown_centers","eligible_known","known_positive","eligible_positive","known_positive_lost_bad_oxygen","known_positive_lost_other_input")
    total={k:sum(r[k] for r in rows["records"] if gates[r["record_key"]]["released"]) for k in keys}
    assert total["eligible_known"]==len(p) and total["eligible_positive"]==m["tp"]+m["fn"]
    assert total["known_positive"]==total["eligible_positive"]+total["known_positive_lost_bad_oxygen"]+total["known_positive_lost_other_input"]
    out=dict(registered_nights=25,scored_nights=len(ys),exposure_scored_nights=total,metrics_scored=m,
             families_scored=family_report(f,p,rt.THRESHOLD),positive_coverage=ratio(total["eligible_positive"],total["known_positive"]),
             detected_over_all_known_positive=ratio(m["tp"],total["known_positive"]),records=records,gate_sha256=sha(here/"training_gate.json"),
             roster_sha256=sha(here/"roster.json"),checkpoint_sha256=rt.CHECKPOINT,threshold=rt.THRESHOLD,
             new_public_originals=0,existing_record_repairs=0,new_training_admissions=0)
    a.output.write_bytes((json.dumps(out,indent=2,allow_nan=False)+"\n").encode())
    print("Scored",len(ys),"of 25:",m["tp"],"of",total["known_positive"],"known positive centers")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("dataset","private","runtime","model","output"):
        p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--local-receipt",type=Path)
    run(p.parse_args())
