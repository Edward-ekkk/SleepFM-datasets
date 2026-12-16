"""Follow-up to single-channel alerts. Score whole overlaps at every integer lag.

Inputs are the frozen comparison arrays (flow, SpO2, chest, abdomen) at 32 Hz.
Lag d maps query i to reference i+d. All respiratory leads share one finite
sample mask. Pairwise continuous 600 s decisions and admission are unchanged.
"""
import numpy as np
from scipy.fft import rfft, irfft, next_fast_len

HZ = 32
LEADS = (0, 2, 3)
NAMES = ("flow","chest","abdomen")


def prepare(a):
    a = np.asarray(a, dtype=np.float64)
    valid = np.isfinite(a).all(axis=0)
    if not valid.any():
        raise ValueError("No finite respiratory samples")
    return np.where(valid, a-a[:,valid].mean(axis=1)[:,None],0), valid


def at_lag(x,y,a,b,d):
    lo,hi = max(0,-d),min(len(a),len(b)-d)
    mask = a[lo:hi] & b[lo+d:hi+d]
    result = []
    for l,r in zip(x,y):
        q = l[lo:hi][mask]
        s = r[lo+d:hi+d][mask]
        q -= q.mean()
        s -= s.mean()
        denom = np.sqrt(np.dot(q,q)*np.dot(s,s))
        result.append(float(np.dot(q,s)/denom) if denom>0 else None)
    return mask.sum(),result


def sweep(x,y):
    # Linear correlation via convolution of reversed x with y.
    x,a = prepare(x)
    y,b = prepare(y)
    length = a.size+b.size-1
    size = next_fast_len(length,real=True)
    def forward(v):
        return rfft(v,n=size,workers=1)
    def back(left,right):
        return irfft(left*right,n=size,workers=1)[:length]
    ax = forward(a[::-1].astype(float))
    by = forward(b.astype(float))
    count = back(ax,by)
    assert np.max(np.abs(count-count.round())) < 1e-5
    count = count.round().astype(np.int64)
    assert np.all(count>=0)
    safe = np.maximum(1,count)
    scores = []
    for l,r in zip(x,y):
        fx,fy = forward(l[::-1]),forward(r)
        sx,sy = back(fx,by),back(ax,fy)
        vx = back(forward(l[::-1]**2),by)-sx*sx/safe
        vy = back(ax,forward(r**2))-sy*sy/safe
        cov = back(fx,fy)-sx*sy/safe
        # Do not treat ill-conditioned or constant data as zero correlation.
        stable = (count>=2)&(vx>max(float(l@l)*1e-9,1e-20))&(vy>max(float(r@r)*1e-9,1e-20))
        coeff = np.full(length,np.nan)
        coeff[stable] = cov[stable]/np.sqrt(vx[stable]*vy[stable])
        scores.append(coeff)
    return (x,y,a,b),count,np.stack(scores)


def describe(q,r,seconds=(600,7200),rate=HZ):
    assert __debug__ and q.shape[0]==r.shape[0]==4
    arr,count,scores = sweep(q[list(LEADS)],r[list(LEADS)])
    peaks = np.where(np.isfinite(scores),np.abs(scores),-1.)
    variable = (peaks>=0).sum(axis=0)
    second = np.sort(peaks,axis=0)[-2]
    reports = []
    for t in seconds:
        possible = count>=t*rate
        usable = possible & (variable>=2)
        metrics = dict(seconds=t, qualifying=int(possible.sum()),two_variable=int(usable.sum()),
                       insufficient=int((possible & ~usable).sum()),
                       single_at_095=int((usable & (peaks.max(axis=0)>=.95)).sum()),
                       double_above_0995=int((usable & (second>.995)).sum()))
        checked={}
        def peak(values):
            z = np.where(usable,values,-1)
            i = int(z.argmax())
            if z[i]<0:return None
            if i not in checked:
                n,direct = at_lag(*arr,i-q.shape[1]+1)
                assert n == count[i]
                error = max(abs(scores[l,i]-direct[l])for l in range(3)if peaks[l,i]>=0)
                assert error < 1e-5
                checked[i]=float(error)
            return float(z[i])
        metrics.update(max_abs_per_lead=dict(zip(NAMES,map(peak,peaks))),
                       max_second_abs=peak(second),directly_verified=len(checked),
                       max_direct_error=max(checked.values(),default=None))
        reports.append(metrics)
    return dict(lags_tested=int(count.size),max_shared_samples=int(count.max()),results=reports)


def test():
    rng = np.random.default_rng(114)
    a,b = rng.normal(size=(4,489)),rng.normal(size=(4,541))
    a[0,23:31]=np.nan
    b[2,165:196]=np.nan
    args,n,m = sweep(a[list(LEADS)],b[list(LEADS)])
    total=0
    for i in np.flatnonzero(n>=40):
        length,raw = at_lag(*args,int(i)-a.shape[1]+1)
        assert length==n[i] and np.allclose(raw,m[:,i],rtol=1e-9,atol=1e-9)
        total+=1
    for d in (-29,0,47):
        x = rng.normal(size=(4,737))
        y = rng.normal(size=(4,914))
        i,j=max(0,-d),max(0,d)
        width=x.shape[1]-i
        y[0,j:j+width]=4-2*x[0,i:]
        y[3,j:j+width]=3+x[3,i:]
        x[3,80:92]=np.nan
        y[2,120:137]=np.nan
        res = describe(x,y,[600],rate=1)["results"][0]
        assert res["double_above_0995"]==1 and res["max_second_abs"]>1-1e-9
        y[3]=0
        y[2]=0
        flat = describe(x,y,[600],rate=1)["results"][0]
        assert flat["two_variable"]==0 and flat["insufficient"]>0
    return dict(direct_lag_checks=total,inverted_copies=3,flat_preserved=3)


if __name__=="__main__":
    print(test())
