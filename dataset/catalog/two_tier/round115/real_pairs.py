"""Revisit known alert pairs with respiratory features on both 1 s and 0.5 s origins.

We compare cached template starts only. Support gaps that cannot be compared
at the template itself use the original alternate anchor selector.
"""
from collections import Counter
import numpy as np


def regions(indices):
    if len(indices):
        yield from np.split(indices,np.flatnonzero(np.diff(indices)!=1)+1)


def scan(x,y,starts,engine,base,pilot,native):
    w=600*32
    n=y.shape[1]-w+1
    assert n>0
    def at(q):
        f=engine.coarse(pilot.features(q,engine))
        return {j:base.normalize(f[j])for j in [1,2,3] if np.isfinite(f[j]).all()}
    ref=[pilot.features(y[:,k:],engine)for k in (0,16)]
    support=native.support_at_every_start(y)
    qbits=tuple(native.bit_plane(z[::32])for z in native.support_at_every_start(x))
    rbits=native.reference_planes(support)
    c=Counter()
    highest=[0.,0.]
    def add(scores):
        top=sorted(abs(v)for v in scores)
        if len(top)<2:return False
        for k in range(2):
            highest[k]=max(highest[k],float(top[-1-k]))
        return True
    for t in sorted(set(starts)):
        c['templates']+=1
        q=x[:,t:t+w]
        forms=at(q)
        assert q.shape==(4,w)
        engine.FFT_CACHE.clear()
        masks=[np.zeros(n,dtype=bool)for _ in ref]
        for k,f in enumerate(ref):
            for phase in range(10):
                coarse=engine.coarse(f[:,phase:])
                for j,template in forms.items():
                    for trim in (0,1):
                        form=base.normalize(template[1:-1])if trim else template
                        if not np.any(form):continue
                        _,hits,cut=engine.all_peaks(coarse[j],form[None,:],j+3*trim)
                        assert not cut
                        for _,pos,_ in hits:
                            center=(phase+pos-10*trim)*32+16*k
                            left,right=max(0,center-384),min(n,center+385)
                            if right>left:masks[k][left:right]=True
        c['integer']+=int(masks[0].sum())
        c['half_only']+=int((masks[1]&~masks[0]).sum())
        for group in regions(np.flatnonzero(masks[0]|masks[1])):
            v=np.full((len(group),3),np.nan)
            lo=int(group[0])
            for k,lead in enumerate(native.leads):
                ix=group[support[k,group]]
                if not ix.size or not np.isfinite(q[lead]).all():continue
                for pos,value in native.correlation_group(x,y,t,ix.tolist(),lead).items():
                    v[pos-lo,k]=abs(value)
            good=np.isfinite(v).sum(axis=1)>=2
            c['native']+=int(good.sum())
            if good.any():
                ranked=np.sort(np.nan_to_num(v[good]),axis=1)
                add(ranked.max(axis=0))
                c['review']+=int((ranked[:,-1]>=.95).sum())
                c['strong']+=int((ranked[:,-2]>.995).sum())
            for g in regions(group[~good]):
                by_shift,positions=native.packed_anchor_selection(qbits,rbits,int(t),int(g[0]),int(g[-1])+1)
                scores=native.scheduled_correlations(x,y,positions)
                for pos in g.tolist():
                    levels=[native.level([abs(t)for t in scores[a]])for a in by_shift.get(pos,()) if add(scores[a])]
                    if not levels:c['unsupported']+=1
                    else:
                        c['fallback']+=1
                        c['review']+=int(max(levels)>0)
                        c['strong']+=int(max(levels)==2)
    assert c['integer']+c['half_only']==c['native']+c['fallback']+c['unsupported']
    return dict(counts=dict(c),max_abs=highest[0],max_second_abs=highest[1])
