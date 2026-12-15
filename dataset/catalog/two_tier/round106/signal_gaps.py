"""Describe failed 80-second inputs using the unchanged timebase validity rules."""
from collections import Counter
import argparse
import json
from pathlib import Path
import numpy as np
from anchors import HERE,unpack

LABELS=("primary","oxygen","chest","abdomen","alternative")


def sections(active):
    runs=np.flatnonzero(np.diff(np.r_[False,active,False])).reshape(-1,2)
    return [(int(s),int(t)) for s,t in runs]


def profile(raw,valid,flow):
    # The first and last 900 s are outside all candidate contexts.
    fs=32
    n=raw.shape[1]//fs
    starts=np.arange(900,n-900-80+1,10)
    indices=[flow,1,2,3]
    sec=valid[indices].reshape(4,n,fs).all(axis=2)
    cs=np.pad(np.cumsum(~sec,axis=1),((0,0),(1,0)))
    rejected=cs[:,starts+80]!=cs[:,starts]
    flags=(rejected.astype(np.int64)*np.array([1,2,4,8])[:,None]).sum(axis=0)
    causes=Counter()
    for code,count in Counter(flags.tolist()).items():
        names=[name for i,name in enumerate(("flow","oxygen","chest","abdomen")) if code&(1<<i)]
        causes["+".join(names) if names else "pass"]+=count
    y=raw[indices].reshape(4,n,fs)
    # Preserve exact sample equality within and across seconds for flat runs.
    lo,hi=y.min(axis=2),y.max(axis=2)
    joint=(lo[1]==0)&(hi[1]==0)&(lo==hi).all(axis=0)
    joint[:900]=False
    joint[-900:]=False
    intervals=[]
    for first,end in sections(joint):
        boundaries=[first]+(first+1+np.flatnonzero(np.diff(lo[:,first:end],axis=1).any(axis=0))).tolist()+[end]
        intervals.extend((a,b) for a,b in zip(boundaries,boundaries[1:]) if b-a>=30)
    flat=np.zeros(n,dtype=bool)
    for a,b in intervals:flat[a:b]=True
    cumulative=np.r_[0,np.cumsum(flat)]
    overlaps=cumulative[starts+80]!=cumulative[starts]
    assert not np.any((flags==0)&overlaps)
    bad=(~sec[:,900:-900]).sum(axis=1)
    return dict(possible=len(starts),windows_by_exact_failed_channel_set=dict(causes),
                retained_invalid_seconds={k:int(bad[i])for i,k in enumerate(("flow","oxygen","chest","abdomen"))},
                retained_flat_and_zero_oxygen_at_least_30s=intervals,overlapping_rejected_windows=int(overlaps.sum()))


def run(folder):
    docs=json.loads((folder/"records.json").read_bytes())
    old=json.loads((HERE.parent/"round103/complete.json").read_bytes())
    totals=[Counter(),Counter()]
    out=[]
    for row,source in zip(docs,old,strict=True):
        assert source["clock"]["signal_sha256"]==row["signal_data_sha256"]
        x,m=unpack(folder,row)
        v={}
        for j,flow in enumerate((0,4)):
            p=profile(x,m,flow)
            view=source["views"][j]
            counts=p["windows_by_exact_failed_channel_set"]
            assert view["signal_windows"]==counts.get("pass",0)
            assert view["candidate_windows"]==p["possible"]==sum(counts.values())
            totals[j].update(counts)
            v[LABELS[flow]]=p
        out.append(dict(key=row["key"],**v))
    assert len(out)==33
    return dict(sets_primary=totals[0],sets_alternative=totals[1],records=out)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("folder",type=Path)
    print(json.dumps(run(ap.parse_args().folder),indent=2))
