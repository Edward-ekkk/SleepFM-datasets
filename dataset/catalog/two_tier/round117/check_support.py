"""Exact mask-only cross-check. No new signals, interpolation or rule changes."""
from pathlib import Path
import json
import numpy as np
from itertools import combinations

here=Path(__file__).resolve().parent
def read(f):return json.loads((here/f).read_bytes())

def profile(spec,width=19200):
    n=spec['width']
    ok=np.ones((3,n),bool)
    for j,ranges in enumerate(spec['missing']):
        for first,stop in ranges:
            assert 0<=first<stop<=n and ok[j,first:stop].all()
            ok[j,first:stop]=False
    best=np.zeros(n,dtype=np.int32)
    least=np.full(n,width,dtype=np.int32)
    t=np.arange(1,n+1,dtype=np.int32)
    for i,j in combinations(range(3),2):
        bad=~(ok[i]&ok[j])
        streak=t-np.maximum.accumulate(t*bad)
        count=np.r_[0,np.cumsum(bad,dtype=np.int32)]
        best=np.maximum(best,streak)
        least[width-1:]=np.minimum(least[width-1:],count[width:]-count[:-width])
    return np.maximum.accumulate(best),np.minimum.accumulate(least)

def checks():
    if not __debug__:raise RuntimeError('Enable assertions')
    spec=read('reference_masks.json')['references']
    prior=read('../round113/gap_audit.json')['pairs']
    report=read('support.json')
    rows=report['pairs']
    assert len(prior)==len(rows)==56 and len({v['ordinal'] for v in rows})==46
    profiles={k:profile(t)for k,t in spec.items()}
    for pair in prior:
        key=pair['reference'][1]
        k=pair['ordinal']
        row,=[r for r in rows if r['ordinal']==k and r['reference']==key]
        assert pair['ref']['sha']==spec[key]['sha'] and pair['ref']['width']==spec[key]['width']
        lags=np.concatenate([np.arange(x,y)for x,y in pair['lags']])
        assert len(np.unique(lags))==len(lags)==pair['n']==row['lags']
        pad=64 if k==45 else 0
        # All overlaps start at reference sample zero. Thus one prefix
        # lookup yields the best result over every possible common start.
        assert np.all(lags+pad<=0)
        q=pair['query']['width']
        n=pair['ref']['width']
        last=np.minimum(n,q-pad+lags)-1
        alone=np.minimum(n,q+lags)-1
        assert row['min_overlap']==last.min()+1>=19200
        assert row['max_overlap']==last.max()+1
        longest,cost=profiles[key]
        assert row['best']==longest[last].max() and row['lowest']==longest[last].min()
        assert row['min_bad_bins']==cost[last].min()>0
        assert row['max_of_min_bad_bins']==cost[last].max()
        assert np.all(cost[alone]>0)
        assert row['ge600_ignore_query_mask']==int((longest[alone]>=19200).sum())==0
        assert row['ge600']==int((longest[last]>=19200).sum())==0
        assert row['ge300']==row['ge120']==len(lags) and np.all(longest[last]>=9600)
    for key,s in report['by_reference'].items():
        a=[t for t in rows if t['reference']==key]
        assert len(a)==s['pairs']
        for k in ['lags','ge600','ge600_ignore_query_mask','ge300','ge120']:assert s[k]==sum(t[k]for t in a)
        assert max(t['best']for t in a)/32==s['best_seconds']
        assert min(t['lowest']for t in a)/32==s['lowest_seconds']
        assert [min(t['min_bad_bins']for t in a),max(t['max_of_min_bad_bins']for t in a)]==s['best_window_bad_samples']
        assert [min(t['min_overlap']for t in a)/32,max(t['max_overlap']for t in a)/32]==s['overlap_seconds']
    assert sum(t['lags']for t in rows)==51162
    return dict(pairs=len(rows),relative_positions=51162,fully_supported=0)

if __name__=='__main__':print(checks())
