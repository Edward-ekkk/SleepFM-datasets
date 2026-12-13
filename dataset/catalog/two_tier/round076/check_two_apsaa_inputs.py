"""Bound continuous overlap using only respiratory channels matching archived sample bytes."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
from itertools import combinations
import json
from pathlib import Path
import sys

import numpy as np
from scipy.signal import resample_poly

HERE=Path(__file__).resolve().parent
PREV=HERE.parent/"round075"
sys.path.insert(0,str(PREV))
import recheck_first_batch as batch

rec=batch.screening


def stable_ranges(x):
    # A difference > 2*sqrt(N)*eps forces std > eps in an N-sample window.
    n=rec.WIDTH
    channels=[]
    for j in rec.LEADS:
        y=np.asarray(x[j],dtype=np.float64)
        ok=np.isfinite(y)
        invalid=np.r_[0,np.cumsum(~ok,dtype=np.int32)]
        changing=ok[:-1] & ok[1:] & (np.abs(np.diff(y))>2*np.sqrt(n)*1e-12)
        changes=np.r_[0,np.cumsum(changing,dtype=np.int32)]
        channels.append((invalid[n:]==invalid[:-n]) & (changes[n-1:]!=changes[:1-n]))
    return [rec.interval_runs(channels[a]&channels[b]) for a,b in combinations(range(3),2)]


def audit(source,archive,algo):
    x=np.empty(source["expected_shape"],dtype="<f4")
    leads={}
    for j,c in enumerate(source["channels"]):
        assert c["role"]==rec.ROLES[j]
        raw=archive.member(c)
        v=np.loadtxt(BytesIO(raw),skiprows=1,dtype="<f8",ndmin=1)
        if sha256(v.tobytes()).hexdigest()!=c["vector_sha256"]:
            raise ValueError("Unexpected native sample vector")
        if j==1:
            assert c["hz"]==3
            x[j]=v[np.arange(x.shape[1],dtype=np.int64)*3//32]
        else:
            assert c["hz"]==50
            x[j]=resample_poly(v,16,25)[:x.shape[1]]
        actual=sha256(x[j].tobytes()).hexdigest()
        expected=source["channel_sha256"][c["role"]]
        leads[c["role"]]=dict(native_file_sha256=c["sha256"],archived=expected,reconstructed=actual,identical=actual==expected)
        if actual!=expected:
            x[j].fill(np.nan)
    if not all(leads[role]["identical"] for role in ("SpO2","Thor")):
        raise ValueError("Coarse peak inputs are not byte-identical to their frozen source")
    _,features=algo.signal_features(x)
    coarse=[]
    valid=[]
    for t in source["templates"]:
        start=t["start_seconds"]
        template=algo.coarse(features[t["kind"],start:start+600])
        template-=template.mean()
        coarse.append((template/np.linalg.norm(template)).astype(np.float32))
        seg=x[list(rec.LEADS),start*rec.FS:start*rec.FS+rec.WIDTH]
        valid.append(np.isfinite(seg).all(axis=1) & (np.std(seg,axis=1,dtype=np.float64)>1e-12))
    return dict(key=source["key"],channels=leads,support=stable_ranges(x),templates=source["templates"],coarse=coarse,usable=valid)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("output",type=Path)
    p.add_argument("--apsaa-zip",type=Path)
    p.add_argument("--algorithm",type=Path,default=HERE.parents[2]/"experiment_ready/remaining_v1/dedup_algorithm.py")
    args=p.parse_args()
    held={r["key"] for r in json.loads((PREV/"apsaa_dutch.json").read_bytes())["held_converted_arrays"]}
    sources=[v for v in json.loads((PREV/"other_inputs.json").read_bytes()) if v["cohort"]=="APSAA" and v["key"] in held]
    assert len(sources)==len(held)==2
    archive=batch.ApsaaArchive(args.apsaa_zip)
    algo=batch.load_algorithm(args.algorithm)
    with ThreadPoolExecutor(2) as pool:
        queries=list(pool.map(lambda s:audit(s,archive,algo),sources))
    refs=json.loads((PREV/"inputs.json").read_bytes())["references"]
    def compare(ref):
        x=rec.reference_data(batch.reference_input(ref))
        support=stable_ranges(x)
        result=[]
        for q in queries:
            ranges=rec.differences(q["support"],support)
            missing=[]
            for t in q["templates"]:
                s=t["start_seconds"]*rec.FS
                gaps=rec.holes(-s,x.shape[1]-rec.WIDTH-s+1,ranges)
                if gaps:
                    missing.append(dict(template=t,shift_gaps_samples=gaps))
            result.append(dict(query=q["key"],reference=ref["key"],examined_templates=len(q["templates"]),templates_with_unproven_shifts=missing,all_template_shifts_covered=not missing))
        return result
    with ThreadPoolExecutor(2) as pool:
        rows=[v for group in pool.map(compare,refs) for v in group]
    # The frozen algorithm caches FFTs at module scope. Run its peak search sequentially.
    peak_holds=[]
    for ref in refs:
        candidates={r["query"] for r in rows if r["reference"]==ref["key"] and not r["all_template_shifts_covered"]}
        if candidates:
            test=rec.describe_ref(batch.reference_input(ref),[q for q in queries if q["key"] in candidates],algo)
            peak_holds.extend(test["pairs"])
    result=dict(query_input_evidence=[dict(key=q["key"],channels=q["channels"]) for q in queries],
                total_pairs=len(rows),pairs_with_continuous_support_at_every_template_shift=sum(r["all_template_shifts_covered"] for r in rows),
                coarse_locations_from_byte_identical_spo2_and_thor=True,
                pairs_without_proven_support_at_selected_peaks=peak_holds,
                pairs_without_this_gap_at_selected_peaks=len(rows)-len(peak_holds),
                covered_definition="Two identical reconstructed query leads and corresponding reference leads admit a jointly finite varying continuous 600-second anchor at every possible shift of every frozen template. This screens support geometry only; no duplicate identity decision or admission.",
                strict_added=0,pairs=rows)
    args.output.write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
    print("All-shift continuous support",result["pairs_with_continuous_support_at_every_template_shift"],"/",len(rows))


if __name__=="__main__":
    main()
