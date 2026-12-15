"""Assess each already-flagged lag without moving it to a better alignment.

Input is the pair of 4 x time arrays from the frozen public screen, sampled at
32 Hz. A shift d relates sample i of query to i+d of reference. Model windows
and the primary detection rules are untouched. No raw data are written.
"""
import numpy as np

FS=32
WIDTH=600*FS
LEADS=(0,2,3)
EPS=1e-12


def coefficients(a,b):
    assert a.shape==b.shape
    good=np.isfinite(a).all(axis=-1) & np.isfinite(b).all(axis=-1)
    x=np.zeros(a.shape,np.float64)
    y=np.zeros(b.shape,np.float64)
    x[good]=a[good]
    y[good]=b[good]
    x-=x.mean(axis=-1,keepdims=True)
    y-=y.mean(axis=-1,keepdims=True)
    nx=np.einsum('...k,...k->...',x,x)
    ny=np.einsum('...k,...k->...',y,y)
    both=good & (nx>EPS**2*a.shape[-1]) & (ny>EPS**2*a.shape[-1])
    r=np.full(nx.shape,np.nan)
    np.divide(np.einsum('...k,...k->...',x,y),np.sqrt(nx*ny),out=r,where=both)
    assert (np.abs(r[both])<1.000001).all()
    return r


def span(x):
    assert len(x)==WIDTH and np.isfinite(x).all()
    turns=np.flatnonzero(x[1:]!=x[:-1])+1
    runs=np.diff(np.r_[0,turns,len(x)])
    return dict(longest_flat_samples=int(runs.max()),changes=len(turns),
                seconds_with_change=int(np.unique(turns//FS).size),
                occupied_levels=int(np.unique(x).size))


def profile(a,b,u,v):
    assert a.ndim==b.ndim==2 and a.shape[0]==b.shape[0]==4
    assert 0<=u<=a.shape[1]-WIDTH and 0<=v<=b.shape[1]-WIDTH and u%FS==0
    d=v-u
    # Round up to the next whole second on the query clock.
    lo=max(0,(-d+FS-1)//FS*FS)
    stop=min(a.shape[1],b.shape[1]-d)-WIDTH+1
    starts=np.arange(lo,stop,FS)
    assert u in starts
    original,against=a[list(LEADS),u:u+WIDTH],b[list(LEADS),v:v+WIDTH]
    initial=coefficients(original,against)
    assert np.isfinite(initial).sum()>=2 and np.nanmax(np.abs(initial))>=.95
    peak=int(np.nanargmax(np.abs(initial)))
    per_minute=coefficients(original.reshape(3,10,-1),against.reshape(3,10,-1))
    # Full span, native samples, every whole-second start used by the fallback.
    def windows(x):
        return np.lib.stride_tricks.sliding_window_view(x,WIDTH,axis=1)
    qa,rb=windows(a),windows(b)
    scores=[]
    for i in range(0,len(starts),36):
        p=starts[i:i+36,None]
        scores.append(coefficients(qa[LEADS,p],rb[LEADS,p+d]))
    all_r=np.vstack(scores)
    assert np.allclose(initial,all_r[starts==u][0],rtol=1e-9,atol=1e-10,equal_nan=True)
    finite=np.isfinite(all_r)
    ok=finite.sum(axis=1)>=2
    r=np.nan_to_num(np.abs(all_r))
    def describe(subset):
        flag=ok&subset
        if not flag.any():
            return dict(positions=int(subset.sum()),two_leads=0)
        x=r[flag]
        return dict(positions=int(subset.sum()),two_leads=int(flag.sum()),
                    per_lead_tested=finite[flag].sum(axis=0).tolist(),
                    per_lead_max_abs=x.max(axis=0).tolist(),
                    highest_second_lead_abs=float(np.sort(x,axis=1)[:,-2].max()),
                    review_positions=int((x.max(axis=1)>=.95).sum()),
                    strong_positions=int(((x>.995).sum(axis=1)>=2).sum()))
    return dict(lead_order=["flow","chest","abdomen"],initial=[float(t) if np.isfinite(t) else None for t in initial],
                minutes_both_variable=np.isfinite(per_minute).sum(axis=1).tolist(),
                peak_index=peak,query_peak_lead=span(original[peak]),reference_peak_lead=span(against[peak]),
                all_starts=describe(starts>=0),nonoverlap=describe(np.abs(starts-u)>=WIDTH))


def controls():
    rng=np.random.default_rng(107)
    x=rng.normal(size=(4,WIDTH*3))
    for d in [3*FS+17,-6*FS-3,0]:
        y=rng.normal(size=x.shape)
        l=7*FS
        u=WIDTH+l
        y[2:,l+d:l+d+WIDTH]=x[2:,l:l+WIDTH]
        # Avoid even partial overlap of the positive controls.
        y[3,u+d:u+d+WIDTH]=-x[3,u:u+WIDTH]
        out=profile(x,y,u,u+d)
        assert out['initial'][2]<-.99999 and out['all_starts']['strong_positions']>0
    f=np.array([[0.,np.nan],[1.,1.],[2.,4.],[0.,1.]])
    s=coefficients(f,np.array([[1.,0.],[0.,1.],[1.,1.],[0.,-1.]]))
    assert np.isnan(s[:3]).all() and abs(s[3]+1.)<1e-10
    return True


if __name__=="__main__":
    if not __debug__:
        raise ValueError('Enable assertions')
    print(controls())
