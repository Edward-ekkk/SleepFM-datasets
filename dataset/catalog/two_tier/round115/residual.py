"""Study sub-second sensitivity, keeping the known offset for scoring only.

Use the last fully observed template whose start differs from BOTH training
controls. Every 32 Hz residual is tested once, varying integer phase as well.
Use half-second bins as an additional search origin only for missed cases.
"""
import numpy as np

COLUMNS=('opportunities','retrieved','after_half_second','after_quarter_seconds',
         'native_control','background_integer','background_all_phases')


def distinct(a,meta,paired):
    seen={meta[i]['start_seconds']for i in [paired.selected(a,meta,k)for k in (0,1)]if i is not None}
    for j in reversed(range(len(a))):
        q=a[j]
        if meta[j]['start_seconds']in seen:continue
        if np.isfinite(q).all() and (np.std(q[[0,2,3]],axis=1,dtype=np.float64)>1e-12).all():
            return j


def stress(q,background,featurize,engine,base,offsets):
    assert q.shape==background.shape==(4,base.W)
    forms=base.templates(q,featurize,engine,{},[])
    chest=base.normalize(engine.coarse(featurize(q,engine))[1])
    forms[1]=chest[None,:]
    forms[6]=base.normalize(chest[1:-1])[None,:]
    engine.FFT_CACHE.clear()
    def peaks(a,skip,subset):
        f=featurize(a[:,skip:],engine)
        starts={lead:set()for lead in subset}
        for p in range(10):
            c=engine.coarse(f[:,p:])
            for k,m in forms.items():
                lead=(1,2,0,3,0,3,2)[k]
                if lead not in starts:continue
                delta=10 if k>=4 else 0
                _,hits,cut=engine.all_peaks(c[(0,1,2,3,2,3,1)[k]],m,k)
                assert not cut
                starts[lead].update(skip+(p+s-delta)*base.FS for _,s,_ in hits)
        return starts
    def close(d,pair,t):
        return any(abs(p-t)<=12*base.FS for lead in pair for p in d[lead])
    z={key:np.zeros(len(COLUMNS),dtype=int)for key in base.PAIRS}
    leads=[0,2,3]
    pad=50*base.FS
    a=np.pad(background,((0,0),(pad,pad)),mode='wrap')
    bg=[peaks(a,k,leads)for k in (0,16,8,24)]
    for t in offsets:
        b=a.copy()
        b[leads,t:t+base.W]=-q[leads]
        assert np.array_equal(b[leads,t:t+base.W],-q[leads])
        assert (np.std(q[leads],axis=1,dtype=np.float64)>1e-12).all()
        shifts={}
        for key,pair in base.PAIRS.items():
            flags=[]
            for skip in (0,16,8,24):
                if skip not in shifts:shifts[skip]=peaks(b,skip,leads)
                flags.append(close(shifts[skip],pair,t))
                if flags[-1]:break
            z[key]+=[1,int(flags[0]),int(any(flags[:2])),int(any(flags)),1,
                     int(close(bg[0],pair,t)),int(any(close(d,pair,t)for d in bg))]
    return {k:v.tolist()for k,v in z.items()}
