"""A supplemental bound for incomplete matches, separate from the primary admission test.

For fixed query x and any completion of reference y, 1 - corr(x,y)^2
is min_{a,b} ||x-a-by||^2 / SST(x). Restrict the numerator to known
reference samples shared by a tile of windows, and enlarge the denominator
to their union. Both changes can only increase the bound on |corr|.
This checks ordinary absolute Pearson correlation separately for each lead.
"""
import argparse
from hashlib import sha256
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
import json
from pathlib import Path
import sys

import numpy as np
from scipy.signal import correlate

HERE = Path(__file__).resolve().parent
PREV = HERE.parent / "round070"
sys.path.insert(0, str(PREV))
import recover_pairs as rec

W = rec.WIDTH
TILE = 15 * rec.FS
EPS = 1e-8
NAMES = [rec.ROLES[i] for i in rec.LEADS]


def sst(v):
    d = v - v.mean()
    return np.dot(d, d)


def direct(x, y, lo, hi, lag, width):
    z = y[hi-1:lo+width]
    keep = np.isfinite(z)
    u = x[hi-1-lag:lo+width-lag][keep]
    z = z[keep]
    den = sst(x[lo-lag:hi-1+width-lag])
    if len(u) < 3 or den <= 0 or np.ptp(z) == 0:
        return 1.0
    z = z - z.mean()
    z /= np.linalg.norm(z)
    err = u - u.mean()
    err -= z * np.dot(z, err)
    return float(np.sqrt(max(0.0, 1 - np.dot(err, err)/den)))


def tile_bounds(x, y, lo, hi, lower, upper, width):
    """Lags in [lower, upper). x[t] corresponds to y[t+lag]."""
    ref = y[hi-1:lo+width]
    mask = np.isfinite(ref)
    count = int(mask.sum())
    lags = np.arange(lower, upper, dtype=np.int64)
    out = np.ones(len(lags))
    if count < 3 or np.ptp(ref[mask]) == 0:
        return out
    centred = np.zeros_like(ref, dtype=np.float64)
    centred[mask] = ref[mask] - ref[mask].mean()
    centred /= np.linalg.norm(centred)
    # An incomplete last tile can have a shorter union for the smaller lags.
    origin = lo-(upper-1)
    assert origin >= 0 and lo+width-lower <= len(x)
    segment = x[origin:hi-1+width-lower]
    segment = segment - segment.mean()
    local = segment[hi-1-origin-(upper-1):lo+width-origin-lower]
    weight = mask.astype(np.float64)
    sx = correlate(local,weight,'valid',method='fft')[::-1]
    sxx = correlate(local*local,weight,'valid',method='fft')[::-1]
    sxy = correlate(local,centred,'valid',method='fft')[::-1]
    residual = sxx - sx*sx/count - sxy*sxy
    assert len(residual)==len(lags)
    starts = lo - lags - origin
    ends = np.minimum(hi-1+width-lags-origin,len(segment))
    sm = np.r_[0.,segment.cumsum()]
    sq = np.r_[0.,(segment*segment).cumsum()]
    den = (sq[ends]-sq[starts])-(sm[ends]-sm[starts])**2/(ends-starts)
    # Conservative numerical slack for FFT and prefix sums. Degenerate
    # denominators receive the non-informative bound 1, never a pass.
    guard = EPS*sq[-1]
    if not (np.isfinite(residual).all() and np.isfinite(den).all()):
        raise ArithmeticError("Nonfinite moments")
    if residual.min() < -guard or np.any(residual > den+guard):
        raise ArithmeticError("Inconsistent residuals")
    good = den > guard
    out[good] = np.sqrt(1 - np.clip((residual[good]-guard)/(den[good]+guard),0,1))
    return out


def analyse(q, r, intervals, width=W, step=TILE, checks=True):
    n = q.shape[1]
    assert np.isfinite(q).all() and 0 < step <= width and q.shape[0]==r.shape[0]
    result = []
    for lower,upper in intervals:
        assert lower < upper <= 1 and min(n+lower,r.shape[1])>=width
        lasts = np.minimum(n+np.arange(lower,upper),r.shape[1])-width
        starts = np.zeros(upper-lower,dtype=np.int64)
        peak = np.zeros((len(q),upper-lower))
        witnesses = [None] * len(q)
        checked, discrepancy = 0,0.
        queue = [(i,min(int(lasts[-1])+1,i+step)) for i in range(0,int(lasts[-1])+1,step)]
        splits = 0
        while queue:
            lo,hi = queue.pop()
            first = int(np.searchsorted(lasts,lo))
            bounds = [tile_bounds(x,y,lo,hi,first+lower,upper,width) for x,y in zip(q,r)]
            # Tighten an inconclusive enclosure across all starts, never
            # select windows according to their empirical correlation.
            if any(b.max()>=.95 for b in bounds) and hi-lo>1:
                mid = (lo+hi)//2
                queue.extend([(lo,mid),(mid,hi)])
                splits += 1
                continue
            starts[first:] += np.minimum(hi-1,lasts[first:])-lo+1
            for c,(x,y) in enumerate(zip(q,r)):
                b = bounds[c]
                at = int(np.argmax(b))
                lag = first+lower+at
                if checks:
                    # Recompute every tile's largest bound directly without FFT.
                    oracle = direct(x,y,lo,hi,lag,width)
                    if b[at]+1e-9 < oracle:
                        raise ArithmeticError("Bound below independent calculation")
                    discrepancy=max(discrepancy,abs(b[at]-oracle))
                    checked += 1
                if witnesses[c] is None or b[at]>witnesses[c]['upper']:
                    witnesses[c]=dict(upper=float(b[at]),lag_samples=lag,
                                      reference_tile_starts=[lo,hi],core_finite_samples=int(np.isfinite(y[hi-1:lo+width]).sum()))
                peak[c,first:] = np.maximum(peak[c,first:],b)
        assert np.array_equal(starts,lasts+1)
        result.append(dict(lag_range_samples=[lower,upper],distinct_lags=upper-lower,
                           starts_over_lags=int(starts.sum()),direct_checks=checked,refinements=splits,
                           max_absolute_bound_difference=discrepancy,
                           upper_by_lead=dict(zip(NAMES[:len(q)],witnesses)),
                           lags_not_excluded_at_095=int(np.any(peak>=.95,axis=0).sum()),
                           lags_not_excluded_at_0995_two_leads=int(((peak>=.995).sum(axis=0)>=2).sum())))
    return result


def controls():
    rng=np.random.default_rng(20261215)
    width,step=65,8
    query=rng.normal(size=224)
    y=rng.normal(size=164)
    y[::4]=np.nan
    tests=0
    for lo in range(0,len(y)-width+1,step):
        hi=min(lo+step,len(y)-width+1)
        lower,upper=-48,-29
        bb=tile_bounds(query,y,lo,hi,lower,upper,width)
        for lag,b in zip(range(lower,upper),bb):
            assert direct(query,y,lo,hi,lag,width) <= b+1e-9
            for t in range(lo,hi):
                x=query[t-lag:t-lag+width]
                z=y[t:t+width].copy()
                good=np.isfinite(z)
                z[~good]=rng.normal(size=(~good).sum())
                assert abs(np.corrcoef(x,z)[0,1]) <= b+1e-9
                tests+=1
    # A true match hidden by missingness must not be excluded, including
    # inverted scaling and data gaps. Also cover clipped ends and a flat lead.
    target=9-3*query[45:183]
    target[::4]=np.nan
    b=analyse(query[None,:],target[None,:],[[-46,-43]],width,step)[0]
    assert b['lags_not_excluded_at_095']>=1
    assert tile_bounds(query,target,0,8,-46,-43,width)[1]>=.999999
    assert tile_bounds(query, np.ones(164),0,8,-46,-43,width).min()==1
    edge=analyse(query[None,:],y[None,:],[[-137,-123]],width,step)[0]
    assert edge['starts_over_lags']==sum(len(query)+k-width+1 for k in range(-137,-123))
    return dict(random_completions=tests,masked_inverted_copy_retained=True,
                flat_reference_unresolved=True,variable_overlap_checked=True)


def run(step):
    public=json.loads((PREV/"public_inputs.json").read_bytes())
    pairs=json.loads((PREV/"paired_screen.json").read_bytes())["pairs"]
    assert len(pairs)==7 and len(public["queries"])==4 and len(public["references"])==3
    q,r={},{}
    def query(row):
        key=row["record_id"]
        arr,_=rec.read_query_array({"row":row},row)
        z=BytesIO()
        np.save(z,arr,allow_pickle=False)
        if sha256(z.getvalue()).hexdigest()!=row["sha256"]:
            raise ValueError("Query hash mismatch")
        print('Verified', key,flush=True)
        return key,arr
    with ThreadPoolExecutor(2) as pool:
        q.update(pool.map(query,public['queries']))
    for row in public["references"]:
        key=tuple(row["canonical_key"])
        arr=rec.reference_data(row)
        r[key]=arr
    return evaluate(q,r,pairs,step)


def evaluate(q,r,pairs,step):
    tests=controls()
    rows=[]
    for item in pairs:
        key=tuple(item["reference"])
        x=q[item['query']]
        y=r[key]
        intervals=item['relative_shift_intervals_samples']
        assert rec.merge(intervals)==intervals
        valid=rec.differences(rec.support(x),rec.support(y))
        absent=sum(b-a for lo,hi in intervals for a,b in rec.holes(lo,hi,valid))
        assert absent==item['distinct_shift_positions']
        evidence=analyse(x[list(rec.LEADS)].astype('f8'),y[list(rec.LEADS)].astype('f8'),intervals,step=step)
        print(item["query"],key[1],[(round(max(t["upper"] for t in a['upper_by_lead'].values()),5),a['lags_not_excluded_at_095']) for a in evidence],flush=True)
        rows.append(dict(query=item['query'],reference=list(key),source_lag_occurrences=item['unresolved_lag_occurrences'],
                         lags_without_primary_continuous_pair=absent,intervals=evidence))
    blocks=[a for row in rows for a in row["intervals"]]
    report={k:sum(a[k] for a in blocks) for k in ("distinct_lags","starts_over_lags","direct_checks",
            "lags_not_excluded_at_095","lags_not_excluded_at_0995_two_leads")}
    assert report["distinct_lags"]==8553
    return dict(**report,pairs=rows,controls=tests,sample_rate=rec.FS,window_samples=W,tile_step_samples=step,
                maximum_bound=max(t['upper'] for a in blocks for t in a['upper_by_lead'].values()),
                original_gate_changed=False,strict_added=0)


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("output",type=Path)
    ap.add_argument('--tile-seconds',type=int,choices=(10,15),default=15)
    opts=ap.parse_args()
    opts.output.write_text(json.dumps(run(opts.tile_seconds * rec.FS),indent=2)+"\n",encoding="utf8")
