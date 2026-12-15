"""Screen displaced or cropped copies, keeping review flags separate from identity.

Run beside a hash-verified copy of the public dedup_algorithm.py or inside
the catalogue. All waveform and candidate-level buffers are private.
"""
import os
for name in ("OMP_NUM_THREADS","MKL_NUM_THREADS","OPENBLAS_NUM_THREADS"):
    os.environ[name]="1"
import argparse
from collections import Counter,defaultdict
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
W=600*32
SIG="d6d24b95600a59b7244a9a68193ff7bb46a2a9ca56c191c0273ef7e4bc492f16"
path=HERE/"dedup_algorithm.py"
if not path.exists():
    path=HERE.parents[2]/"experiment_ready/remaining_v1/dedup_algorithm.py"
if not __debug__ or sha256(path.read_bytes().replace(b"\r\n",b"\n")).hexdigest()!=SIG:
    raise ValueError("Check engine signature and enable assertions")
spec=importlib.util.spec_from_file_location("dedup_algorithm",path)
algo=importlib.util.module_from_spec(spec)
spec.loader.exec_module(algo)


def table(folder):
    rows=json.loads((folder/"anchors.json").read_bytes())
    with np.load(folder/"templates.npz",allow_pickle=False) as z:
        x,m,c=z["x"],z["m"],z["c"]
    assert len(rows)==len(c) and x.shape==m.shape==(len({t["template"] for t in rows}),5,W)
    assert c.shape[1]==60 and np.isfinite(c).all() and np.isfinite(x).all()
    assert x.dtype==np.float32 and m.dtype==bool and c.dtype==np.float32
    assert len({r["key"] for r in rows})==33
    assert all(sum(t["key"]==key and "original" in t["methods"] for t in rows)==6 for key in {t["key"] for t in rows})
    bykind=[np.array([i for i,r in enumerate(rows) if r["kind"]==k]) for k in (0,1)]
    matrices=[c[g] for g in bykind]
    original={(r["template"],r["kind"]) for r in rows if "original" in r["methods"]}
    byid={r["template"]:r for r in rows}
    assert set(byid)==set(range(len(x)))
    for r in rows:
        b=byid[r["template"]]
        assert (r["key"],r["start"],r["supported"])==(b["key"],b["start"],b["supported"])
    views=[x[:,[flow,1,2,3],:].copy() for flow in (0,4)]
    for v in views:v.flags.writeable=False
    algo.FFT_CACHE.clear()
    return dict(info=rows,base=byid,queries=views,valid=m.all(axis=2),idx=bykind,
                matrices=matrices,original=original,cache=algo.ExactLagFFTCache(mode="full"))


def coarse(data,f):
    """Preserve all ten phases, even when peak lists overlap."""
    peaks={}
    for phase in range(10):
        c=algo.coarse(f[:,phase:])
        for k in (0,1):
            if c.shape[1]<60:continue
            _,hits,cut=algo.all_peaks(c[k],data["matrices"][k],k)
            assert not cut
            for i,t,_ in hits:
                idx=data["info"][data["idx"][k][i]]["template"]
                pos=(int(idx),int(t)+phase)
                peaks[pos]=peaks.get(pos,False) or (idx,k) in data["original"]
    return peaks


def supported_windows(mask):
    offset=np.pad(np.cumsum(~mask,axis=1,dtype=np.int32),((0,0),(1,0)))
    return offset[:,W:]==offset[:,:-W]


def screen(data,ref,mask=None,self_key=None,keep=False):
    """Reference channels are flow, oxygen, thorax, abdomen, optional second flow.

    Coarse screening uses oxygen and thoracic activity once per physical pair.
    Native scans test all flow combinations. A boundary mark is not erased
    from the physical trace when looking for copies. Separate counters retain
    whether two usable channels supported each of the tested shifts.
    """
    assert ref.dtype==np.float32 and ref.ndim==2 and ref.shape[0] in (4,5)
    assert ref.shape[1]>=W
    if mask is not None:assert ref.shape==mask.shape and mask.dtype==bool
    _,f=algo.signal_features(ref[:4])
    peaks=coarse(data,f)
    counts=Counter()
    keys=defaultdict(set)
    hits=[]
    max_corr=0.
    expected={r["key"] for r in data["info"]}
    self_seen=set()
    for (idx,t),original in sorted(peaks.items()):
        info=data["base"][idx]
        k=info["key"]
        same=k==self_key
        start=max(0,t-12)*32
        end=min(ref.shape[1],(t+612)*32)
        win=ref[:,start:end]
        assert win.shape[1]>=W
        if not same:
            counts["positions"]+=1
            counts["original_positions" if original else "additional_positions"]+=1
            keys["with_peak"].add(k)
        good=np.isfinite(win)
        if mask is not None:good &= mask[:,start:end]
        eligible=supported_windows(good)
        for i,flow in enumerate((0,4)):
            query=data["queries"][i][idx]
            qmask=data["valid"][idx,[flow,2,3]]
            qok=np.std(query[[0,2,3]],axis=1,dtype=np.float64)>1e-12
            assert bool(np.sum(qok&qmask)>=2)==info["supported"][i]
            for rflow in ([0,4] if ref.shape[0]==5 else [0]):
                compare=win[[rflow,1,2,3]]
                curves=data["cache"].curves(compare,query,template_key=(idx,i))
                possible=eligible[[rflow,2,3]] & qmask[:,None] & qok[:,None]
                # ExactLagFFTCache suppresses a row if the full supplied span
                # is nonfinite. Never count such a row as a supported test.
                possible &= np.isfinite(compare[[0,2,3]]).all(axis=1)[:,None]
                variable=(np.std(np.nan_to_num(compare[[0,2,3]]),axis=1,dtype=np.float64)>1e-12)
                possible &= variable[:,None]
                strong=(curves>.995).sum(axis=0)>=2
                high=curves.max(axis=0)>=.95
                if same:
                    if t==info["start"] and rflow==flow:
                        assert strong[t*32-start]
                        self_seen.add((idx,flow))
                    continue
                counts["native_comparisons"]+=1
                counts["native_lags"]+=len(high)
                counts["single_or_higher_lags"]+=int(high.sum())
                counts["two_lead_strong_lags"]+=int(strong.sum())
                usable=possible.sum(axis=0)>=2
                counts["two_channel_mask_lags"]+=int(usable.sum())
                if usable.any():keys["any_two_channel_mask"].add(k)
                if not usable.all():keys["partial_mask"].add(k)
                max_corr=max(max_corr,float(curves.max()))
                if high.any():
                    keys["review"].add(k)
                    if strong.any():keys["strong"].add(k)
                    if (high&usable).any():keys["review_supported"].add(k)
                    if (np.sum((curves>.995)&possible,axis=0)>=2).any():keys["strong_supported"].add(k)
                    if keep:
                        hits.append(dict(query=k,query_flow=flow,reference_flow=rflow,
                                         query_start=info["start"],reference_start=t,
                                         lag_from_start_samples=(np.flatnonzero(high)+start-t*32).tolist(),
                                         scores=curves[:,high].T.tolist()))
    if self_key is not None:
        expected.remove(self_key)
        anchors={idx for idx,row in data["base"].items() if row["key"]==self_key}
        assert len(self_seen)==2*len(anchors)
    counts["query_records"]=len(expected)
    counts["self_templates_verified"]=len(self_seen)
    for tag in ("with_peak","any_two_channel_mask","partial_mask","review","strong","review_supported","strong_supported"):
        assert keys[tag]<=expected
        counts[tag+"_pairs"]=len(keys[tag])
    return dict(counts=dict(counts),max_abs_correlation=max_corr,flagged_keys=sorted(keys["review"]),hits=hits)


def controls(data):
    """One implanted, shifted and sign-reversed template plus independent noise."""
    rng=np.random.default_rng(106)
    idx=next(i for i,t in data["base"].items() if all(t["supported"]))
    q=data["queries"][0][idx]
    assert np.isfinite(q).all()
    ref=rng.normal(size=(4,W+32*130)).astype(np.float32)
    ref[1]=93+ref[1]
    neg=screen(data,ref)
    assert neg["counts"]["review_pairs"]==0
    start=37*32+13
    ref[:,start:start+W]=q
    ref[0]*=-2
    positive=screen(data,ref,keep=True)
    relevant=[h for h in positive["hits"] if h["query"]==data["base"][idx]["key"] and
              h["query_start"]==data["base"][idx]["start"] and h["query_flow"]==0]
    assert any(any(h["reference_start"]*32+lag==start and sum(v>.995 for v in corr)>=2
                   for lag,corr in zip(h["lag_from_start_samples"],h["scores"])) for h in relevant)
    return dict(noise_review_pairs=0,inserted_offset_samples=start,implanted_pair_at_exact_lag=True,
                sign_inverted_flow=True,seconds=600)
