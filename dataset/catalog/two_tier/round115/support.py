"""Measure time support of pre-existing alerts at exactly their original alignment."""
import numpy as np

N=600*32
NAMES=('flow','oxygen','thorax','abdomen')


def result(x,y,u,v,sign):
    a=x[:,u:u+N].astype(np.float64)
    b=y[:,v:v+N].astype(np.float64)
    assert a.shape==b.shape==(4,N)
    def corr(x,y):
        if not (np.isfinite(x).all()and np.isfinite(y).all()):return None
        if min(np.std(x),np.std(y))<=1e-12:return None
        return float(np.clip(np.corrcoef(x,y)[0,1],-1.,1.))
    def details(j):
        q,r=a[j],b[j]
        score=corr(q,r)
        body=corr(q[96:-96],r[96:-96])
        sub=[corr(q[i:i+2560],r[i:i+2560])for i in range(0,N-2559,320)]
        windows=[k for k in sub if k is not None]
        out=dict(channel=NAMES[j],score=score,inner_594=body,
                 comparable_windows=len(windows),high_windows=sum(abs(k)>=.95 for k in windows))
        if score is not None:
            for name,z in [('query',q),('ref',r)]:
                shifts=np.flatnonzero(z[1:]!=z[:-1])+1
                out[name+'_flat']=int(np.diff(np.r_[0,shifts,N]).max())
                out[name+'_changes_middle']=int(((shifts>96)&(shifts<N-96)).sum())
        return out
    data=[details(j)for j in (0,2,3,1)]
    active=[r for r in data[:3]if r['score']is not None and sign*r['score']>=.95]
    assert active
    return dict(sign=sign,flags=len(active),details=data)


def test():
    gen=np.random.default_rng(315)
    a=gen.normal(size=(4,N))
    r=result(a,-a,0,0,-1)
    assert r['flags']==3 and all(t['high_windows']==53 for t in r['details'])
    a[0,40:]=0
    s=result(a,a,0,0,1)
    assert s['details'][0]['inner_594']is None and s['details'][0]['high_windows']==1
    assert s['details'][0]['query_flat']==N-40
    return dict(inverted=3,flat_boundary=1,windows_per_lead=53)
