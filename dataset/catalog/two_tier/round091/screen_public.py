"""Check the archived queries on 102 selected public reference views, at all ten coarse phases."""
from collections import Counter
from io import BytesIO
from pathlib import Path
import argparse
import csv
import json
import numpy as np
from restore import ALGORITHM,HERE,previous,inputs,screen

FS,WIDTH=32,600*32
LEADS=(0,2,3)


def load_ref(ref,cache):
    if cache is None:
        return screen.reference_data(ref)
    h=ref["source_descriptor"]["source_published_sha256"]
    content=(cache/(h+".npz")).read_bytes()
    assert screen.digest(content)==h
    with np.load(BytesIO(content),allow_pickle=False) as z:
        values=z["x"].astype("<f4")
        valid=z["signal_valid_1s"]
    assert list(values.shape)==ref["expected_shape"]
    for multiplier in (1,100):
        x=values.copy()
        x[1]*=multiplier
        buf=BytesIO()
        np.savez_compressed(buf,x=x,signal_valid_1s=valid)
        if screen.digest(buf.getvalue())==ref["source_sha256"]:
            return x
    raise ValueError("Historical reference archive mismatch")


def probes(rows,scratch):
    queries={}
    for q in rows:
        name=q["record_id"]
        data=(scratch/(name+"_verified.npz")).read_bytes()
        assert screen.digest(data)==q["template_archive_sha256"]
        with np.load(BytesIO(data),allow_pickle=False) as z:
            signals=z["signal32"]
            coarse=z["coarse"]
        assert signals.shape==(6,4,19200) and coarse.shape==(6,60)
        queries[name]=[(d["kind"],coarse[i],signals[i]) for i,d in enumerate(q["templates"])]
    return queries


def coarse_scan(queries,x,algo):
    """Use one immutable matrix per feature kind, keeping all peaks."""
    peaks={k:set() for k in queries}
    _,features=algo.signal_features(x)
    for kind in (0,1):
        ids=[(k,i) for k,probes in queries.items() for i,t in enumerate(probes) if t[0]==kind]
        mat=np.stack([queries[k][i][1] for k,i in ids])
        algo.FFT_CACHE.clear()
        for phase in range(10):
            c=algo.coarse(features[:,phase:])
            if c.shape[1]<60:
                raise ValueError("Insufficient reference duration")
            _,hits,truncated=algo.all_peaks(c[kind],mat,kind)
            assert not truncated
            for idx,at,_ in hits:
                name,j=ids[idx]
                peaks[name].add((j,int(at)+phase))
    return peaks


def compare(key,q,probes,x,hits,cache):
    result=dict(query=key,peaks=len(hits),positions=0,insufficient_peaks=0,
        candidate_positions=0,strong_positions=0,peak_abs=None,direct_check_max_error=None)
    review=[]
    for i,anchor in sorted(hits):
        start=max(0,anchor-12)*FS
        stop=min(x.shape[1],(anchor+612)*FS)
        clip=x[:,start:stop]
        original=probes[i][2]
        assert stop-start>=WIDTH
        use=np.array([np.isfinite(clip[j]).all() and np.isfinite(original[j]).all()
                     and np.std(clip[j],dtype=np.float64)>1e-12 and np.std(original[j],dtype=np.float64)>1e-12 for j in LEADS])
        cc=cache.curves(clip,original,(key,i))
        n=cc.shape[1]
        result["positions"]+=n
        assert cc.shape==(3,stop-start-WIDTH+1)
        assert np.isfinite(cc).all()
        if use.any():
            rank,lag=np.unravel_index(np.argmax(cc[use]),cc[use].shape)
            k=np.array(LEADS)[use][rank]
            high=float(cc[use][rank,lag])
            a=original[k].astype("f8")
            b=clip[k,lag:lag+WIDTH].astype("f8")
            if np.std(b)>1e-12:
                err=abs(abs(float(np.corrcoef(a,b)[0,1]))-high)
                if err>1e-6:
                    raise ValueError("Direct lag check differs")
                result["direct_check_max_error"]=max(result["direct_check_max_error"] or 0,err)
            result["peak_abs"]=max(result["peak_abs"] or 0,high)
        flagged=np.any(cc>=.95,axis=0)
        strong=(cc>.995).sum(axis=0)>=2
        result["candidate_positions"]+=int(flagged.sum())
        result["strong_positions"]+=int(strong.sum())
        if use.sum()<2:
            result["insufficient_peaks"]+=1
        if use.sum()<2 or flagged.any():
            offset=q["templates"][i]["start_seconds"]*FS
            review.append(dict(index=i,reference_center_seconds=anchor,shift_range=[start-offset,start-offset+n],
                               eligible_leads=[screen.ROLES[j] for j,u in zip(LEADS,use) if u],
                               candidate_shift_ranges=screen.interval_runs(flagged) if flagged.any() else []))
    return result,review


def run(scratch,out,cache,pilot=False):
    rows=inputs()
    refs=json.loads((HERE/"references.json").read_bytes())
    assert len(refs)==len({tuple(r["canonical_key"]) for r in refs})==102
    assert Counter(r["canonical_key"][0] for r in refs)=={"PSG_IPA":20,"respiration_insomnia":82}
    if pilot:
        rows=rows[:5]
        refs=refs[:2]
    targets=probes(rows,scratch)
    algo=previous.batch.load_algorithm(ALGORITHM)
    fft=algo.ExactLagFFTCache(mode="full")
    held=[]
    results=[]
    for idx,ref in enumerate(refs):
        x=load_ref(ref,cache)
        peaks=coarse_scan(targets,x,algo)
        for q in rows:
            k=q["record_id"]
            row,unresolved=compare(k,q,targets[k],x,peaks[k],fft)
            row.update(cohort=ref["canonical_key"][0],reference=ref["canonical_key"][1])
            if unresolved:
                held.append(dict(query=k,reference=ref["canonical_key"],checks=unresolved))
            results.append(row)
        if idx%10==0:
            print(idx+1,len(results),len(held),flush=True)
    assert len(results)==len(rows)*len(refs)
    sums={}
    for cohort in sorted(set(r["cohort"] for r in results)):
        subset=[r for r in results if r["cohort"]==cohort]
        sums[cohort]={k:sum(r[k] for r in subset) for k in ("peaks","positions","insufficient_peaks","candidate_positions","strong_positions")}
        sums[cohort].update(pairs=len(subset),pairs_with_peaks=sum(r["peaks"]>0 for r in subset),
            incomplete_pairs=sum(r["insufficient_peaks"]>0 for r in subset),
            peak_abs=max((r["peak_abs"] for r in subset if r["peak_abs"] is not None),default=None),
            direct_error=max((r["direct_check_max_error"] for r in subset if r["direct_check_max_error"] is not None),default=None))
    summary=dict(queries=len(rows),references=len(refs),algorithm_sha256=screen.ALGOHASH,phase_count=10,
        comparisons=len(results),by_source=sums,review_pairs=held,
        scope="Selected public references only. Counts include repeat lags across peaks. Insufficient support stays open. No training-reference recheck.")
    out.mkdir(exist_ok=True,parents=True)
    with (out/"pairs.csv").open("w",encoding="utf8",newline="") as stream:
        w=csv.DictWriter(stream,fieldnames=results[0].keys(),lineterminator="\n")
        w.writeheader()
        w.writerows(results)
    (out/"screen.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf8")
    print(sums)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scratch",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--cache",type=Path)
    parser.add_argument("--pilot",action="store_true")
    args=parser.parse_args()
    run(args.scratch,args.output,args.cache,args.pilot)
