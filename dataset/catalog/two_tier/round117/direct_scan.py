"""Find new native intervals relative to the original two-feature FFT schedule.

The final direct peak decision uses the scalar operation from round 115.
A batched product only selects rows for that decision. No limit is placed on
peaks, widths or number of distinct responses. All intervals are half open.
"""
from collections import Counter, defaultdict
import numpy as np

FS=32
WIDTH=600*FS
RADIUS=12*FS


def direct(series,templates,kind,engine):
    n=templates.shape[1]
    q=templates.astype(float)
    q-=q.mean(axis=1,keepdims=True)
    qlength=np.linalg.norm(q,axis=1)
    v=np.lib.stride_tricks.sliding_window_view(np.asarray(series,dtype=float),n)
    finite=np.isfinite(v).all(axis=1)
    a=np.where(finite[:,None],v,0.)
    a-=a.mean(axis=1,keepdims=True)
    norms=np.sqrt(np.einsum('ij,ij->i',a,a))
    valid=finite & (norms>1e-12)
    # Unit rows have sum of absolute products <= 1 by Cauchy-Schwarz.
    # 1e-9 is a conservative shortlist margin for 60 binary64 terms.
    aa=np.divide(a,norms[:,None],out=np.zeros_like(a),where=valid[:,None])
    assert n<=60 and np.isfinite(q).all() and np.all(qlength>1e-12)
    cutoff=.90 if kind==0 else .85
    hits={}
    for start in range(0,len(q),256):
        block=q[start:start+256]/qlength[start:start+256,None]
        sims=block@aa.T
        np.abs(sims,out=sims)
        ids=np.flatnonzero(sims.max(axis=1)>=cutoff-1e-9)+start
        for i in ids.tolist():
            u=templates[i].astype(float)
            u-=u.mean()
            length=np.linalg.norm(u)
            scores=np.divide(np.abs(a@u),norms*length,out=np.zeros(len(a)),where=valid)
            scores=np.minimum(scores,1.)
            ix=engine.ss.find_peaks(scores,height=cutoff)[0].tolist()
            if scores[0]>=cutoff and (len(scores)==1 or scores[0]>=scores[1]):ix.append(0)
            if len(scores)>1 and scores[-1]>=cutoff and scores[-1]>=scores[-2]:ix.append(len(scores)-1)
            if ix:hits[i]={p*10 for p in ix}
    return hits


def original(series,templates,kind,which,engine):
    ids=sorted(which)
    hits=defaultdict(set)
    for offset in range(0,len(ids),128):
        group=ids[offset:offset+128]
        engine.FFT_CACHE.clear()
        _,hist,cut=engine.all_peaks(series,templates[group],kind)
        assert not cut
        for row,p,_ in hist:hits[group[row]].add(int(p))
    return dict(hits)


def union(starts,ns):
    result=[]
    for at in sorted(starts):
        lo=max(0,at*FS-RADIUS)
        hi=min(ns-WIDTH+1,at*FS+RADIUS+1)
        assert 0<=lo<hi<=ns-WIDTH+1
        if result and lo<=result[-1][1]:result[-1][1]=max(result[-1][1],hi)
        else:result.append([lo,hi])
    return result


def subtract(new,old):
    extra=[]
    j=0
    for a,b in new:
        while j<len(old) and old[j][1]<=a:j+=1
        m=j
        while m<len(old) and old[m][0]<b:
            lo,hi=old[m]
            if lo>a:extra.append([a,lo])
            a=max(a,hi)
            m+=1
        if a<b:extra.append([a,b])
    return extra


def scan(engine,bank,features,n,same=(),verify=None):
    # bank[kind] is in query order, then region 0, 1, 2.
    tally=[Counter(),Counter()]
    changes=[]
    query_rows=set()
    old_subset=set()
    phases=[engine.coarse(features[:,ph:])for ph in range(10)]
    for k,m in enumerate(bank):
        assert len(m)%3==0 and len(m)==len(bank[0])
        out=tally[k]
        new=defaultdict(set)
        old=defaultdict(set)
        active=set()
        for ph,coarse in enumerate(phases):
            c=coarse[k]
            assert len(c)>=m.shape[1]
            got=direct(c,m,k,engine)
            keys={i for i in got if i//3 not in same}
            was=original(c,m,k,keys,engine)
            if verify is not None:verify(k,ph,c,m,got,was)
            for i,pts in got.items():
                if i//3 in same:
                    out['same_peaks']+=len(pts)
                    continue
                new[i].update(ph+x for x in pts)
                prior=was.get(i,set())
                if pts-prior:active.add(i)
                old[i].update(ph+x for x in prior)
        # For every new peak recover the old runs through all phases,
        # including those without a peak in the direct calculation.
        for ph,coarse in enumerate(phases):
            if not active:break
            for i,pts in original(coarse[k],m,k,active,engine).items():
                old[i].update(ph+x for x in pts)
        for i,pts in new.items():
            who=i//3
            key=who*6+k*3+i%3
            query_rows.add(who)
            out['direct']+=len(pts)
            out['shared']+=len(pts&old[i])
            if i not in active:continue
            delta=pts-old[i]
            assert delta
            old_subset.add(who)
            out['additional_peaks']+=len(delta)
            a=union(pts,n)
            b=union(old[i],n)
            extra=subtract(a,b)
            if extra:
                changes.append([key,extra])
                out['intervals']+=len(extra)
                out['new_lags']+=sum(hi-lo for lo,hi in extra)
        assert out['direct']==out['shared']+out['additional_peaks']
    return dict(kinds=[dict(v)for v in tally],segments=sorted(changes),
                with_direct=len(query_rows),with_added_peaks=len(old_subset),
                with_added_lags=len({j//6 for j,_ in changes}))


def test(engine,stable):
    rng=np.random.default_rng(117)
    proof=Counter()
    for n in [60,61,162,325]:
        r=rng.normal(size=n).astype('f')
        r[-min(60,n//2):]=2.
        if n>200:r[118]=np.nan
        m=rng.normal(size=(273,60)).astype('f')
        m[1]=r[:60]
        m[3]=-r[:60]
        m-=m.mean(axis=1,keepdims=True)
        m/=np.linalg.norm(m,axis=1,keepdims=True)
        for k in (0,1):
            fresh=direct(r,m,k,engine)
            old=original(r,m,k,range(len(m)),engine)
            engine.FFT_CACHE.clear()
            _,full,cut=engine.all_peaks(r,m,k)
            assert not cut
            baseline=defaultdict(set)
            for i,x,_ in full:baseline[i].add(x)
            assert old==baseline
            for i in range(len(m)):
                _,peaks,cut=stable.Engine(engine).all_peaks(r,m[i:i+1],k)
                assert fresh.get(i,set())=={p for _,p,_ in peaks}
                proof['scalar_rows']+=1
            assert fresh[1]==fresh[3]=={0}
    for _ in range(300):
        length=int(rng.integers(0,800))
        aa,bb=[set(int(x)for x in rng.integers(0,length+1,int(rng.integers(30))))for _ in range(2)]
        a=union(aa,WIDTH+length*FS)
        b=union(bb,WIDTH+length*FS)
        def expand(ranges):
            return {i for x,y in ranges for i in range(x,y)}
        assert expand(subtract(a,b))==expand(a)-expand(b)
        proof['intervals']+=1
    return dict(proof)
