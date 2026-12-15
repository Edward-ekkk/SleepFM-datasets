"""Build signal-only screening windows from the two Zenodo 7822289 packages.

Intermediate waveforms stay outside version control. Requires the round103
dependencies. No events or model outputs are consulted in template selection.
"""
import os
for key in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS"):
    os.environ[key]="1"
from pathlib import Path
from hashlib import sha256
import argparse
import sys
import json
import numpy as np

HERE=Path(__file__).resolve().parent
FS=32
WINDOW=600
SAMPLES=FS*WINDOW
ALG_HASH="d6d24b95600a59b7244a9a68193ff7bb46a2a9ca56c191c0273ef7e4bc492f16"
sys.path.insert(0,str(HERE.parents[2]/"experiment_ready/remaining_v1"))
import dedup_algorithm as alg
assert sha256(Path(alg.__file__).read_bytes().replace(b"\r\n",b"\n")).hexdigest()==ALG_HASH


def reconstruct(files,reader,folder):
    sys.path.insert(0,str(HERE.parent/"round103"))
    from read_archives import process
    from read_psg import resampled_view
    specs=json.loads((HERE.parent/"round100/ranges.json").read_bytes())
    groups=json.loads((HERE.parent/"round100/paired.json").read_bytes())["sources"]
    expected=json.loads((HERE.parent/"round103/complete.json").read_bytes())
    folder.mkdir(mode=0o700,parents=True,exist_ok=True)
    records=[]
    def visit(hdr,raw,ref,views):
        assert json.loads(json.dumps([x[0] for x in views]))==expected[len(records)]["views"]
        x,a,_=resampled_view(hdr,raw,ref["primary_flow"])
        y,b,_=resampled_view(hdr,raw,ref["alternative_flow"])
        assert np.array_equal(x[1:],y[1:]) and np.array_equal(a[1:],b[1:])
        values,valid=np.vstack([x,y[0]]),np.vstack([a,b[0]])
        path=folder/(ref["key"]+".npz")
        np.savez_compressed(path,signal=values,valid=valid)
        records.append(dict(key=ref["key"],file_sha256=sha256(path.read_bytes()).hexdigest(),
                            sha256=[sha256(row.astype("<f4").tobytes()).hexdigest() for row in values],
                            duration=hdr["seconds"],signal_data_sha256=views[0][0]["signal_data_sha256"]))
    for path,spec,group in zip(files,specs,groups,strict=True):
        for _,clock in process(path,reader,spec,group,visit=visit):
            assert json.loads(json.dumps(clock))==expected[len(records)-1]["clock"]
    assert len(records)==33
    (folder/"records.json").write_text(json.dumps(records),encoding="utf8")


def unpack(folder,d):
    path=folder/(d["key"]+".npz")
    assert sha256(path.read_bytes()).hexdigest()==d["file_sha256"]
    with np.load(path,allow_pickle=False) as z:
        x,m=z["signal"],z["valid"]
    assert x.dtype==np.float32 and m.dtype==bool and x.shape==m.shape==(5,d["duration"]*32)
    assert np.isfinite(x).all() and [sha256(t.astype("<f4").tobytes()).hexdigest() for t in x]==d["sha256"]
    return x,m


def select(x,m):
    """Keep the original six. Add anchors with two usable respiratory leads.

    Primary and alternative flows share SpO2 and thoracic features. Keep the
    union of their supported selections. If starts at minute spacing give
    fewer than two distinct starts, search the valid starts at second spacing.
    """
    _,ft=alg.signal_features(x[:4])
    total=ft.shape[1]
    counts=np.pad(np.cumsum(~m.reshape(5,-1,FS).all(axis=2),axis=1),((0,0),(1,0)))
    good=counts[:,WINDOW:]==counts[:,:-WINDOW]
    possible=np.arange(900,total-1500+1,60,dtype=int)
    chosen={}
    def filters(t,flow):
        leads=[flow,2,3]
        if good[leads,t].sum()<2:
            return False
        a=x[leads,t*FS:(t+WINDOW)*FS]
        return (good[leads,t] & (np.std(a,axis=1,dtype=np.float64)>1e-12)).sum()>=2
    def schedule(grid,flow=None):
        for kind in (0,1):
            for region,starts in enumerate(np.array_split(grid,3)):
                best=-1
                winner=None
                for t in starts:
                    if flow is not None and not good[[flow,2,3],t].sum()>=2:
                        continue
                    part=ft[kind,t:t+WINDOW]
                    if not kind and np.mean((part>=50)&(part<=100))<.99:
                        continue
                    c=alg.coarse(part)
                    sd=float(np.std(c,dtype=np.float64))
                    if not(sd>1e-10 and np.count_nonzero(np.abs(np.diff(c))>.05*sd)>=12):
                        continue
                    score=float(np.std(part,dtype=np.float64))
                    if score<=max(best,1e-10):
                        continue
                    if flow is not None and not filters(t,flow):
                        continue
                    best=score
                    winner=int(t)
                if winner is None:
                    continue
                label="original" if flow is None else ("primary_supported" if flow==0 else "alternative_supported")
                chosen.setdefault((winner,kind),[]).append(label)
    schedule(possible)
    for flow in (0,4):
        schedule(possible,flow)
        if len({t for t,k in chosen if filters(t,flow)})<2:
            idx=np.arange(900,total-1500+1)
            ok=good[[flow,2,3]][:,idx].sum(axis=0)>=2
            schedule(idx[ok],flow)
    out=[]
    for (t,kind),modes in chosen.items():
        c=alg.coarse(ft[kind,t:t+WINDOW])
        c-=c.mean()
        c=(c/np.linalg.norm(c)).astype(np.float32)
        out.append((dict(start=t,kind=kind,methods=modes,
                         supported=[bool(filters(t,k)) for k in [0,4]]),c))
    return out


def build(folder,dest):
    if not __debug__:
        raise ValueError("Assertions must be enabled")
    docs=json.loads((folder/"records.json").read_bytes())
    pairs=json.loads((HERE.parent/"round103/complete.json").read_bytes())
    assert len(docs)==len({r["key"]for r in docs})==len(pairs)==33
    tags,coarse,signals,valid=[],[],[],[]
    key_starts={}
    for d,old in zip(docs,pairs):
        assert d["key"]==old["clock"]["key"] and old["clock"]["signal_sha256"]==d["signal_data_sha256"]
        x,m=unpack(folder,d)
        out=select(x,m)
        for q,c in out:
            pair=(d["key"],q["start"])
            if pair not in key_starts:
                key_starts[pair]=len(signals)
                start=q["start"]*FS
                signals.append(x[:,start:start+SAMPLES].copy())
                valid.append(m[:,start:start+SAMPLES].copy())
            tags.append(dict(key=d["key"],template=key_starts[pair],**q))
            coarse.append(c)
    dest.mkdir(mode=0o700,parents=True,exist_ok=True)
    assert len({t["key"] for t in tags})==33
    np.savez_compressed(dest/"templates.npz",x=np.stack(signals),m=np.stack(valid),c=np.stack(coarse))
    (dest/"anchors.json").write_text(json.dumps(tags,indent=2)+"\n",encoding="utf8",newline="\n")
    return tags


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("folder",type=Path)
    ap.add_argument("--archives",type=Path,nargs=2)
    ap.add_argument("--unrar",default="unrar")
    args=ap.parse_args()
    if args.archives:
        reconstruct(args.archives,args.unrar,args.folder)
    build(args.folder,args.folder)
