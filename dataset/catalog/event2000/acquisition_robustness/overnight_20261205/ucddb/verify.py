"""Check frozen scores against the original event text, EDF clock and official source hashes."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

import numpy as np
import pyedflib
from sklearn.metrics import average_precision_score, confusion_matrix

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def load(path):
    return json.loads(path.read_bytes())

def center_target(mask,starts):
    centers=mask[starts[:,None]+np.arange(40,50)]
    return any_five(centers)

def any_five(centers):
    return np.logical_or.reduce([centers[:,i:i+5].all(axis=1) for i in range(6)])

def check(y,p,m,threshold):
    cm=confusion_matrix(y,p>=threshold,labels=[0,1]).ravel().tolist()
    assert cm==[m[k] for k in ("tn","fp","fn","tp")]
    assert np.isclose(average_precision_score(y,p),m["average_precision"],atol=1e-12,rtol=0)

def main():
    here=Path(__file__).resolve().parent
    parser=argparse.ArgumentParser(description=__doc__)
    for k in ("dataset","private","output"):
        parser.add_argument("--"+k,type=Path,required=True)
    a=parser.parse_args()
    roster=load(here/"roster.json");res=load(here/"results.json");gate=load(here/"training_gate.json")
    assert res["gate_sha256"]==sha(here/"training_gate.json") and res["roster_sha256"]==gate["roster_sha256"]==sha(here/"roster.json")
    raw=a.dataset/"raw/UCDDB";official=raw/"SHA256SUMS.txt"
    assert sha(official)==load(here/"official_checksums.json")["local_manifest_sha256"]
    hashes={name:d for d,name in (line.split() for line in official.read_text().splitlines() if line.strip())}
    results={r["record_id"]:r for r in res["records"]}
    gates={r["record_key"]:r for r in gate["records"]}
    count=Counter();total_y=[];total_p=[];checked=[]
    for row in roster["records"]:
        rid=row["record_id"];file=raw/(rid+".rec");txt=raw/(rid+"_respevt.txt")
        assert sha(file)==hashes[file.name]==row["raw_sha256"] and sha(txt)==hashes[txt.name]==row["raw_labels_sha256"]
        with pyedflib.EdfReader(str(file)) as edf:
            start=edf.getStartdatetime();origin=start.hour*3600+start.minute*60+start.second
            n=int(edf.getFileDuration())
        ap=np.zeros(n,bool);hy=ap.copy();uncertain=ap.copy()
        for line in txt.read_text().splitlines()[3:]:
            if not line.strip("\x1a \t"):
                continue
            h,m,s=map(int,line[:8].split(":"))
            lo=(3600*h+60*m+s-origin)%86400;hi=lo+int(line[26:34]);assert 0<=lo<hi<=n
            typ=line[10:18].strip()
            if typ in ("PB EVENT","POSSIBLE"):
                mask=uncertain
            elif typ in ("APNEA-C","APNEA-M","APNEA-O"):
                mask=ap
            elif typ in ("HYP-C","HYP-M","HYP-O"):
                mask=hy
            else:
                raise ValueError("Unexpected manual event code: "+typ)
            mask[lo:hi]=True;count[typ]+=1
        starts=np.arange(900,n-900-79,10,dtype=np.int64)
        ak,hk,y=(center_target(mask,starts) for mask in (ap,hy,ap|hy))
        known=~uncertain[starts[:,None]+np.arange(40,50)].any(axis=1)
        y=y.astype(np.int8);y[~known]=-1
        families=np.select([ak&~hk,hk&~ak,ak&hk,(y==1)&~ak&~hk],[1,2,3,4],default=0)
        families[y!=1]=0
        with np.load(a.private/(rid+".npz"),allow_pickle=False) as z:
            assert np.array_equal(starts,z["starts"]) and np.array_equal(y,z["labels"]) and np.array_equal(families,z["family"])
            valid=z["eligible"] & known
        assert len(starts)==row["geometric_windows"] and int((y==1).sum())==row["known_positive"]
        item=results[rid]
        if not gates[row["record_key"]]["released"]:
            assert item["status"]=="held_overlap_review"
            continue
        p=np.load(a.private/(rid+".scores.npy"),allow_pickle=False)
        assert hashlib.sha256(p.astype("<f4").tobytes()).hexdigest()==item["probabilities_sha256"]
        check(y[valid],p,item["metrics"],res["threshold"])
        for i,(k,v) in enumerate(item["families"].items(),1):
            assert k==("apnea_only","hypopnea_only","both","cross_family_adjacent")[i-1]
            selected=families[valid]==i
            assert (int(selected.sum()),int((p[selected]>=res["threshold"]).sum()))==(v["positive_windows"],v["detected_windows"])
        total_y.append(y[valid]);total_p.append(p);checked.append(rid)
    assert len(checked)==res["scored_nights"] and len(roster["records"])==res["registered_nights"]==25
    check(np.concatenate(total_y),np.concatenate(total_p),res["metrics_scored"],res["threshold"])
    out=dict(roster_sha256=sha(here/"roster.json"),result_sha256=sha(here/"results.json"),gate_sha256=res["gate_sha256"],
             original_files_matched_to_publisher=50,records_with_scores_independently_verified=len(checked),native_manual_event_rows=dict(count),
             independent_calculation="EDF start and original event text parsed on integer seconds, independent five-contiguous-second target test; scikit-learn confusion matrix and AP.",
             unique_source_records=25,new_training_admissions=0)
    a.output.write_bytes((json.dumps(out,indent=2)+"\n").encode())
    print("Verified",len(checked),"nights and",sum(count.values()),"original manual event-list rows.")

if __name__=="__main__":
    main()
