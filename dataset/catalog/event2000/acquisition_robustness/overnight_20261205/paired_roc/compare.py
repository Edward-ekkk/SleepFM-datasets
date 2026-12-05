"""Matched-FPR comparisons of three frozen, hash-verified paired PSG evaluations."""
import argparse
import importlib.util
import json
from hashlib import sha256
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
SENSORS=("pressure","thermal")
def read(p):return json.loads(p.read_bytes())
def digest(p):return sha256(p.read_bytes()).hexdigest()
def array_hash(x,dtype):return sha256(np.asarray(x,dtype=dtype).tobytes()).hexdigest()

class NegativeQuantiles:
    """Store source-person membership and positive tie boundaries on the ordered negatives."""
    def __init__(self,labels,scores,owners):
        pools=[]
        for label in (0,1):
            idx=np.flatnonzero(labels==label)
            ids=idx[np.argsort(-scores[idx],kind="stable")]
            pools.append((-scores[ids],owners[ids]))
        (sn,self.negative_owners),(sp,self.positive_owners)=pools
        self.neg_lo=sn.searchsorted(sn);self.neg_hi=sn.searchsorted(sn,side="right")
        self.pos_lo=sp.searchsorted(sn);self.pos_hi=sp.searchsorted(sn,side="right")

    def recalls(self,weights,budgets):
        neg=np.r_[0,np.cumsum(weights[self.negative_owners])]
        pos=np.r_[0,np.cumsum(weights[self.positive_owners])]
        if not (neg[-1] and pos[-1]):return np.full(len(budgets),np.nan)
        crossing=np.searchsorted(neg[1:],(neg[-1]*budgets)//100,side="right")
        prev=neg[self.neg_lo[crossing]];tied=neg[self.neg_hi[crossing]]-prev
        fraction=(neg[-1]*budgets-100*prev)/(100*tied)
        above=pos[self.pos_lo[crossing]];at=pos[self.pos_hi[crossing]]-above
        return (above+fraction*at)/pos[-1]

def direct(labels,scores,budgets,window_weights):
    order=np.argsort(-scores,kind="stable");ss=scores[order];yy=labels[order];w=window_weights[order]
    ends=np.r_[np.flatnonzero(ss[1:]!=ss[:-1]),len(ss)-1]
    fp=np.r_[0,np.cumsum((1-yy)*w)[ends]];tp=np.r_[0,np.cumsum(yy*w)[ends]]
    return np.interp(fp[-1]*budgets/100,fp,tp/tp[-1])

def runs(args,report,protocol):
    center=args.center
    if center=="Spain":
        assert digest(args.reader)==report["code_sha256"]
        spec=importlib.util.spec_from_file_location("original_pair_reader",args.reader)
        pair=importlib.util.module_from_spec(spec);spec.loader.exec_module(pair)
        frozen=pair.runtime(args.runtime);assert frozen.CHECKPOINT==protocol["checkpoint"]
        infer=frozen.init_frozen(args.model)
    if center=="India":
        assert digest(args.replay)==protocol["India_replay_sha256"]
        replay={x["record_id"]:x for x in read(args.replay)["records"]}
    for record in report["records"]:
        if record.get("outcome",record.get("status")).lower()!="scored":continue
        rid=record["record_id"];p=args.inputs/(rid+".npz")
        if center=="Spain":
            assert digest(p)==record["pair_npz_sha256"] and digest(p.with_suffix(".json"))==record["paired_input_audit_sha256"]
            with np.load(p,allow_pickle=False) as z:
                keep=z["pressure_valid"]&z["thermal_valid"]&(z["targets"]>=0)
                starts=z["geometric_starts"][keep];y=z["targets"][keep]
                assert array_hash(starts,"<i8")==record["paired_starts_sha256"]
                scores=pair.predict_pair(infer,z["x_pressure"],z["thermal_flow"],starts)
            yhash=record["paired_targets_sha256"]; shash=record["probability_sha256"]
        else:
            with np.load(p,allow_pickle=False) as z:
                scores={s:z[s] for s in SENSORS}
                y=z["targets" if center=="India" else "y"]
                if center=="Greece":assert array_hash(z["starts"],"<i8")==record["common_starts_sha256"]
            if center=="India":
                yhash=replay[rid]["common_targets_sha256"];shash=record["probability_sha256"]
                assert shash==replay[rid]["probability_sha256"]
            else:
                yhash=record["common_targets_sha256"];shash=record["probability_float32_sha256"]
        assert y.ndim==1 and np.isin(y,[0,1]).all() and array_hash(y,"i1")==yhash
        for s in SENSORS:
            v=scores[s];assert v.shape==y.shape and np.isfinite(v).all() and array_hash(v,"<f4")==shash[s]
            counts=np.bincount(2*y.astype(int)+(v>=protocol["frozen_cut"]),minlength=4)
            assert counts.tolist()==[record["metrics"][s][k] for k in ("tn","fp","fn","tp")]
        yield record.get("person_group_id",rid),rid,y,scores

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--center",choices=("Spain","Greece","India"),required=True)
    for k in ("report","inputs","output","reader","runtime","model","replay"):
        p.add_argument("--"+k,type=Path,required=k in ("report","inputs","output"))
    a=p.parse_args();protocol=read(HERE/"protocol.json")
    assert digest(a.report)==protocol["public_results_sha256"][a.center]
    report=read(a.report)
    checkpoint=next(report[k] for k in ("checkpoint_sha256","frozen_checkpoint_sha256","model_checkpoint_sha256") if k in report)
    assert checkpoint==protocol["checkpoint"] and report.get("threshold",report.get("frozen_threshold"))==protocol["frozen_cut"]
    rows=list(runs(a,report,protocol));count=len(rows)
    assert len({r[0] for r in rows})==len({r[1] for r in rows})==count=={"Spain":32,"Greece":245,"India":83}[a.center]
    y=np.concatenate([r[2] for r in rows]).astype("i8");idx=np.repeat(np.arange(count),[len(r[2]) for r in rows]);ones=np.ones(count,dtype="i8")
    budgets=np.array(protocol["negative_window_false_positive_percent"]);rng=np.random.default_rng(28405)
    weights=rng.multinomial(count,np.ones(count)/count,size=2000);boots={};point={};fixed={}
    for s in SENSORS:
        v=np.concatenate([r[3][s] for r in rows]);rank=NegativeQuantiles(y,v,idx)
        point[s]=rank.recalls(ones,budgets)
        assert np.allclose(point[s],direct(y,v,budgets,ones[idx]),rtol=0,atol=1e-12)
        boots[s]=np.array([rank.recalls(w,budgets) for w in weights])
        for i in (0,999,1999):assert np.allclose(boots[s][i],direct(y,v,budgets,weights[i][idx]),rtol=0,atol=1e-12)
        tn,fp,fn,tp=np.bincount(2*y+(v>=protocol["frozen_cut"]),minlength=4).tolist()
        fixed[s]=dict(tn=tn,fp=fp,fn=fn,tp=tp,fpr=fp/(tn+fp),sensitivity=tp/(tp+fn))
    assert all(np.isfinite(v).all() for v in boots.values())
    bdiff=100*(boots["pressure"]-boots["thermal"]);delta=100*(point["pressure"]-point["thermal"])
    stats=[dict(fpr_percent=int(b),pressure=float(point["pressure"][j]),thermal=float(point["thermal"][j]),
        delta_pp=float(delta[j]),paired_percentile95_pp=np.quantile(bdiff[:,j],[.025,.975]).tolist()) for j,b in enumerate(budgets)]
    value=dict(center=a.center,roster=len(report["records"]),matched_scored_persons=count,matched_positive=int(y.sum()),
        matched_negative=int((1-y).sum()),fixed_threshold=fixed,matched_fpr=stats,bootstrap_draws=len(weights),
        checked_nights=[r[1] for r in rows],public_results_sha256=digest(a.report),protocol_sha256=digest(HERE/"protocol.json"),
        analysis_sha256=digest(Path(__file__)),verification="Both sensor prediction vectors and labels matched the established digests per night, and the original per-night fixed-threshold counts were recovered. An independent ROC construction checked every pooled point and three paired bootstrap draws.")
    a.output.write_bytes((json.dumps(value,indent=2,allow_nan=False)+"\n").encode());print(a.center,count,stats,flush=True)
if __name__=="__main__":main()
