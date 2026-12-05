"""Recheck every scored comparison from the registered arrays and the saved score vectors."""
import argparse
import json
from pathlib import Path
import numpy as np
from sklearn.metrics import average_precision_score, confusion_matrix, f1_score

HERE = Path(__file__).resolve().parent


def check(y, s, item, cutoff):
    predictions=s>=cutoff
    counts=confusion_matrix(y,predictions,labels=[0,1]).ravel()
    assert counts.tolist()==[item[k] for k in ("tn","fp","fn","tp")]
    assert len(y)==item["windows"] and int(np.sum(y))==item["positive_windows"]
    ap = average_precision_score(y,s) if y.any() else None
    f1 = f1_score(y,predictions) if (y.any() or predictions.any()) else None
    sensitivity = (predictions & y).sum()/y.sum() if y.any() else None
    for name,val in (("average_precision",ap),("positive_f1",f1),("recall",sensitivity)):
        assert (val is None and item[name] is None) or (val is not None and np.isclose(val,item[name],atol=1e-12))


def run(dataset,scores):
    r=json.loads((HERE/"results.json").read_bytes())
    rows=[json.loads(s) for s in (dataset/"experiment_ready/additional_v1/registry.jsonl").read_bytes().splitlines()]
    reg={v["record_id"]:v for v in rows if v["dataset_id"]=="PSG_IPA" and v["task"]=="Resp_events"}
    assert len(reg)==len(r["records"])==5
    groups=[]
    with np.load(scores,allow_pickle=False) as f:
        assert set(f.files)==set(reg)
        for v in r["records"]:
            key=v["record_id"]
            row=reg[key]
            with np.load(dataset/row["plan_path"],allow_pickle=False) as p:
                fields={ref["reference"]:p[ref["array_prefix"]+"respiratory_target"] for ref in row["references"]}
            known=np.logical_and.reduce([a>=0 for a in fields.values()])
            groups.append(({k:t[known]==1 for k,t in fields.items()},f[key][known],v))
    groups.append(({k:np.concatenate([d[k] for d,s,v in groups]) for k in groups[0][0]},
                   np.concatenate([s for d,s,v in groups]),r["pooled"]))
    for d,s,v in groups:
        ref1=np.array([d["manual:"+str(i)] for i in range(1,13)])
        ref2=np.array([d["semiauto:"+str(i)] for i in range(1,13)])
        m,a=ref1.sum(axis=0)>6,ref2.sum(axis=0)>6
        for ref,mode in ((m,"manual"),(a,"assisted")):
            check(ref,s,v["majority"][mode],r["threshold"])
        for i,reader in enumerate(v["readers"]):
            assert reader["reader"]==i+1
            check(ref1[i],s,reader["manual"],r["threshold"])
            check(ref2[i],s,reader["assisted"],r["threshold"])
        joint=np.histogram2d(m.astype(int),a.astype(int),bins=[[-.5,.5,1.5]]*2)[0]
        assert joint.flatten().tolist()==v["common_scored"]["manual_assisted_majority_00_01_10_11"]
        cube=v["common_scored"]["prefill_manual_assisted"]
        for x in (0,1):
            for j in (0,1):
                for k in (0,1):
                    assert cube[x][j][k]==int(((d["auto:0"]==x)&(ref1==j)&(ref2==k)).sum())
    for name in ("common_known","common_scored"):
        for field in ("windows","manual_assisted_majority_00_01_10_11","prefill_manual_assisted","six_vote_ties_manual_assisted"):
            assert np.array_equal(np.sum([v[name][field] for v in r["records"]],axis=0),r["pooled"][name][field])
    for v in r["records"]+[r["pooled"]]:
        for source in ("common_known","common_scored"):
            x=v[source]
            both=np.array(x["manual_assisted_majority_00_01_10_11"]).reshape(2,2)
            assert both.sum()==x["windows"]
            assert np.sum(x["prefill_manual_assisted"])==12*x["windows"]
            pos="all_known_positive" if source=="common_known" else "positive_windows"
            assert both[1,:].sum()==v["majority"]["manual"][pos] and both[:,1].sum()==v["majority"]["assisted"][pos]
    checks=dict(status="PASS", compared_per_night_and_pooled=6, majority_and_individual_metric_sets=6*26,
                sklearn_checks=["confusion matrix","positive F1","recall","average precision"],
                raw_annotation_pairs=sum(len(v["source_audit"]["files"]) for v in r["records"]),
                original_nights=5, newly_acquired=0, newly_repaired=0, new_training_admissions=0,
                known_masks_identical=all(v["source_audit"]["known_sleep_mask_identical_for_all_25"] for v in r["records"]))
    assert checks["raw_annotation_pairs"]==125 and checks["known_masks_identical"]
    (HERE/"verification.json").write_bytes((json.dumps(checks,indent=2)+"\n").encode())
    print(checks)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dataset",type=Path,required=True)
    p.add_argument("--scores",type=Path,required=True)
    a=p.parse_args()
    run(a.dataset,a.scores)
