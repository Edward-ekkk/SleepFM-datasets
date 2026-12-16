"""Count which prior no-support lags remain inside a directly computed peak."""
import numpy as np


def count(engine,stable,features,templates,meta,n,intervals):
    shifts=np.concatenate([np.arange(a,b,dtype=np.int64) for a,b in intervals])
    assert len(shifts)==len(np.unique(shifts))
    orig=np.zeros(len(shifts),bool)
    variable=orig.copy()
    fresh=orig.copy()
    hits=0
    direct=stable.Engine(engine)
    for j,row in enumerate(meta):
        engine.FFT_CACHE.clear()
        kind=row['kind']
        for phase in range(10):
            c=engine.coarse(features[:,phase:])[kind]
            for detector in (engine,direct):
                _,peaks,cut=detector.all_peaks(c,templates[j:j+1],kind)
                assert not cut
                for _,p,score in peaks:
                    r=(p+phase)*32
                    q=row['start_seconds']*32
                    lo=max(0,r-384)-q
                    hi=min(n-19200,r+384)-q
                    a,b=np.searchsorted(shifts,[lo,hi+1])
                    if b<=a:continue
                    if detector is direct:
                        fresh[a:b]=True
                    else:
                        orig[a:b]=True
                        hits+=int(b-a)
                        if np.ptp(c[p//10:p//10+60])>0:variable[a:b]=True
    assert orig.all()
    return dict(reconstructed=len(shifts),all_origins_constant=int((~variable).sum()),
                variable=int(variable.sum()),surviving_original_lags=int(fresh.sum()),
                reconstructed_peak_lag_incidences=hits)
