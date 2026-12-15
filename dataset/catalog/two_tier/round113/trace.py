"""Check actual filtered values before masking, never restore a training window.

For a given reference lag d, query sample i is paired with reference i+d.
Compute ordinary Pearson at every 32 Hz start. Exclude exactly constant
windows. Re-evaluate each lag maximum with independently centred vectors.
"""
import numpy as np

def moving(a, width):
    p = np.empty(a.size+1, dtype=np.float64)
    p[0] = 0.
    np.cumsum(a, dtype=np.float64, out=p[1:])
    return p[width:] - p[:-width]

def summary(z,w):
    a = z.astype("f8")-np.mean(z,dtype="f8")
    m = moving(a,w)/w
    s = moving(a*a,w) - w*m*m
    variable = moving(a[1:]!=a[:-1],w-1)>0
    # Windows with unusually small variance are checked separately below.
    unstable = (s <= 1e-7 * (a@a)) & variable
    return a,m,s,variable,unstable

def pearson(x,y):
    x = x.astype("f8") - np.mean(x,dtype="f8")
    y = y.astype("f8") - np.mean(y,dtype="f8")
    den = np.sqrt((x@x)*(y@y))
    if den == 0:
        raise ValueError("Degenerate input to direct verification")
    return abs(float(x@y)/den)

def inspect_lead(q,r,intervals,w=19200):
    if not __debug__:
        raise ValueError("Enable assertions")
    assert np.isfinite(q).all() and np.isfinite(r).all()
    assert intervals and all(a[1]<b[0] for a,b in zip(intervals,intervals[1:]))
    off = -intervals[-1][1]+1
    assert off >= 0 and len(r)>=len(q)-off>=w
    x,u,xx,fx,ix = summary(q[off:],w)
    y,v,yy,fy,iy = summary(r[:len(x)],w)
    peak=0.
    discrepancy=0.
    starts=flat=checks=special=hits=lags=all_flat=0
    for lo,hi in intervals:
        for lag in range(lo,hi):
            j=-lag-off
            n=len(x)-j
            k=n-w+1
            assert j>=0 and k>=1
            starts+=k
            lags+=1
            variable=fx[j:] & fy[:k]
            good=int(variable.sum())
            flat+=k-good
            if not good:
                all_flat+=1
                continue
            slow=(ix[j:]|iy[:k]) & variable
            stable=variable & ~slow
            cov=moving(x[j:]*y[:n],w)
            cov-=w*u[j:]*v[:k]
            den=xx[j:]*yy[:k]
            den[~stable]=1.
            coeff=np.abs(cov)/np.sqrt(den)
            coeff[~stable]=0.
            for i in np.flatnonzero(slow):
                coeff[i]=pearson(q[i-lag:i-lag+w],r[i:i+w])
                special+=1
            # Recheck each strongest position, even if it does not alert.
            i=int(coeff.argmax())
            if not variable[i]:
                i=int(np.argmax(variable))
            check=pearson(q[i-lag:i-lag+w],r[i:i+w])
            checks+=1
            discrepancy=max(discrepancy,abs(check-coeff[i]))
            assert discrepancy<1e-6 and coeff.max()<=1.000001
            peak=max(peak,check)
            hits+=int(check>=.95)
    assert lags==checks+all_flat
    return dict(lags=lags,starts=starts,flat=flat,entirely_flat_lags=all_flat,
                directly_rechecked=checks,low_variance_recalculated=special,
                max_abs_direct=peak,max_difference=float(discrepancy),lags_at_least_095=hits)

def test():
    if not __debug__:
        raise ValueError("Enable assertions")
    rng=np.random.default_rng(513)
    count=0
    for trial in range(16):
        x=rng.normal(size=122)+1e3
        y=rng.normal(size=111)-500
        if trial%2:
            y[:60]=1
        if trial%3:
            x[25:80]=2
        ranges=[[-35,-29],[-17,-10]]
        out=inspect_lead(x,y,ranges,w=21)
        vals=[]
        flat=0
        for low,high in ranges:
            for lag in range(low,high):
                for t in range(len(x)+lag-20):
                    a,b=x[t-lag:t-lag+21],y[t:t+21]
                    if np.ptp(a)==0 or np.ptp(b)==0:
                        flat+=1
                    else:
                        vals.append(abs(float(np.corrcoef(a,b)[0,1])))
        assert abs(max(vals)-out["max_abs_direct"])<1e-9
        assert flat==out["flat"] and len(vals)+flat==out["starts"]
        count+=len(vals)
    y=47.-3*x[28:]
    assert inspect_lead(x,y,[[-30,-27]],21)["max_abs_direct"]>.9999999
    assert inspect_lead(x,np.ones(len(x)),[[-30,-27]],21)["entirely_flat_lags"]==3
    return dict(independent_pearsons=count,inverted=True,flat_preserved=True)

if __name__=="__main__":
    print(test())
