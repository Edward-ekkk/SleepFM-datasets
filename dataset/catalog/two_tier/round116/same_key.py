"""Measure recovery at the known common-clock lag for one rostered pair.

This study checks cached, preselected starts, without comparing labels.
"""
import numpy as np


def evaluate(templates,signals,meta,reference,delta,engine,stable,base,aux):
    assert reference.shape[0]==4
    direct=stable.Engine(engine)
    # Cache the two origins of the 1 Hz features once for all template starts.
    refs=[aux.features(reference[:,s:],engine)for s in (0,16)]
    coarse=[[engine.coarse(f[:,i:])for i in range(10)]for f in refs]
    out=[]
    for idx,entry in enumerate(meta):
        t=(entry['start_seconds']+delta)*32
        assert int(t)==t
        t=int(t)
        q=signals[idx]
        assert q.shape==(4,19200)
        row=dict(kind=entry['kind'],region=entry['region'],in_bounds=0<=t<=reference.shape[1]-19200)
        out.append(row)
        if not row['in_bounds']:continue
        resp=[]
        for lead in [0,2,3]:
            a=q[lead].astype(float)
            y=reference[lead,t:t+19200].astype(float)
            if not np.isfinite(a).all()or not np.isfinite(y).all()or min(a.std(),y.std())<=1e-12:continue
            resp.append(float(abs(np.corrcoef(a,y)[0,1])))
        row.update(comparable=len(resp),one_095=sum(v>=.95 for v in resp),two_0995=sum(v>.995 for v in resp)>=2)
        engine.FFT_CACHE.clear()
        old=False
        fixed=False
        hits=set()
        f=engine.coarse(aux.features(q,engine))
        for phase in range(10):
            k=entry['kind']
            c=coarse[0][phase][k]
            for alg in [engine,direct]:
                _,peaks,cut=alg.all_peaks(c,templates[idx:idx+1],k)
                assert not cut
                if any(abs((p+phase)*32-t)<=12*32 for _,p,_ in peaks):
                    if alg is engine:old=True
                    else:fixed=True
        for origin in (0,1):
            for phase in range(10):
                for k in (1,2,3):
                    if k in hits or not np.isfinite(f[k]).all():continue
                    for trim in (0,1):
                        m=base.normalize(f[k])
                        if trim:m=base.normalize(m[1:-1])
                        if not m.any():continue
                        _,peaks,cut=direct.all_peaks(coarse[origin][phase][k],m[None,:],k+trim*3)
                        assert not cut
                        if any(abs((p+phase-10*trim)*32+origin*16-t)<=12*32 for _,p,_ in peaks):
                            hits.add(k)
                            break
            if origin==0:row['extra_integer']=len(hits)
        row.update(fft=old,direct=fixed,extra_any=len(hits))
    return out
