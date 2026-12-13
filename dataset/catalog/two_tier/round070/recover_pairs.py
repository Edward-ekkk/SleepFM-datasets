"""Identify second-batch public waveform comparisons lacking a continuous two-lead anchor."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import importlib.util
from itertools import combinations
import json
from pathlib import Path
import re
import time

import numpy as np
import requests
from scipy.signal import resample_poly


FS=32
WIDTH=600*FS
LEADS=(0,2,3)
ROLES=("Flow","SpO2","Thor","Abdo")
REV="ad3aed2c4639a6487837166955fc1adde6cd4dc9"
MAT_ROOT="https://physionet-open.s3.amazonaws.com/challenge-2018/1.0.0/training/"
QHASH="64f63dbfc33f41831bbe1579c375c934a65b449e4e35bc45a7021d603affa917"
PHASH="df137ef979f265c1949cc2d344e3887e1635acc5d812c6cf2c868b52e41baf7f"
ALGOHASH="d6d24b95600a59b7244a9a68193ff7bb46a2a9ca56c191c0273ef7e4bc492f16"


def digest(data):
    return sha256(data).hexdigest()


def fetch(url,checksum):
    for attempt in range(4):
        try:
            r=requests.get(url,timeout=(15,120))
            if r.status_code in {429,500,502,503,504} and attempt<3:
                time.sleep(min(30,2**attempt))
                continue
            r.raise_for_status()
            if digest(r.content)!=checksum:
                raise ValueError("Source checksum discrepancy: "+url)
            return r.content
        except (requests.Timeout,requests.ConnectionError,requests.exceptions.ChunkedEncodingError):
            if attempt==3:
                raise
            time.sleep(2**attempt)


def interval_runs(mask):
    edges=np.flatnonzero(np.diff(mask,prepend=False,append=False))
    return list(zip(edges[::2].tolist(),edges[1::2].tolist()))


def support(x, width=WIDTH):
    """Start positions of 600-s pieces with two given finite, varying channels."""
    if width < 2:
        raise ValueError("A varying segment requires at least two samples")
    if x.shape[1] < width:
        return [[], [], []]
    supports=[]
    for k in LEADS:
        y=x[k]
        finite=np.isfinite(y)
        bad=np.r_[0,np.cumsum(~finite,dtype=np.int32)]
        changed=np.r_[0,np.cumsum(finite[1:] & finite[:-1] & (y[1:]!=y[:-1]),dtype=np.int32)]
        supports.append((bad[width:]==bad[:-width]) & (changed[width-1:]!=changed[:1-width]))
    return [interval_runs(supports[a]&supports[b]) for a,b in combinations(range(3),2)]


def merge(intervals):
    out=[]
    for a,b in sorted(intervals):
        if out and a<=out[-1][1]:
            out[-1][1]=max(b,out[-1][1])
        else:
            out.append([a,b])
    return out


def differences(q,r):
    return merge((r0-q1+1,r1-q0) for qs,rs in zip(q,r) for q0,q1 in qs for r0,r1 in rs)


def holes(lo,hi,coverage):
    result=[]
    for a,b in coverage:
        if b<=lo:
            continue
        if a>=hi:
            break
        if lo<a:
            result.append([lo,min(a,hi)])
        lo=max(lo,b)
        if lo>=hi:
            break
    if lo<hi:
        result.append([lo,hi])
    return result


def read_query_array(row,registration):
    source=row["row"]
    rid=source["record_id"]
    hashes=registration["source_file_sha256"]
    root=MAT_ROOT+rid+"/"+rid
    hea=fetch(root+".hea",hashes[".hea"]).decode("ascii").splitlines()
    samples=int(hea[0].split()[3])
    assert hea[0].split()[0:3]==[rid,"13","200"]
    body=fetch(root+".mat",hashes[".mat"])
    assert len(body)==24+2*13*samples
    digital=np.frombuffer(body,dtype="<i2",offset=24).reshape(samples,13)
    n=FS*(samples//200)
    x=np.empty((4,n),np.float32)
    fields=[l.split() for l in hea[1:] if l.strip() and not l.startswith("#")]
    for k,name in enumerate(("AIRFLOW","SaO2","CHEST","ABD")):
        i=next(j for j,f in enumerate(fields) if f[-1]==name)
        f=fields[i]
        gain=re.fullmatch(r"([^(/]+)(?:\(([-+]?\d+)\))?/.*",f[2])
        assert gain and f[0]==rid+".mat" and f[1]=="16+24" and len(f)==9
        physical=(digital[:,i].astype(np.float64)-int(gain[2] or f[4]))/float(gain[1])
        if k==1:
            x[k]=physical[np.arange(n,dtype=np.int64)*200//FS]
        else:
            x[k]=resample_poly(physical,4,25)[:n]
    del physical,digital,body
    return x, 24+26*samples


def query_data(row,registration,algo):
    source=row["row"]
    rid=source["record_id"]
    receipt=row["receipt"]
    x,source_bytes=read_query_array(row,registration)
    n=x.shape[1]
    buf=BytesIO()
    np.save(buf,x,allow_pickle=False)
    assert source["sha256"]==registration["native_cache_sha256"]
    computed_hash=digest(buf.getvalue())
    exact_leads=[digest(x[k].tobytes())==receipt["full_channel_sha256"][role] for k,role in enumerate(ROLES)]
    if not all(exact_leads):
        print("source MAT/HEA exact, differing converted channels",rid,[n for n,ok in zip(ROLES,exact_leads) if not ok],flush=True)
    _,features=algo.signal_features(x)
    coarse=[]
    native=[]
    usable=[]
    for t in receipt["queries"]:
        start,kind=t["start_seconds"],t["kind"]
        c=algo.coarse(features[kind,start:start+600])
        c-=c.mean()
        coarse.append(c)
        w=x[:,start*FS:start*FS+WIDTH]
        native.append(w)
        rr=w[list(LEADS)]
        usable.append((np.isfinite(rr).all(axis=1)&(np.std(rr,dtype=np.float64,axis=1)>1e-12)).tolist())
    coarse=np.stack([(c/np.linalg.norm(c)).astype(np.float32) for c in coarse])
    buf=BytesIO()
    np.savez_compressed(buf,coarse=coarse,signal32=np.stack(native))
    reproduced_template_hash=digest(buf.getvalue())
    supports=support(x)
    observed_support=list(supports)
    for j,(a,b) in enumerate(combinations(LEADS,2)):
        if not (exact_leads[a] and exact_leads[b]):
            supports[j]=[]
    return dict(key=rid,ordinal=row["ordinal"],source_bytes=source_bytes,raw_sha256=registration["source_file_sha256"][".mat"],cache_sha256=source["sha256"],
                exact_leads=exact_leads,reconstructed_cache_sha256=computed_hash,
                template_sha256=reproduced_template_hash,archived_template_sha256=receipt["templates_sha256"],length=n,support=supports,observed_support=observed_support,templates=receipt["queries"],
                coarse=[c.tolist() for c in coarse],usable=usable)


def reference_data(ref):
    site,rid=ref["canonical_key"]
    remote=f"https://media.githubusercontent.com/media/Edward-ekkk/SleepFM-datasets/{REV}/dataset/experiment_ready/additional_v1/signals/{site}/{rid}.npz"
    raw=fetch(remote,ref["source_descriptor"]["source_published_sha256"])
    with np.load(BytesIO(raw),allow_pickle=False) as z:
        values=z["x"].astype("<f4")
        valid=z["signal_valid_1s"]
    assert list(values.shape)==ref["expected_shape"]
    for factor in (1,100):
        x=values.copy()
        x[1]*=factor
        buf=BytesIO()
        np.savez_compressed(buf,x=x,signal_valid_1s=valid)
        if digest(buf.getvalue())==ref["source_sha256"]:
            break
    else:
        raise ValueError("Historical reference did not match: "+rid)
    return x


def describe_ref(ref,queries,algo):
    x=reference_data(ref)
    rs=support(x)
    _,features=algo.signal_features(x)
    result=[]
    geometric=[]
    for q in queries:
        ranges=differences(q["support"],rs)
        todo=[]
        for j,t in enumerate(q["templates"]):
            s=t["start_seconds"]*FS
            if holes(-s,x.shape[1]-WIDTH-s+1,ranges):
                todo.append(j)
        if not todo:
            continue
        geometric.append(q["key"])
        # Reproduce the historical coarse peak selection on the full phase grid.
        # Clear the published FFT cache whenever the template matrix changes.
        occurrences=[]
        for kind in (0,1):
            ids=[j for j in todo if q["templates"][j]["kind"]==kind]
            if not ids:
                continue
            tmpl=np.array([q["coarse"][j] for j in ids],dtype=np.float32)
            algo.FFT_CACHE.clear()
            peaks=set()
            for phase in range(10):
                c=algo.coarse(features[:,phase:])
                if c.shape[1]<tmpl.shape[1]:
                    continue
                _,hits,truncated=algo.all_peaks(c[kind],tmpl,kind)
                assert not truncated
                peaks.update((ids[i],int(at)+phase) for i,at,_ in hits)
            for j,at in sorted(peaks):
                s=q["templates"][j]["start_seconds"]*FS
                lo=max(0,at-12)*FS
                hi=min(x.shape[1],(at+612)*FS)
                missing=holes(lo-s,hi-WIDTH-s+1,ranges)
                if not missing:
                    continue
                ref_window=x[list(LEADS),lo:hi]
                shared=np.isfinite(ref_window).all(axis=1) & (np.std(ref_window,dtype=np.float64,axis=1)>1e-12) & np.array(q["usable"][j])
                if shared.sum()<2:
                    occurrences.append([j,at,missing])
        if occurrences:
            diff=merge(interval for _,_,intervals in occurrences for interval in intervals)
            result.append(dict(query=q["key"],reference=ref["canonical_key"],windows=len(occurrences),
                unresolved_lag_occurrences=sum(b-a for _,_,intervals in occurrences for a,b in intervals),
                distinct_shift_positions=sum(b-a for a,b in diff),relative_shift_intervals_samples=diff))
    return dict(reference=ref["canonical_key"],sha256=ref["source_sha256"],pairs=result,possible_from_geometry=geometric)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("private_plans",type=Path)
    ap.add_argument("dataset",type=Path)
    ap.add_argument("scratch",type=Path)
    ap.add_argument("output",type=Path)
    ap.add_argument("--pilot",action="store_true")
    args=ap.parse_args()
    args.scratch.mkdir(exist_ok=True,parents=True)
    def bound(p,h):
        raw=p.read_bytes()
        assert digest(raw)==h
        return json.loads(raw)
    plan=bound(args.private_plans/"public_dedup_phase10_plan_v2.candidate.private.json",PHASH)
    inv=bound(args.private_plans/"additional396_metadata_inventory.private.json",QHASH)
    assert inv["current_plan_targets"]==plan["targets"]
    qrows=inv["queries"][64:128]
    assert len(qrows)==64 and all(v["row"]["dataset_id"]=="PHYSIONET_2018" for v in qrows)
    refs=[r for r in plan["baselines"] if r["canonical_key"][0] in {"PSG_IPA","respiration_insomnia"}]
    assert len(refs)==102
    algorithm=args.dataset/"experiment_ready/remaining_v1/dedup_algorithm.py"
    assert digest(algorithm.read_bytes())==ALGOHASH
    spec=importlib.util.spec_from_file_location("public_dedup_arithmetic",algorithm)
    algo=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(algo)
    source_rows={}
    registry_files={(q["row"]["current_source_registry"],q["row"]["current_source_registry_sha256"]) for q in qrows}
    for path,h in registry_files:
        raw=(args.dataset/path).read_bytes()
        assert digest(raw)==h
        source_rows.update({v["record_id"]:v for v in map(json.loads,raw.splitlines())})
    def get_query(q):
        rid=q["row"]["record_id"]
        p=args.scratch/(rid+".json")
        if p.exists():
            envelope=json.loads(p.read_bytes())
            result=envelope["result"]
            assert digest(json.dumps(result,sort_keys=True).encode())==envelope["sha256"]
            assert result["cache_sha256"]==q["row"]["sha256"] and result["archived_template_sha256"]==q["receipt"]["templates_sha256"]
            # Older successful checkpoints aborted on any whole-array or channel discrepancy.
            if "exact_leads" not in result:
                result.update(exact_leads=[True]*4,reconstructed_cache_sha256=result["cache_sha256"])
            return result
        result=query_data(q,source_rows[rid],algo)
        envelope=dict(result=result,sha256=digest(json.dumps(result,sort_keys=True).encode()))
        temp=p.with_suffix(".pending")
        temp.write_text(json.dumps(envelope),encoding="utf8")
        temp.replace(p)
        print("read source PSG",q["ordinal"],rid,"matching channels",sum(result["exact_leads"]),flush=True)
        return result
    if args.pilot:
        v=get_query(qrows[0])
        print(v["key"],v["template_sha256"],list(map(len,v["support"])),flush=True)
        return
    with ThreadPoolExecutor(3) as pool:
        queries=list(pool.map(get_query,qrows))
    print("source records verified:",len(queries),"exact complete converted arrays:",sum(q["cache_sha256"]==q["reconstructed_cache_sha256"] for q in queries),flush=True)
    # The frozen FFT implementation has a process-global, template-specific cache.
    # Keep reference screens serial, even if transport for queries is parallel.
    rows=[]
    for ref in refs:
        row=describe_ref(ref,queries,algo)
        rows.append(row)
        if row["pairs"] or len(rows)%10==0:
            print("reference",len(rows),row["reference"],"pairs",len(row["pairs"]),flush=True)
    pairs=[p for r in rows for p in r["pairs"]]
    queries_public=[{k:v[k] for k in ("key","ordinal","raw_sha256","source_bytes","template_sha256","archived_template_sha256","cache_sha256","exact_leads","reconstructed_cache_sha256")} for v in queries]
    out=dict(query_evidence=queries_public,references=rows,compared_pairs=len(queries)*len(rows),
             distinct_pairs_lacking_support=len(pairs),lag_occurrences=sum(p["unresolved_lag_occurrences"] for p in pairs),
             unique_queries_affected=len({p["query"] for p in pairs}),new_strict_nights=0)
    args.output.write_text(json.dumps(out,indent=2)+"\n",encoding="utf8")
    print("records, pairs, lag occurrences:",len(queries),len(pairs),out["lag_occurrences"],flush=True)


if __name__=="__main__":
    main()
