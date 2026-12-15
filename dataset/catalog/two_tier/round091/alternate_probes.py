"""Find continuously usable same-lag comparisons in the other archived probes.

This supplementary check uses the six recovered probes only. No imputation.
It cannot substitute for a search over all possible starts in a full night.
"""
import argparse
from collections import Counter,defaultdict
from pathlib import Path
import json

import numpy as np

from screen_public import ALGORITHM,FS,HERE,LEADS,WIDTH,inputs,load_ref,previous,probes,screen


def runs(mask,offset):
    return [(int(a+offset),int(b+offset)) for a,b in screen.interval_runs(mask)]


def test(key,q,t,checks,x,fft):
    ranges=screen.merge(tuple(v["shift_range"]) for v in checks if len(v["eligible_leads"])<2)
    unresolved=[]
    nlag=0
    supported=0
    flagged=0
    strong=0
    maxcorr=None
    maxerr=None
    starts=set()
    # Two different feature types may select the same start.
    options=[]
    for idx,spec in enumerate(q["templates"]):
        origin=spec["start_seconds"]*FS
        if origin not in starts:
            options.append((idx,origin,t[idx][2]))
            starts.add(origin)
    for a,b in ranges:
        nlag+=b-a
        missing=np.ones(b-a,dtype=bool)
        for idx,origin,y in options:
            if not missing.any():
                break
            lo=max(a,-origin)
            hi=min(b,x.shape[1]-WIDTH-origin+1)
            if hi<=lo or not missing[lo-a:hi-a].any():
                continue
            clip=x[:,origin+lo:origin+hi+WIDTH-1]
            # Use each continuous finite run. Split at NaN/Inf, never fill the gaps.
            usable=[]
            for k in LEADS:
                v=clip[k]
                ok=np.isfinite(v)
                bad=np.r_[0,np.cumsum(~ok)]
                change=ok[1:]&ok[:-1]&(v[1:]!=v[:-1])
                changes=np.r_[0,np.cumsum(change)]
                usable.append((bad[WIDTH:]==bad[:-WIDTH]) & (changes[WIDTH-1:]!=changes[:1-WIDTH]) &
                              np.isfinite(y[k]).all() & (np.std(y[k],dtype=np.float64)>1e-12))
            code=np.sum(np.asarray(usable,dtype=int)*(1<<np.arange(3))[:,None],axis=0)
            assert len(code)==hi-lo
            for pattern in (7,3,5,6):
                for left,right in runs((code==pattern)&missing[lo-a:hi-a],lo):
                    win=x[:,origin+left:origin+right+WIDTH-1]
                    active=np.array([bool(pattern&(1<<n)) for n in range(3)])
                    cc=fft.curves(win,y,(key,idx))[active]
                    assert cc.shape==(int(active.sum()),right-left) and np.isfinite(cc).all()
                    loc,lag=np.unravel_index(np.argmax(cc),cc.shape)
                    k=np.array(LEADS)[active][loc]
                    actual=float(cc[loc,lag])
                    corr=abs(float(np.corrcoef(win[k,lag:lag+WIDTH].astype("f8"),y[k].astype("f8"))[0,1]))
                    error=abs(corr-actual)
                    assert np.isfinite(error) and error<1e-6
                    maxerr=max(maxerr or 0,error)
                    maxcorr=max(maxcorr or 0,actual)
                    flagged+=int(np.any(cc>=.95,axis=0).sum())
                    strong+=int(((cc>.995).sum(axis=0)>=2).sum())
                    assert missing[left-a:right-a].all()
                    missing[left-a:right-a]=False
                    supported+=right-left
        unresolved.extend(runs(missing,a))
    left=sum(b-a for a,b in unresolved)
    assert left+supported==nlag
    return dict(query=key,unique_shifts=nlag,supported=supported,remaining=left,
                candidate_shifts=flagged,strong_shifts=strong,peak=maxcorr,
                direct_error=maxerr,remaining_intervals=unresolved)


def run(scratch,primary,out,cache):
    data=json.loads(primary.read_bytes())
    assert data["queries"]==64 and data["comparisons"]==6528
    refs=json.loads((HERE/"references.json").read_bytes())
    by_ref=defaultdict(list)
    for row in data["review_pairs"]:
        if any(len(i["eligible_leads"])<2 for i in row["checks"]):
            by_ref[tuple(row["reference"])].append(row)
    rows=inputs()
    source={r["record_id"]:r for r in rows}
    targets=probes(rows,scratch)
    fft=previous.batch.load_algorithm(ALGORITHM).ExactLagFFTCache(mode="full")
    result=[]
    for ref in refs:
        key=tuple(ref["canonical_key"])
        if key not in by_ref:
            continue
        x=load_ref(ref,cache)
        for pair in by_ref[key]:
            name=pair["query"]
            check=test(name,source[name],targets[name],pair["checks"],x,fft)
            check["reference"]=list(key)
            result.append(check)
        print(key[0],len(result),flush=True)
    assert len(result)==sum(v["incomplete_pairs"] for v in data["by_source"].values())
    counts={k:sum(v[k] for v in result) for k in ("unique_shifts","supported","remaining","candidate_shifts","strong_shifts")}
    obj=dict(checked_pairs=len(result),totals=counts,remaining_pairs=sum(bool(v["remaining"]) for v in result),
        unique_queries_remaining=len({r["query"] for r in result if r["remaining"]}),
        maximum_correlation=max((v["peak"] for v in result if v["peak"] is not None),default=None),
        max_direct_error=max((v["direct_error"] for v in result if v["direct_error"] is not None),default=None),
        method="For each originally short-supported lag, take the first eligible 600 s slice from the six archived probes. Group by pair and lag; no imputation. Unresolved lags are not negative matches.",
        pairs=result)
    out.write_text(json.dumps(obj,separators=(",",":"))+"\n",encoding="utf8")
    print(counts,obj["remaining_pairs"],obj["maximum_correlation"])


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("scratch",type=Path)
    p.add_argument("primary",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("--cache",type=Path)
    args=p.parse_args()
    run(args.scratch,args.primary,args.output,args.cache)
