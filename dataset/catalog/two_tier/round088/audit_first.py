"""Supplementary similarity bounds. No replacement of continuity or identity checks."""
from pathlib import Path
import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / 'round075'
sys.path[:0] = [str(BASE),str(HERE.parent / 'round087')]
import bound_missing as bm
import recheck_first_batch as first

def load(path):
    return json.loads(path.read_bytes())


def edges(x, y, count, width):
    """End-aligned windows ending in the last count samples. x and y may have gaps.
    A shared missing position gives a trivial upper bound of 1. Otherwise project
    the two sets of possible centred completions onto their linear spans.
    """
    assert len(x)==len(y)==width+count-1
    def rolling(z):
        s = np.r_[0.,np.cumsum(z,dtype='f8')]
        return s[width:]-s[:-width]
    mx,my = ~np.isfinite(x),~np.isfinite(y)
    def prep(v,mask):
        a = np.zeros_like(v,dtype='f8')
        if not mask.all():
            a[~mask] = v[~mask].astype('f8') - v[~mask].mean(dtype='f8')
        k = rolling(mask)
        mu = rolling(a)/np.maximum(1.,width-k)
        ss = rolling(a*a) - (width-k)*mu**2
        return a,k,mu,ss
    a,kx,u,xx = prep(x,mx)
    b,ky,v,yy = prep(y,my)
    joint = rolling(mx & my)>0
    ok = ~joint & (width-kx>2) & (width-ky>2)
    ok &= (xx>1.e-6*(a@a)) & (yy>1.e-6*(b@b))
    # Three directions on each side suffice: observed residual, centred gap
    # indicator, and the within-gap contrast seen by the other side.
    def on_gap(z,other,n,m):
        w = z*other
        sw = rolling(w)
        norm = np.sqrt(np.maximum(0.,rolling(w*w)-sw**2/np.maximum(1,n)))
        dot = (sw-m*n)/np.where(n>0,np.sqrt(n*(1-n/width)),1.)
        return sw,dot,norm
    sx,ax,bx = on_gap(a,my,ky,u)
    sy,ay,by = on_gap(b,mx,kx,v)
    mat = np.zeros((count,3,3))
    rx,ry = np.sqrt(np.where(ok,xx,1.)),np.sqrt(np.where(ok,yy,1.))
    mat[:,0,0] = (rolling(a*b)-u*(rolling(b)-sy)-v*(rolling(a)-sx)+(width-kx-ky)*u*v)/(rx*ry)
    mat[:,0,1] = ax/rx
    mat[:,0,2] = bx/rx
    mat[:,1,0] = ay/ry
    mat[:,2,0] = by/ry
    mat[:,1,1] = -np.sqrt(kx*ky/np.maximum(1.,(width-kx)*(width-ky)))
    out = np.ones(count)
    out[ok] = np.minimum(1.,np.linalg.svd(mat[ok],compute_uv=False)[:,0]+1.e-6)
    return out,joint


def controls():
    rng = np.random.default_rng(20261215)
    def space(v):
        missing = ~np.isfinite(v)
        basis = np.column_stack([np.where(missing,0.,v),np.eye(len(v))[:,missing]])
        return np.linalg.qr(basis-basis.mean(axis=0))[0]
    tests = 0
    for _ in range(100):
        w,k = 69,7
        x,y = rng.normal(size=(2,w+k-1))
        x[-k:] = np.nan
        y[rng.choice(len(y),6,replace=False)] = np.nan
        upper,joint = edges(x,y,k,w)
        for i in range(k):
            a,b = (space(t[i:i+w]) for t in (x,y))
            exact = np.linalg.svd(a.T@b,compute_uv=False)[0]
            assert exact-1e-10 <= upper[i] <= exact+1.01e-6
            if joint[i]:
                assert upper[i]==1
            tests+=1
    x = rng.normal(size=75)
    y = 100-3*x
    x[-7:] = np.nan
    y[3:11] = np.nan
    assert edges(x,y,7,69)[0].min()==1
    assert edges(x,np.zeros(75),7,69)[0].min()==1
    return dict(qr_comparisons=tests,inverted_copy_retained=True,flat_unresolved=True)


def tail(q,r,lower,upper,count):
    w=bm.W
    n=q.shape[1]
    data=[]
    for lag in range(lower,upper):
        assert n+lag<=r.shape[1] and n+lag>=w+count
        data.append([edges(x[n-count+1-w:],y[n-count+1-w+lag:n+lag],count,w) for x,y in zip(q,r)])
    bounds,joint = (np.array([[t[j] for t in row] for row in data]) for j in (0,1))
    sus=(bounds>=.95).any(axis=1)
    dbl=((bounds>=.995).sum(axis=1)>=2)
    def summary(mask):
        return dict(starts=int(mask.sum()),distinct_lags=int(mask.any(axis=1).sum()))
    return dict(starts_over_lags=len(data)*count,unresolved_at_095=summary(sus),
        unresolved_at_0995_two_leads=summary(dbl),any_coincident_gap=summary(joint.any(axis=1)),
        coincident_gap_two_leads=summary(joint.sum(axis=1)>=2),
        noncoincident_unresolved_lead_windows=int(np.count_nonzero((bounds>=.95)&~joint)),
        max_without_coincident_gap=float(bounds[~joint].max()),
        coincident_gaps={name:summary(mask) for name,mask in zip(bm.NAMES,joint.transpose(1,0,2))})


def evaluate(x,y,item,step):
    intervals=item['relative_shift_intervals_samples']
    assert bm.rec.merge(intervals)==intervals and len(intervals)==1
    lower,upper=intervals[0]
    valid=bm.rec.differences(bm.rec.support(x),bm.rec.support(y))
    assert sum(b-a for a,b in bm.rec.holes(lower,upper,valid))==upper-lower==item['distinct_shift_positions']
    q,r=(z[list(bm.rec.LEADS)].astype('f8') for z in (x,y))
    count=0
    extra=None
    if item['query']=='patient_26':
        count=64
        assert upper<=1-count and np.all(~np.isfinite(q[:,:count])) and np.all(~np.isfinite(q[:,-count:]))
        extra=tail(q,r,lower,upper,count)
        # Unused leading positions are outside every aligned window.
        # Crop both ends and offset lag on the query side only.
    left=count
    clean=q[:,left:q.shape[1]-count]
    assert np.isfinite(clean).all()
    primary=bm.analyse(clean,r,[[lower+left,upper+left]],step=step)[0]
    primary['lag_range_samples']=[lower,upper]
    for v in primary['upper_by_lead'].values():
        v['lag_samples']-=left
    full=sum(min(q.shape[1]+k,r.shape[1])-bm.W+1 for k in range(lower,upper))
    assert full==primary['starts_over_lags']+(extra or {}).get('starts_over_lags',0)
    return dict(query=item['query'],reference=item['reference'],source_occurrences=item['unresolved_lag_occurrences'],
        distinct_shifts=upper-lower,starts_over_lags=full,finite_query=primary,query_gap_tail=extra)


def run():
    tests=controls()
    items=[i for d in ['apsaa','osasud','mgh'] for i in load(BASE/(d+'_dutch.json'))['pairs']]
    sources=load(BASE/'inputs.json')
    ids={i['query'] for i in items}
    refs={i['reference'][1] for i in items}
    def get(s):
        z=first.native_source(s,first.ApsaaArchive() if s['key']=='20211005C' else None)
        print('Verified query',s['key'],flush=True)
        return s['key'],z
    with ThreadPoolExecutor(2) as pool:
        q=dict(pool.map(get,[s for s in sources['queries']+load(BASE/'other_inputs.json') if s['key'] in ids]))
        r={s['key']:bm.rec.reference_data(first.reference_input(s)) for s in sources['references'] if s['key'] in refs}
        assert len(r)==2 and len(q)==3 and len(items)==5
        def one(i):
            v=evaluate(q[i['query']],r[i['reference'][1]],i,15*bm.rec.FS)
            print(v['query'],v['reference'][1],v['distinct_shifts'],v['query_gap_tail'],flush=True)
            return v
        rows=list(pool.map(one,items))
    assert sum(v['source_occurrences'] for v in rows)==19225 and sum(v['distinct_shifts'] for v in rows)==4549
    return dict(controls=tests,pairs=rows,sample_rate=bm.rec.FS,window_samples=bm.W,threshold_unchanged=True,admissions=0)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("output",type=Path)
    args=ap.parse_args()
    args.output.write_text(json.dumps(run(),indent=2)+"\n",encoding="utf-8")
