"""Additional diagnostic for held comparisons, without replacing the measurements.

The input arrays are ordered as flow, thorax, abdomen. Apply to relative lag
intervals already flagged by the original two-lead continuity check. No search
for new phases is made. Uses the numerical checks of rounds 87 and 88.
"""
import sys
import json
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent/'round088'), str(HERE.parent/'round087')]
import bound_missing as bm
import audit_first as edge


def block(x, y, lower, upper, step, min_step):
    """Cover all full starts, stop at small tiles if the bound is inconclusive."""
    w = bm.W
    assert x.shape[0] == y.shape[0] == 3 and np.isfinite(x).all()
    assert 0 < min_step <= step < w and lower < upper <= 0
    last = x.shape[1] + np.arange(lower,upper) - w
    assert 0 <= last[0] <= last[-1] <= y.shape[1] - w
    queue = [(t,min(t+step,int(last[-1])+1)) for t in range(0,int(last[-1])+1,step)]
    seen = np.zeros(len(last), dtype=np.int64)
    peak = np.zeros((3,len(last)))
    possible_double = np.zeros(len(last), dtype=bool)
    checks, refinements, slack = 0, 0, 0.
    while queue:
        lo, hi = queue.pop()
        left = int(np.searchsorted(last,lo))
        v = np.asarray([bm.tile_bounds(a,b,lo,hi,lower+left,upper,w) for a,b in zip(x,y)])
        assert v.shape == (3,len(last)-left) and np.isfinite(v).all()
        if v.max() >= .95 and hi-lo > min_step:
            mid = (lo+hi)//2
            queue.extend([(lo,mid),(mid,hi)])
            refinements += 1
            continue
        seen[left:] += np.minimum(last[left:]+1,hi)-lo
        for a,b,line in zip(x,y,v):
            k = int(np.argmax(line))
            direct = bm.direct(a,b,lo,hi,lower+left+k,w)
            assert direct <= line[k] + 1e-9
            slack = max(slack,float(abs(line[k]-direct)))
            checks += 1
        peak[:,left:] = np.maximum(peak[:,left:],v)
        possible_double[left:] |= (v >= .995).sum(axis=0) >= 2
    assert np.array_equal(last+1,seen)
    assert np.all((peak >= 0) & (peak <= 1))
    return dict(starts=int(seen.sum()),direct_checks=checks,refinements=refinements,
                max_upper_per_lead=peak.max(axis=1).tolist(),max_direct_difference=slack,
                not_excluded_single=int((peak.max(axis=0)>=.95).sum()),
                not_excluded_double=int(possible_double.sum()))


def audit(x, y, intervals, step=480, min_step=30):
    if not __debug__:
        raise RuntimeError("Enable assertions")
    x,y = (np.asarray(z,dtype=np.float64) for z in (x,y))
    assert intervals and all(i[1] < j[0] for i,j in zip(intervals,intervals[1:]))
    cut = 0 if np.isfinite(x).all() else 64
    if cut:
        assert not np.isfinite(x[:,:cut]).any() and not np.isfinite(x[:,-cut:]).any()
    n = x.shape[1]
    inner = x[:,cut:n-cut]
    assert np.isfinite(inner).all()
    result = []
    for lo,hi in intervals:
        assert hi+cut <= 0 and n+hi-1 <= y.shape[1]
        core = block(inner,y,lo+cut,hi+cut,step,min_step)
        boundary = edge.tail(x,y,lo,hi,cut) if cut else None
        full = sum(n+k-bm.W+1 for k in range(lo,hi))
        assert full == core["starts"] + (boundary or {}).get("starts_over_lags",0)
        result.append(dict(limits=[lo,hi],starts=full,finite_region=core,edge=boundary))
    return result


def controls():
    tests = dict(primary=bm.controls(),edge=edge.controls())
    rng = np.random.default_rng(113)
    x = rng.normal(size=(3,bm.W+330))
    y = 3.1 - 0.7*x[:,200:]
    y[:,::11] = np.nan
    keep = audit(x,y,[[-202,-199]])[0]
    assert keep["finite_region"]["not_excluded_double"] >= 1
    assert keep["starts"] == sum(331+d for d in range(-202,-199))
    tests["held_inverted_pair"] = True
    return tests


if __name__ == "__main__":
    print(json.dumps(controls(),indent=2))
