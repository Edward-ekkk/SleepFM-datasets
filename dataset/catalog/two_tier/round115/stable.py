"""Direct 64-bit coarse correlations at all bins, for comparison only."""
from collections import Counter
import numpy as np


class Engine:
    def __init__(self,src,compare=False):
        self.src=src
        self.coarse=src.coarse
        self.signal_features=src.signal_features
        self.FFT_CACHE=src.FFT_CACHE
        self.count=Counter()
        self.compare=compare

    def all_peaks(self,series,templates,kind):
        assert templates.shape[0]==1
        u=templates[0].astype(float)
        u-=u.mean()
        length=np.linalg.norm(u)
        y=np.lib.stride_tricks.sliding_window_view(np.asarray(series,dtype=float),len(u))
        mask=np.isfinite(y).all(axis=1)
        a=np.where(mask[:,None],y,0.)
        a-=a.mean(axis=1,keepdims=True)
        vari=np.sqrt(np.einsum('ij,ij->i',a,a))
        good=mask & (vari>1e-12) & (length>1e-12)
        scores=np.divide(np.abs(a@u),vari*length,out=np.zeros(len(a)),where=good)
        scores=np.minimum(1.,scores)
        cutoff=.90 if kind==0 else .85
        ids=self.src.ss.find_peaks(scores,height=cutoff)[0].tolist()
        if scores[0]>=cutoff and (len(scores)==1 or scores[0]>=scores[1]):ids.append(0)
        if len(scores)>1 and scores[-1]>=cutoff and scores[-1]>=scores[-2]:ids.append(len(scores)-1)
        hit=[(0,k*10,float(scores[k]))for k in sorted(ids,key=lambda i:-float(scores[i]))]
        if self.compare:
            _,old,cut=self.src.all_peaks(series,templates,kind)
            assert not cut
            was={int(pos//10)for _,pos,v in old}
            self.count.update(tested=len(scores),valid=int(good.sum()),zero_range=int((mask&~good).sum()),
                              previous=len(was),direct=len(ids),both=len(was.intersection(ids)),
                              below=sum(int(scores[i]<cutoff) for i in was),
                              flat_at_previous_peak=sum(not good[i]for i in was),
                              direct_only=len(set(ids)-was))
        return np.array([scores.max()]),hit,[]


def test(src):
    engine=Engine(src)
    rng=np.random.default_rng(115)
    for n in [58,60]:
        q=rng.normal(size=n).astype('f')
        q-=q.mean()
        q/=np.linalg.norm(q)
        a=rng.normal(size=5*n)
        a[:n]=-q
        a[-n:]=q
        a[2*n:3*n]=3.
        _,hits,_=engine.all_peaks(a,q[None],1)
        assert sorted(k for _,k,v in hits if v>.999999)==[0,40*n]
        a[:n]=np.nan
        a[-n:]=2.
        assert not engine.all_peaks(a,q[None],1)[1]
    return True
