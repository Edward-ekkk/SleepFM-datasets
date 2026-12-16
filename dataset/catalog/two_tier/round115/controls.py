"""Controlled two-lead copy test. The frozen engine and admission state stay unchanged.

Input consists of cached, original 32 Hz templates, not labels. Use one process
per worker because the original peak detector caches FFTs by feature index.
"""
import numpy as np

FS=32
W=FS*600
PAIRS={'flow_abd':(0,3),'flow_chest':(0,2),'chest_abd':(2,3)}
LEADS=(1,2,0,3,0,3)
COLS=('trials','original_at_start','plus_two_features','plus_interior','native_check',
      'background_at_start','background_plus_two','background_plus_interior')
OFFSETS=[(30+i)*FS+r for i in range(10) for r in (0,13,31)]


def choose(signals):
    for j,arr in enumerate(signals):
        if np.isfinite(arr).all() and (np.std(arr[[0,2,3]],axis=1,dtype=np.float64)>1e-12).all():
            return j
    return None


def normalize(c):
    z=c-c.mean()
    n=np.linalg.norm(z)
    return z/n if n>1e-10 else np.zeros_like(z)


def templates(q,featurize,engine,original,start_kinds):
    co=engine.coarse(featurize(q,engine))
    forms={k:original[k][None,:] for k in start_kinds}
    for i in (2,3):
        forms[i]=normalize(co[i])[None,:]
        forms[i+2]=normalize(forms[i][0,1:-1])[None,:]
    return forms


def locate(a,forms,featurize,engine):
    f=featurize(a,engine)
    starts=[set() for _ in LEADS]
    for p in range(10):
        c=engine.coarse(f[:,p:])
        for i,m in forms.items():
            k=i-2 if i>=4 else i
            shift=10 if i>=4 else 0
            _,peaks,cut=engine.all_peaks(c[k],m,i)
            assert not cut
            starts[i].update((p+t-shift)*FS for _,t,_ in peaks)
    return starts


def near(hits,start):
    return [any(abs(x-start)<=12*FS for x in s) for s in hits]


def levels(found):
    return [int(any(found[:n]))for n in (2,4,6)]


def trial(q,background,original,featurize,engine,check=False):
    """Test retrieval of the specific known native shift, not whole-night sensitivity.

    Each feature uses a single input lead. Compute donor and reversed signals once
    and select per-feature hits. Verify this factorization by direct injections.
    """
    assert q.shape==background.shape==(4,W)
    a=np.pad(background,((0,0),(50*FS,50*FS)),mode='wrap')
    forms=templates(q,featurize,engine,original,sorted(original))
    engine.FFT_CACHE.clear()
    donor=locate(a,forms,featurize,engine)
    results={k:np.zeros(len(COLS),dtype=int)for k in PAIRS}
    leads=[0,2,3]
    x=q[leads].astype(np.float64)
    x-=x.mean(axis=1,keepdims=True)
    for t in OFFSETS:
        old=near(donor,t)
        b=a.copy()
        b[leads,t:t+W]=-q[leads]
        y=b[leads,t:t+W].astype(np.float64)
        y-=y.mean(axis=1,keepdims=True)
        cc=(x*y).sum(axis=1)/(np.linalg.norm(x,axis=1)*np.linalg.norm(y,axis=1))
        assert np.all(cc<-.995)
        new=near(locate(b,forms,featurize,engine),t)
        for key,pair in PAIRS.items():
            chosen=[new[k]if lead in pair else old[k]for k,lead in enumerate(LEADS)]
            if check and t in (OFFSETS[0],OFFSETS[16],OFFSETS[-1]):
                exact=a.copy()
                exact[list(pair),t:t+W]=-q[list(pair)]
                assert near(locate(exact,forms,featurize,engine),t)==chosen
            results[key]+=[1,*levels(chosen),1,*levels(old)]
    return {k:v.tolist()for k,v in results.items()}
