"""Check the same physical time shifts on an alternate finite, varying two-lead span."""
import argparse
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import sys

import numpy as np

from verify_apsaa import HERE, FS, WIDTH, batch, restore, prepare, score, KERNEL_SHA
sys.path.insert(0, str(HERE.parent/"round076"))
from check_two_apsaa_inputs import stable_ranges


def cover(qsupport, rsupport, low, high):
    """Choose by validity only. At each lag prefer the longest rightward coverage."""
    segments = []
    cursor = low
    while cursor < high:
        best = None
        for pair, (left, right) in enumerate(zip(qsupport, rsupport)):
            for qa, qb in left:
                for ra, rb in right:
                    start = max(qa, ra-cursor)
                    if start >= qb or start+cursor >= rb:
                        continue
                    end = min(high, rb-start)
                    choice = (end, -start, -pair)
                    if best is None or choice > best:
                        best = choice
        if best is None:
            raise ValueError(f"No proven continuous two-lead anchor for lag {cursor}")
        end, start, pair = best
        segments.append((cursor,end,-start,-pair))
        cursor = end
    return segments


def run(args):
    previous = json.loads((HERE/"replay.json").read_bytes())
    old = {(p["query"],p["reference"]):p for p in previous["comparisons"]
           if p["peaks_with_fewer_than_two_whole_finite_varying_leads"]}
    data = HERE.parent/"round075"
    readings = [q for q in json.loads((data/"other_inputs.json").read_bytes())
                if any(q["key"]==k[0] for k in old)]
    refs = [r for r in json.loads((data/"inputs.json").read_bytes())["references"]
            if any(r["key"]==k[1] for k in old)]
    algo = batch.load_algorithm(args.algorithm)
    archive = batch.ApsaaArchive(args.apsaa_zip)
    h = np.array([float.fromhex(n) for n in json.loads((HERE/"fir_coefficients.json").read_bytes())],dtype="<f8")
    if sha256(h.tobytes()).hexdigest() != KERNEL_SHA:
        raise ValueError("Unexpected filter coefficients")
    queries = []
    for r in readings:
        x, _ = restore(r, archive, h)
        queries.append((r,x,prepare(x,r,algo),stable_ranges(x)))
    pairs = []
    lead_pairs = list(combinations((0,2,3),2))
    for r in refs:
        rid = r["key"]
        x = batch.screening.reference_data(batch.reference_input(r))
        _, feat = algo.signal_features(x)
        rs = stable_ranges(x)
        for query, xq, templates, qs in queries:
            qkey = query["key"]
            if (qkey,rid) not in old:
                continue
            cache = algo.ExactLagFFTCache(mode="full")
            incomplete = []
            comparison = score(qkey,templates,x,feat,algo,cache,incomplete=incomplete)
            prior = old[qkey,rid]
            if any(v!=prior[k] for k,v in comparison.items()):
                raise ValueError("Primary screening statistics differ from the saved receipt")
            intervals = []
            for i,at in incomplete:
                source_start = query["templates"][i]["start_seconds"]*FS
                low = max(0,at-12)*FS-source_start
                high = min(x.shape[1],(at+612)*FS)-WIDTH-source_start+1
                intervals.append((low,high))
            # Many peaks propose the same offsets. Retain all offsets once per record pair.
            unique = batch.screening.merge(intervals)
            anchors = []
            for a,b in unique:
                for lo,hi,start,pair in cover(qs,rs,a,b):
                    template = xq[:,start:start+WIDTH]
                    ref = x[:,start+lo:start+hi-1+WIDTH]
                    curves = cache.curves(ref,template,(qkey,start))
                    indices = list(lead_pairs[pair])
                    ci = [(0,2,3).index(k) for k in indices]
                    proven = curves[ci]
                    channel, offset = np.unravel_index(int(np.argmax(proven)),proven.shape)
                    anchor = template[indices[channel]].astype(np.float64)
                    target = ref[indices[channel],offset:offset+WIDTH].astype(np.float64)
                    direct = abs(float(np.corrcoef(anchor,target)[0,1]))
                    if not np.isfinite(direct) or abs(direct-proven[channel,offset])>1e-8:
                        raise ValueError("Direct correlation does not reproduce FFT peak")
                    anchors.append(dict(start_lag=lo,end_lag_exclusive=hi,query_anchor_sample=start,
                        channels=[batch.screening.ROLES[k] for k in indices],highest_correlation=float(proven.max()),
                        direct_crosscheck=direct,peak_lag=lo+int(offset),
                        candidate_lags=int(np.any(proven>=.95,axis=0).sum())))
            assert sum(b-a for a,b in unique)==sum(t["end_lag_exclusive"]-t["start_lag"] for t in anchors)
            pairs.append(dict(query=qkey,reference=rid,original_incomplete_peaks=len(incomplete),
                lag_occurrences=sum(b-a for a,b in intervals),distinct_native_lags=sum(b-a for a,b in unique),anchors=anchors))
    assert len(pairs)==len(old)
    args.output.write_text(json.dumps(dict(pairs=pairs,primary_comparisons=len(previous["comparisons"]),
        original_incomplete_peaks=sum(p["original_incomplete_peaks"] for p in pairs),
        sum_of_distinct_lags_per_pair=sum(p["distinct_native_lags"] for p in pairs),
        candidate_lags=sum(a["candidate_lags"] for p in pairs for a in p["anchors"]),
        maximum_two_lead_anchor_correlation=max(a["highest_correlation"] for p in pairs for a in p["anchors"]),
        strict_added=0),indent=2)+"\n",encoding="utf8")


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("output",type=Path)
    ap.add_argument("--apsaa-zip",type=Path)
    ap.add_argument("--algorithm",type=Path,default=HERE.parents[2]/"experiment_ready/remaining_v1/dedup_algorithm.py")
    run(ap.parse_args())
