"""Synthetic controls of the immutable template and ordinary native lag code.

This tests already variable templates. It does not establish recall on any
subject and does not alter the fallback or admissions.
"""
import os
for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):
    os.environ[k]='1'
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[2]/'experiment_ready/remaining_v1'))
import dedup_algorithm as eng
SIGNATURE="d6d24b95600a59b7244a9a68193ff7bb46a2a9ca56c191c0273ef7e4bc492f16"
FS=32
W=600*FS


def run():
    if not __debug__ or sha256(Path(eng.__file__).read_bytes().replace(b'\r\n',b'\n')).hexdigest()!=SIGNATURE:
        raise RuntimeError("Enable assertions and verify deduplication source")
    rng=np.random.default_rng(107)
    q=rng.normal(size=(4,W)).astype(np.float32)
    q[1]=np.repeat(rng.integers(85,100,size=60),FS*10)
    q[2]*=np.repeat(rng.uniform(.2,2.5,size=60),FS*10)
    template=eng.coarse(eng.signal_features(q)[1])
    template-=template.mean(axis=1,keepdims=True)
    template/=np.linalg.norm(template,axis=1,keepdims=True)
    bg=rng.normal(size=(4,W+90*FS)).astype(np.float32)
    bg[1]+=93
    cache=eng.ExactLagFFTCache(mode="full")
    eng.FFT_CACHE.clear()
    def scan(x):
        features=eng.signal_features(x)[1]
        hits=[set(),set()]
        for p in range(10):
            coarse=eng.coarse(features[:,p:])
            for kind in [0,1]:
                _,peaks,cut=eng.all_peaks(coarse[kind],template[kind:kind+1],kind)
                assert not cut
                hits[kind].update((p+t)*FS for _,t,_ in peaks)
        return hits
    noise=scan(bg)
    assert not any(noise)
    signs=[]
    for mask in product([1,-1],repeat=3):
        factor=np.asarray([mask[0],1,mask[1],mask[2]],np.float32)
        counts=[0,0]
        exact=0
        for phase,residual in product(range(10),[0,13,31]):
            start=(30+phase)*FS+residual
            x=bg.copy()
            x[:,start:start+W]=q*factor[:,None]
            hits=scan(x)
            for k,z in enumerate(hits):
                counts[k]+=int(any(abs(start-t)<=12*FS for t in z))
            t=min(hits[0]|hits[1],key=lambda i:abs(i-start))
            assert abs(start-t)<=12*FS
            lo=max(0,t-12*FS)
            coeff=cache.curves(x[:,lo:t+W+12*FS],q)
            assert np.all(coeff[:,start-lo]>.995)
            exact+=1
        assert counts==[30,30] and exact==30
        signs.append(dict(flow_chest_abdomen_sign=mask,oxygen=counts[0],thorax=counts[1],native=exact))
    # A copy confined to two leads cannot guarantee a candidate in stage one.
    x=bg.copy()
    start=37*FS+13
    x[[0,3],start:start+W]=-q[[0,3]]
    bait=scan(x)
    native=cache.curves(x[:,start:start+W],q)
    assert not any(bait) and np.sum(native[:,0]>.995)==2
    # Supplemental control only. Use an independent template matrix for
    # flow/abdomen first-difference magnitudes. Never reuse the ordinary cache.
    def extra(z):
        resp=z[[0,3]]
        d=np.abs(np.diff(resp,axis=1,prepend=resp[:,:1]))
        return d.reshape(2,-1,FS).mean(axis=2,dtype=np.float64).astype(np.float32)
    eng.FFT_CACHE.clear()
    templates=eng.coarse(extra(q))
    templates-=templates.mean(axis=1,keepdims=True)
    templates/=np.linalg.norm(templates,axis=1,keepdims=True)
    def supplemental(z):
        r=extra(z)
        hits=set()
        for k in [0,1]:
            for ph in range(10):
                c=eng.coarse(r[:,ph:])
                _,peaks,cut=eng.all_peaks(c[k],templates[k:k+1],k+2)
                assert not cut
                hits.update((ph+t)*FS for _,t,_ in peaks)
        return hits
    assert not supplemental(bg)
    supplementary=0
    for phase,residual in product(range(10),[0,13,31]):
        at=(30+phase)*FS+residual
        r=bg.copy()
        r[[0,3],at:at+W]=-q[[0,3]]
        coarse_hits=supplemental(r)
        if not coarse_hits:continue
        t=min(coarse_hits,key=lambda s:abs(at-s))
        if abs(at-t)>12*FS:continue
        lo=t-12*FS
        rr=cache.curves(r[:,lo:t+W+12*FS],q)
        assert np.sum(rr[:,at-lo]>.995)>=2
        supplementary+=1
    eng.FFT_CACHE.clear()
    return dict(algorithm_sha256=SIGNATURE,query_seconds=600,coarse_phases=10,
                flow_abdomen_supplemental=dict(tests=30,located=supplementary,independent_noise_triggered=False),
                subsecond_offsets=[0,13,31],complete_copy_controls=240,
                independent_noise_triggered=False,complete_copy_results=signs,
                inverted_flow_abdomen_only=dict(coarse_hit=False,native_if_supplied_correct_shift=2))


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
