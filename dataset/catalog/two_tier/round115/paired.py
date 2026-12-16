"""Compare oxygen-selected and chest-selected starts in the same records.

Use the same donor segment for both tests. Add a thorax change feature for
all starts, then its edge-trimmed form. Keep every original coarse feature.
"""
import numpy as np

COLUMNS=('trials','original_at_start','plus_flow_abd','plus_interior_flow_abd',
         'plus_thorax','plus_interior_thorax','native_control','donor_bg_original',
         'donor_bg_all','lead_factorization_checks')


def selected(a,meta,kind):
    for j,row in enumerate(meta):
        if row['kind']!=kind:continue
        q=a[j]
        if np.isfinite(q).all() and (np.std(q[[0,2,3]],axis=1,dtype=np.float64)>1e-12).all():
            return j


def run(q,background,original,featurize,engine,base,check=False):
    forms=base.templates(q,featurize,engine,original,sorted(original))
    c=engine.coarse(featurize(q,engine))
    t=base.normalize(c[1])
    if 1 in original:
        # The frozen template can differ at the first sample if the preceding
        # 32 Hz sample was available. Keep its detector and trim from that.
        t=original[1]
    forms[1]=t[None,:]
    forms[6]=base.normalize(t[1:-1])[None,:]
    engine.FFT_CACHE.clear()
    def locate(a):
        f=featurize(a,engine)
        starts=[set()for i in range(7)]
        for p in range(10):
            u=engine.coarse(f[:,p:])
            for i,m in forms.items():
                k=(0,1,2,3,2,3,1)[i]
                shift=10 if i>=4 else 0
                _,peaks,cut=engine.all_peaks(u[k],m,i)
                assert not cut
                starts[i].update((p+s-shift)*base.FS for _,s,_ in peaks)
        return starts
    def found(v):
        raw=any(v[k]for k in original)
        both=raw or any(v[2:4])
        interior=both or any(v[4:6])
        chest=interior or v[1]
        return [int(x)for x in (raw,both,interior,chest,chest or v[6])]
    leads=[0,2,3]
    pad=50*base.FS
    a=np.pad(background,((0,0),(pad,pad)),mode='wrap')
    donor=locate(a)
    x=q[leads].astype(np.float64)
    x-=x.mean(axis=1,keepdims=True)
    z={key:np.zeros(len(COLUMNS),dtype=int)for key in base.PAIRS}
    for t in base.OFFSETS:
        old=base.near(donor,t)
        b=a.copy()
        b[leads,t:t+base.W]=-q[leads]
        y=b[leads,t:t+base.W].astype(np.float64)
        y-=y.mean(axis=1,keepdims=True)
        cc=(x*y).sum(axis=1)/(np.linalg.norm(x,axis=1)*np.linalg.norm(y,axis=1))
        assert np.all(cc<-.995)
        new=base.near(locate(b),t)
        for key,pair in base.PAIRS.items():
            hit=[new[k]if lead in pair else old[k]for k,lead in enumerate((*base.LEADS,2))]
            direct=check and t in (base.OFFSETS[0],base.OFFSETS[16],base.OFFSETS[-1])
            if direct:
                exact=a.copy()
                exact[list(pair),t:t+base.W]=-q[list(pair)]
                assert base.near(locate(exact),t)==hit
            z[key]+=[1,*found(hit),1,found(old)[0],found(old)[-1],int(direct)]
    return {k:v.tolist()for k,v in z.items()}
