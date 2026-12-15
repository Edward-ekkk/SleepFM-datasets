"""Read-only assessment of a candidate EDF endpoint exclusion. Requires NumPy.

python endpoint_audit.py PUBLIC_ORDINAL RECORD.edf DERIVED.npz PLAN.npz

Paths are supplied by the owner of a legal copy. No label, training selection,
recording, or model is modified. Endpoints do not establish device clipping.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
KEYS = ("Flow","Thor","Abdo")
HZ = 32

def require(test, msg):
    if not test:
        raise ValueError(msg)

def read_edf(raw, spec):
    require(sha256(raw).hexdigest()==spec["edf"],"Wrong source")
    n=int(raw[252:256])
    h=int(raw[184:192])
    blocks=int(raw[236:244])
    length=float(raw[244:252])
    require(h==256*(n+1) and blocks*length==spec["seconds"],"Header mismatch")
    def field(offset, size, dtype):
        return [dtype(raw[256+n*offset+j*size:256+n*offset+(j+1)*size].decode("latin1").strip()) for j in range(n)]
    names=field(0,16,str)
    nsamples=field(216,8,int)
    offsets=np.cumsum([0]+nsamples)
    data=np.frombuffer(raw,offset=h,dtype="<i2").reshape(blocks,sum(nsamples))
    result={}
    for key in KEYS:
        ch=spec["channels"][key]
        j=ch["index"]
        require(names[j]==ch["name"] and names.count(names[j])==1,"Ambiguous channel")
        require(nsamples[j]==ch["samples_per_record"]==HZ*length,"Sampling rate")
        for off,tag in ((104,"physical_min"),(112,"physical_max"),(120,"digital_min"),(128,"digital_max")):
            require(field(off,8,float)[j]==ch[tag],"Calibration")
        digital=data[:,offsets[j]:offsets[j+1]].flatten()
        require(sha256(digital.astype("<i4").tobytes()).hexdigest()==ch["i32"],"Native digest")
        result[key]=(digital==ch["digital_max"]).astype("i1")-(digital==ch["digital_min"]).astype("i1")
    return result

def project(mask, starts, width):
    sums=np.r_[0,np.cumsum(mask,dtype=np.int64)]
    return sums[starts+width]-sums[starts]

def run_info(signed):
    # Consecutive hits at opposite limits count as different runs.
    edges=np.flatnonzero(np.diff(np.r_[0,signed,0]))
    if not len(edges):
        return (0,0,0)
    lengths=np.diff(edges)[signed[edges[:-1]]!=0]
    return int(lengths.max()),int((lengths>=HZ).sum()),int((lengths>=10*HZ).sum())

def analyze(spec, hits, valid, starts, labels, known):
    duration=spec["seconds"]
    require(valid.dtype.kind=='b' and valid.shape==(duration,),"Mask")
    geom=np.arange(900,duration-900-80+1,10)
    require(np.array_equal(starts,geom[project(~valid,geom,80)==0]),"Geometry differs from existing plan")
    require(labels.shape==known.shape==starts.shape and np.isin(labels,[-1,0,1]).all(),"Label codes")
    require(known.dtype.kind=="b" and np.array_equal(known,labels>=0),"Unknown mask")
    pos=labels==1
    neg=labels==0
    require((len(geom),len(starts),int(known.sum()),int(pos.sum()))==tuple(spec["counts"]),"Reconcile registry")
    combined=np.zeros(duration,dtype=bool)
    detail={}
    for k in KEYS:
        y=hits[k]
        require(y.shape==(duration*HZ,) and y.min()>=-1 and y.max()<=1,"Digital mask")
        require(np.count_nonzero(y)==spec["channels"][k]["samples"],"Endpoint total")
        seconds=(y!=0).reshape(-1,HZ).any(axis=1)
        run,one,ten=run_info(y)
        lost=project(seconds,starts,80)>0
        detail[k]=dict(upper=int((y==1).sum()),lower=int((y==-1).sum()),seconds=int(seconds.sum()),
                       longest_samples=run,runs_ge_1s=one,runs_ge_10s=ten,affected_known=int((lost&known).sum()))
        combined|=seconds
    # Apply the original 80 s context and keep the exact original central targets.
    newvalid=valid&~combined
    keep=project(combined,starts,80)==0
    require(np.array_equal(starts[keep],geom[project(~newvalid,geom,80)==0]),"Subset mismatch")
    inner=project(combined,starts+40,10)>0
    require(not np.any(inner&keep),"Target cannot fall outside context")
    m=int(keep.sum())
    k=int((keep&known).sum())
    checks=dict(duration=k*10>=14400,windows=k>=1440,signal=5*m>=4*len(geom),known=m>0 and 5*k>=4*m)
    return dict(public_ordinal=spec["ordinal"],observed=detail,
                seconds_at_either_limit=int(combined.sum()),newly_masked_seconds=int((combined&valid).sum()),
                newly_masked_after_trim=int((combined&valid)[900:-900].sum()),
                input_windows_before=len(starts),input_windows_after=m,geometric=len(geom),
                known_before=int(known.sum()),known_after=k,seconds_before=int(known.sum())*10,seconds_after=k*10,
                positive_before=int(pos.sum()),positive_after=int((keep&pos).sum()),
                negative_before=int(neg.sum()),negative_after=int((keep&neg).sum()),
                unknown_before=int((~known).sum()),unknown_after=int((keep&~known).sum()),
                removed_known_target_hit=int((inner&known).sum()),
                removed_known_context_only=int((~keep&known&~inner).sum()),
                checks=checks,numeric_pass_if_applied=all(checks.values()))

def assess_plan(spec,hits,valid,plan):
    require(sha256(plan).hexdigest()==spec["plan"],"Plan digest")
    from io import BytesIO
    with np.load(BytesIO(plan),allow_pickle=False) as z:
        return analyze(spec,hits,valid,z["input_starts_seconds"],z["respiratory_target"],z["center_event_all_known"])

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("ordinal",type=int)
    for file in ("edf","derived","plan"):
        parser.add_argument(file,type=Path)
    args=parser.parse_args()
    spec,=[t for t in json.loads((HERE/"inputs.json").read_bytes()) if t["ordinal"]==args.ordinal]
    hits=read_edf(args.edf.read_bytes(),spec)
    from io import BytesIO
    npz=args.derived.read_bytes()
    require(sha256(npz).hexdigest()==spec["signal"],"Derived digest")
    with np.load(BytesIO(npz),allow_pickle=False)as z:
        require(z["x"].shape==(4,spec["seconds"]*HZ),"Input dimensions")
        valid=z["signal_valid_1s"]
    out=assess_plan(spec,hits,valid,args.plan.read_bytes())
    expected,=[r for r in json.loads((HERE/"impact.json").read_bytes())if r["public_ordinal"]==args.ordinal]
    require(out==expected,"Mismatch against archived result")
    print(json.dumps(out,indent=2))

if __name__=="__main__":
    main()
