"""Native 32 Hz checks for the newly covered reference start intervals.

The three respiratory signals are rows 0,2,3. Compare at every new lag.
If fewer than two leads are usable, repeat the frozen alternate-anchor
procedure. Failure to find support remains unresolved.
"""
from collections import Counter
import numpy as np


def verify_pair(template,reference,q0,segments,native,query_info,ref_info):
    c=Counter()
    strongest=[0.,0.]
    missed=[]
    flags=[]
    width=native.width
    assert template.shape==(4,width) and width==19200
    prev=-1
    for lo,hi in segments:
        assert prev<=lo<hi<=reference.shape[1]-width+1
        prev=hi
        c['intervals']+=1
        c['requested']+=hi-lo
        sub=reference[:,lo:hi-1+width]
        support=native.support_at_every_start(sub)
        assert support.shape==(3,hi-lo)
        pos=np.arange(lo,hi)
        values=np.full((len(pos),3),np.nan)
        for j,ch in enumerate(native.leads):
            if not np.isfinite(template[ch]).all():continue
            starts=pos[support[j]]
            if not len(starts):continue
            rs=native.correlation_group(template,reference,0,starts.tolist(),ch)
            for t,coef in rs.items():values[t-lo,j]=abs(coef)
            if rs:
                # Verify the leading magnitude and all threshold crossings
                # by independently centering the original arrays.
                best=max(rs,key=lambda t:abs(rs[t]))
                check={best}|{t for t,v in rs.items()if abs(v)>=.949999}
                for t in check:
                    z=template[ch].astype(float)
                    y=reference[ch,t:t+width].astype(float)
                    z-=z.mean()
                    y-=y.mean()
                    raw=float(z@y/(np.linalg.norm(z)*np.linalg.norm(y)))
                    assert abs(raw-rs[t])<=1e-6
                    values[t-lo,j]=abs(raw)
                    c['direct_checks']+=1
        good=np.isfinite(values).sum(axis=1)>=2
        c['native']+=int(good.sum())
        if good.any():
            ranked=np.sort(np.nan_to_num(values[good]),axis=1)
            for j in range(2):strongest[j]=max(strongest[j],float(ranked[:,-j-1].max()))
            ids=np.flatnonzero(ranked[:,-1]>=.95)
            c['review']+=len(ids)
            c['strong']+=int((ranked[:,-2]>.995).sum())
            for a in ids:
                flags.append([q0,int(pos[good][a]),'original'])
        lacking=pos[~good]
        if not len(lacking):continue
        q,qp=query_info()
        rp=ref_info()
        assert np.array_equal(q[:,q0:q0+width],template,equal_nan=True)
        for runs in np.split(lacking,np.flatnonzero(np.diff(lacking)>1)+1):
            candidates,pairs=native.packed_anchor_selection(qp,rp,q0,int(runs[0]),int(runs[-1])+1)
            scores=native.scheduled_correlations(q,reference,pairs)
            for p in runs.tolist():
                comparable=[]
                for a in candidates.get(p,()):
                    vals=sorted(abs(v)for v in scores[a])
                    if len(vals)<2:continue
                    comparable.append(native.level(vals))
                    for j in range(2):strongest[j]=max(strongest[j],float(vals[-j-1]))
                if not comparable:
                    c['unresolved']+=1
                    missed.append(p-q0)
                    continue
                c['fallback']+=1
                if max(comparable):
                    c['review']+=1
                    c['strong']+=int(max(comparable)==2)
                    flags.append([q0,p,'alternate'])
    assert c['requested']==c['native']+c['fallback']+c['unresolved']
    assert len(flags)==c['review']and len(missed)==c['unresolved']
    return dict(counts=dict(c),maxima=strongest,missing=missed,flags=flags)


def controls(native):
    w=19200
    rng=np.random.default_rng(117)
    x=rng.normal(size=(4,w+200)).astype('f')
    y=rng.normal(size=(4,w+200)).astype('f')
    y[[0,3],39:39+w]=-x[[0,3],:w]
    f=lambda:(x,tuple(native.bit_plane(t[::32])for t in native.support_at_every_start(x)))
    g=lambda:native.reference_planes(native.support_at_every_start(y))
    a=verify_pair(x[:,:w],y,0,[[2,39],[39,42]],native,f,g)
    assert a['counts']['strong']==1 and a['flags']==[[0,39,'original']]
    y[2:]=np.nan
    b=verify_pair(x[:,:w],y,0,[[39,42]],native,f,g)
    assert b['counts']['unresolved']==3 and not b['flags']
    y=-x.copy()
    y[2:,:64]=np.nan
    c=verify_pair(x[:,:w],y,0,[[0,1]],native,f,g)
    assert c['counts']['strong']==1 and c['flags']==[[0,0,'alternate']]
    return dict(reversal=1,unresolved=3,alternate=1)
