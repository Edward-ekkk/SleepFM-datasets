"""Bounds on 600 s comparisons using all 32 Hz start samples on a fixed lag.

Presence of finite varying data is necessary but not sufficient. This program
does not assign a score to a missing interval. Times are relative to stored
arrays, after any offset already applied in the frozen reference construction.
"""
import numpy as np

W=19200
LEADS=(0,2,3)


def count(x,w):
    s=np.r_[0,np.cumsum(x,dtype=np.int64)]
    return s[w:]-s[:-w]


def support(x,w=W):
    assert x.shape[0]==4 and x.shape[1]>=w>=2
    ok=[]
    for k in LEADS:
        y=x[k]
        a=np.isfinite(y)
        changes=a[:-1]&a[1:]&(y[:-1]!=y[1:])
        ok.append((count(~a,w)==0)&(count(changes,w-1)>0))
    u,v,z=ok
    return np.array([u&v,u&z,v&z])


def bands(x):
    """Inclusive ranges of supported indices."""
    edges=np.flatnonzero(np.diff(np.r_[False,x,False]))
    return edges[0::2],edges[1::2]-1


def region(a,limit,lag):
    # Some reference start x satisfies 0 <= x-lag <= limit.
    pref=np.r_[0,np.cumsum(np.any(a,axis=0))]
    lo=np.clip(lag,0,a.shape[1])
    hi=np.clip(lag+limit+1,0,a.shape[1])
    return pref[hi]>pref[lo]


def common(a,b,lag):
    """For each lag, search exact intersections in three lead-pair masks."""
    flag=np.zeros(len(lag),bool)
    for q,r in zip(a,b):
        left,right=bands(q)
        y,z=bands(r)
        if not len(left) or not len(y):
            continue
        # The first reference band ending at or after the lower limit either
        # intersects this query band or no later band can do so.
        for i,j in zip(left,right):
            idx=np.searchsorted(z,lag+i,side='left')
            flag|=(idx<len(y))&(y[np.minimum(idx,len(y)-1)]<=lag+j)
            if flag.all():
                return flag
    return flag


def classify(a,b,d):
    assert d.ndim==1 and len(d)>0
    rx=region(b,a.shape[1]-1,d)
    qx=region(a,b.shape[1]-1,-d)
    shared=common(a,b,d)
    assert not (shared&~(rx&qx)).any()
    return dict(neither_alone=int((~qx&~rx).sum()),
                reference_only_lacks_support=int((qx&~rx).sum()),
                query_only_lacks_support=int((~qx&rx).sum()),
                separate_but_no_common_pair=int((qx&rx&~shared).sum()),
                common_native_start=int(shared.sum()))


def controls():
    g=np.random.default_rng(107)
    for n,m in [(52,34),(48,71),(90,31)]:
        lag=np.arange(-n-3,m+4)
        for _ in range(12):
            a,b=[g.random((3,k))>.87 for k in (n,m)]
            r=common(a,b,lag)
            rx=region(b,n-1,lag)
            for d,t,ref in zip(lag,r,rx):
                q=np.arange(max(0,-d),min(n,m-d),dtype=int)
                assert bool(t)==bool(np.any(a[:,q]&b[:,q+d]))
                assert bool(ref)==bool(np.any(b[:,q+d]))
            assert sum(classify(a,b,lag).values())==len(lag)
    x=np.zeros((4,7),float)
    x[0,2]=1
    x[2,2]=2
    x[2,3]=np.nan
    assert support(x,3).tolist()==[[True,False,False,False,False],[False]*5,[False]*5]
    return True


if __name__=='__main__':
    if not __debug__:
        raise ValueError("Enable assertions")
    print(controls())
