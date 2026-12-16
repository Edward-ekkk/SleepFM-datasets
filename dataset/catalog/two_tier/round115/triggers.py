"""Trace original signed alerts back to any frozen peak with the same lag."""
import numpy as np


def audit(engine,stable,features,templates,meta,n,positive,negative):
    # The original alternate start preserves v - u, even when its absolute
    # placement differs from the original 600-second template.
    original=engine
    direct=stable.Engine(engine)
    original.FFT_CACHE.clear()
    events=[(sign,v-u)for sign,anchors in [(1,positive),(-1,negative)]for u,v in sorted(anchors)]
    out=[dict(sign=sign,original=0,constant=0,direct=0,oxygen=0,thorax=0)for sign,d in events]
    for j,row in enumerate(meta):
        kind=row['kind']
        original.FFT_CACHE.clear()
        for phase in range(10):
            c=engine.coarse(features[:,phase:])[kind]
            for label,detector in [('original',original),('direct',direct)]:
                _,peaks,cut=detector.all_peaks(c,templates[j:j+1],kind)
                assert not cut
                for _,p,score in peaks:
                    r=(p+phase)*32
                    q=row['start_seconds']*32
                    left=max(0,r-384)-q
                    right=min(n-19200,r+384)-q
                    for i,(_,d)in enumerate(events):
                        if left<=d<=right:
                            out[i][label]+=1
                            if label=='original':
                                v=c[p//10:p//10+60]
                                out[i]['constant']+=int(np.ptp(v)==0)
                                out[i]['thorax' if kind else 'oxygen']+=1
    return out
