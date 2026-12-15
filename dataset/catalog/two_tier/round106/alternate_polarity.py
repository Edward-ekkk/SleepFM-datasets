"""Revisit previously selected 600 s windows. Preserve signed evidence.

The same schedule evaluates positive-only and absolute thresholds. A lack of
two variable channels is never interpreted as a negative screen.
"""
from collections import defaultdict,Counter
import math
import numpy as np
from scipy.signal import fftconvolve

leads=[0,2,3]
fs=32
width=fs*600


def window_sum(values, length):
    prefix = np.r_[0, np.cumsum(values)]
    return prefix[length:] - prefix[:-length]


def support_at_every_start(x):
    """Necessary finiteness and change within the native comparison interval."""
    support = []
    for wave in x[leads]:
        finite = np.isfinite(wave)
        no_gap = window_sum(~finite, width) == 0
        changed = finite[1:] & finite[:-1] & (wave[1:] != wave[:-1])
        support.append(no_gap & (window_sum(changed, width - 1) > 0))
    return np.array(support)


def correlation_group(query, reference, query_start, samples, channel):
    template = query[channel, query_start:query_start+width].astype(np.float64)
    assert np.isfinite(template).all()
    template -= template.mean()
    left, right = min(samples), max(samples)
    region = reference[channel, left:right+width].astype(np.float64)
    finite = np.isfinite(region)
    assert finite.any()
    center = region[finite].mean()
    region = np.where(finite, region - center, 0.)
    r_starts = np.asarray(samples) - left
    assert (window_sum(~finite, width)[r_starts] == 0).all()
    q_norm = np.linalg.norm(template)
    if q_norm <= math.sqrt(width) * 1e-12:
        return {}
    variance = window_sum(region * region, width)[r_starts] - window_sum(region, width)[r_starts]**2 / width
    # Near-zero denominators can amplify cancellation. Recompute those slices directly.
    unstable = variance <= max(width * 1e-24, np.finfo(float).eps * 128 * np.dot(region, region))
    denom = q_norm * np.sqrt(np.maximum(variance, 1e-24))
    numerator = fftconvolve(region, template[::-1], mode='valid')[r_starts]
    r = numerator / denom
    unstable |= (np.abs(np.abs(r) - .95) < 1e-7) | (np.abs(np.abs(r) - .995) < 1e-7)
    result = {}
    for i, start in enumerate(samples):
        if not unstable[i]:
            result[start] = float(r[i])
            continue
        actual = region[r_starts[i]:r_starts[i]+width].copy()
        actual -= actual.mean()
        norm = np.linalg.norm(actual)
        if norm > math.sqrt(width) * 1e-12:
            result[start] = float(np.dot(actual, template) / (norm * q_norm))
    return result


def scheduled_correlations(query, reference, positions):
    groups = defaultdict(list)
    for (q_start, r_start), shared in positions.items():
        for lead in np.flatnonzero(shared):
            groups[(q_start, leads[lead])].append(r_start)
    coefficients = defaultdict(list)
    for (q_start, lead), starts in groups.items():
        for r_start, value in correlation_group(query, reference, q_start, starts, lead).items():
            coefficients[(q_start, r_start)].append(value)
    return coefficients


def bit_plane(bits):
    return int.from_bytes(np.packbits(bits,bitorder='little').tobytes(),'little')


def reference_planes(usable):
    return [tuple(bit_plane(lead[phase::fs]) for lead in usable) for phase in range(fs)]


def packed_anchor_selection(q_bits, reference, q0, lo, stop):
    by_shift = {}
    positions = {}
    original_second = q0//fs
    lower = (1 << (original_second+1))-1
    for r0 in range(lo,stop):
        delta=r0-q0
        whole,phase=divmod(delta,fs)
        r_bits=reference[phase]
        if whole>=0:
            a,b,c=(q & (r >> whole) for q,r in zip(q_bits,r_bits))
        else:
            a,b,c=(q & (r << -whole) for q,r in zip(q_bits,r_bits))
        viable=(a & b) | (a & c) | (b & c)
        if not viable:
            continue
        first=(viable & -viable).bit_length()-1
        last=viable.bit_length()-1
        before=viable & lower
        after=viable >> original_second
        before_index=before.bit_length()-1 if before else None
        after_index=original_second+(after & -after).bit_length()-1 if after else None
        near=min((i for i in (before_index,after_index) if i is not None),
                 key=lambda i:(abs(i-original_second),i))
        keys=[]
        for i in sorted({first,near,last}):
            q_start,r_start=i*fs,i*fs+delta
            key=q_start,r_start
            keys.append(key)
            positions[key]=tuple(bool((lead>>i)&1) for lead in (a,b,c))
        by_shift[r0]=keys
    return by_shift,positions


def evaluate(query,reference,window,qbits,rbits):
    begin=window["reference_lag_start_sample"]
    end=window["reference_lag_stop_exclusive"]
    q0=window["query_start_sample"]
    by_shift,positions=packed_anchor_selection(qbits,rbits,q0,begin,end)
    scores=scheduled_correlations(query,reference,positions)
    original=[]
    for item in window["native_shift_runs"]:
        original.extend([item["status"]]*item["samples"])
    assert end-begin==len(original)
    tally=Counter()
    alerts=[]
    for i,pos in enumerate(range(begin,end)):
        ranked=by_shift.get(pos,())
        old=new=-1 if ranked else -2
        for pair in ranked:
            raw=scores[pair]
            if len(raw)<2:
                continue
            old=max(old,level(raw))
            new=max(new,level([abs(t)for t in raw]))
            if min(raw)<=-.95:
                alerts.append(dict(q=pair[0],r=pair[1],scores=raw))
        assert original[i]=={-2:"UNRESOLVED_NO_TWO_LEADS",-1:"UNRESOLVED_NO_VARIABLE_TWO_LEADS",0:"ALTERNATE_CHECKED_BELOW_THRESHOLD",1:"CANDIDATE",2:"STRONG_CANDIDATE"}[old]
        assert new>=old
        tally["lags"]+=1
        if new<0:
            tally["unresolved"]+=1
        if new>old:
            tally["raised"]+=1
        if new>=1:
            tally["review"]+=1
        if new==2:
            tally["strong"]+=1
    return tally,alerts


def level(values):
    x=sorted(values)
    return 2 if x[-2]>.995 else int(x[-1]>=.95)


def controls():
    """One-second schedule with a known polarity reversal in two channels."""
    g=np.random.default_rng(106)
    a=g.normal(size=(4,width)).astype(np.float32)
    b=a.copy()
    b[[0,2]]*=-1
    b[3]=g.normal(size=width)
    w=dict(reference_lag_start_sample=0,reference_lag_stop_exclusive=1,query_start_sample=0,
           native_shift_runs=[dict(status="ALTERNATE_CHECKED_BELOW_THRESHOLD",samples=1)])
    q=tuple(bit_plane(x[::fs]) for x in support_at_every_start(a))
    count,alerts=evaluate(a,b,w,q,reference_planes(support_at_every_start(b)))
    assert count["raised"]==count["strong"]==len(alerts)==1
    b[2:]=np.nan
    w["native_shift_runs"][0]["status"]="UNRESOLVED_NO_TWO_LEADS"
    count,alerts=evaluate(a,b,w,q,reference_planes(support_at_every_start(b)))
    assert count["unresolved"]==1 and not alerts
    return True


if __name__=="__main__":
    if not __debug__:
        raise ValueError("Enable Python assertions")
    controls()
    print("Sign reversal and missing-channel controls passed.")
