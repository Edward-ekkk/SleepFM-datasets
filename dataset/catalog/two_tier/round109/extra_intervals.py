"""Coarse search experiment using the existing four-channel input order.

Pass arrays in 32 Hz with columns representing time. No patient identifiers,
labels or scores enter selection. The original comparison is unmodified.
"""
from collections import Counter
import time
import numpy as np

FS=32
W=600*FS
STEP=60*FS


def indices(sources):
    grouped={}
    for i,k in enumerate(sources):
        grouped.setdefault(k,[]).append(i)
    if len(grouped)!=6 or min(map(len,grouped.values()))<4:
        raise ValueError('Expected the frozen six-source cohort')
    return [lst[k*(len(lst)-1)//3] for lst in grouped.values() for k in range(4)]


def features(a,eng):
    n=a.shape[-1]//FS
    x=a[[0,3],:n*FS].astype(np.float32)
    d=np.abs(np.diff(x,axis=1,prepend=x[:,:1]))
    extra=d.reshape(2,n,FS).mean(axis=2,dtype=np.float64).astype(np.float32)
    return np.vstack((eng.signal_features(a)[1],extra))


def first(x,eng):
    for t in range(0,x.shape[1]-W+1,STEP):
        a=x[:,t:t+W]
        if not np.isfinite(a).all():continue
        v=eng.coarse(features(a,eng))
        v-=v.mean(axis=1,keepdims=True)
        norm=np.linalg.norm(v,axis=1,keepdims=True)
        if np.all(norm>1e-6):return t,v/norm
    return None


def audit_starts(bank,reference,hits,earlier,subject,native,counts):
    """Check incremental +/-12 s lags, excluding any already covered by earlier starts."""
    width=12*FS
    possible=reference.shape[1]-W+1
    support=native.support_at_every_start(reference)
    finite=[]
    for lead in native.leads:
        finite.append(window_count(~np.isfinite(reference[lead]),W)==0)
    finite=np.asarray(finite)
    ref_mask=make_mask(reference)
    assert np.array_equal(support.sum(axis=0)>=2,ref_mask.any(axis=0))
    if not hasattr(native,'results'):native.results={}
    stage='extra' if counts is native.a else 'middle'
    for j in sorted({k for k,_ in hits if bank[k][0]!=subject}):
        positions=np.zeros(possible,dtype=bool)
        for group,on in [(hits,True),(earlier,False)]:
            for k,t in group:
                if j==k:positions[max(0,t-width):min(possible,t+width+1)]=on
        if not positions.any():continue
        counts['pairs']+=1
        counts['lags']+=int(positions.sum())
        starts=np.flatnonzero(positions)
        groups=np.split(starts,np.where(np.diff(starts)>1)[0]+1)
        counts['regions']+=len(groups)
        signals=bank[j][3]
        missing=[]
        for group in groups:
            lo=int(group[0])
            values=np.full((len(group),3),np.nan)
            for k,lead in enumerate(native.leads):
                ix=group[support[k,group]]
                if not ix.size:continue
                rs=native.correlation_group(signals,reference,0,ix.tolist(),lead)
                for t,v in rs.items():
                    values[t-lo,k]=abs(v)
            valid=np.isfinite(values).sum(axis=1)>=2
            counts['comparable']+=int(valid.sum())
            absent=group[~valid]
            if len(absent):missing.append(absent)
            if not valid.any():continue
            ranked=np.sort(np.nan_to_num(values[valid]),axis=1)
            counts['at_least_one_095']+=int((ranked[:,-1]>=.95).sum())
            counts['two_above_0995']+=int((ranked[:,-2]>.995).sum())
            counts['highest']=max(counts['highest'],float(ranked[:,-1].max()))
            counts['second_highest']=max(counts['second_highest'],float(ranked[:,-2].max()))


        if missing:
            positions=np.concatenate(missing)
            k,t,_,_=bank[j]
            bucket=native.results.setdefault((stage,k,subject),Counter())
            bucket['count']+=len(positions)
            insufficient=finite[:,positions].sum(axis=0)<2
            insufficient_change=support[:,positions].sum(axis=0)<2
            assert not (insufficient & ~insufficient_change).any()
            bucket['missing_or_nonfinite']+=int(insufficient.sum())
            bucket['flat_with_two_finite']+=int((insufficient_change&~insufficient).sum())
            bucket['other_low_norm']+=int((~insufficient_change).sum())
            query_mask=make_mask(lookup(k))
            out=test_class(query_mask,ref_mask,positions-t)
            bucket.update(out)
            qa=lookup(k)
            qt=tuple(native.bit_plane(z[::FS])for z in native.support_at_every_start(qa))
            refbits=native.reference_planes(support)
            for starts in np.split(positions,np.where(np.diff(positions)!=1)[0]+1):
                by_shift,sel=native.packed_anchor_selection(qt,refbits,int(t),int(starts[0]),int(starts[-1])+1)
                scores=native.scheduled_correlations(qa,reference,sel)
                bucket['shift_without_eligible_whole_second']+=len(starts)-len(by_shift)
                for pos,anchors in by_shift.items():
                    values=[sorted(abs(v) for v in scores[p])for p in anchors if len(scores[p])>=2]
                    if not values:
                        bucket['low_norm']+=1
                        continue
                    bucket['supported_shifts']+=1
                    bucket['comparison_points']+=len(values)
                    first_peak=max(v[-1]for v in values)
                    second_peak=max(v[-2]for v in values)
                    bucket['review_shifts']+=int(first_peak>=.95)
                    bucket['strong_shifts']+=int(second_peak>.995)
                    bucket['maximum_ge_0_5']+=int(first_peak>=.5)
                    bucket['second_ge_0_5']+=int(second_peak>=.5)
                    native.max_pair=max(native.max_pair,second_peak)
                    native.max_single=max(native.max_single,first_peak)


def run(sources,read,eng,native=None):
    global lookup
    lookup=read
    ids=indices(sources)
    bank=[]
    for i in ids:
        a=read(i)
        assert a.ndim==2 and a.shape[0]==4
        item=first(a,eng)
        if item is not None:
            t,v=item
            bank.append((i,t,v,a[:,t:t+W].copy()))
    if len(bank)<2:raise ValueError('No eligible templates')
    matrix=np.stack([z[2]for z in bank])
    eng.FFT_CACHE.clear()
    # Disregard the two edge bins in a secondary coarse pass only.
    middle=matrix[:,2:,1:-1].copy()
    middle-=middle.mean(axis=2,keepdims=True)
    norms=np.linalg.norm(middle,axis=2,keepdims=True)
    middle/=np.where(norms>1e-6,norms,1.)
    middle*=norms>1e-6
    def locate(a):
        x=features(a,eng)
        results=[set()for k in range(6)]
        for phase in range(10):
            c=eng.coarse(x[:,phase:])
            for k in range(4):
                _,peaks,cut=eng.all_peaks(c[k],matrix[:,k,:],k)
                assert not cut
                results[k].update((row,(phase+pos)*FS)for row,pos,_ in peaks)
            for k in range(2):
                _,peaks,cut=eng.all_peaks(c[k+2],middle[:,k,:],k+4)
                assert not cut
                results[k+4].update((row,(phase+pos-10)*FS)for row,pos,_ in peaks
                    if -12<=phase+pos-10<=a.shape[1]/FS-600+12)
        return results
    counts=Counter()
    added,extended=Counter(),Counter()
    native.a=added
    def close(hits,q,pos):
        return any(j==q and abs(t-pos)<=12*FS for j,t in hits)
    def runs(hits):
        seen={}
        for i,t in sorted(hits):
            if i not in seen or t-seen[i]>24*FS:
                yield i,t
            seen[i]=t
    started=time.process_time()
    for i in ids:
        a=read(i)
        hits=locate(a)
        pri=hits[0]|hits[1]
        extra=hits[2]|hits[3]
        allhits=pri|extra
        mid=hits[4]|hits[5]
        counts['extra_and_middle_pairs']=counts['extra_and_middle_pairs']+len({j for j,t in mid|allhits if bank[j][0]!=i})
        if native:
            audit_starts(bank,a,extra,pri,i,native,added)
            audit_starts(bank,a,mid,allhits,i,native,extended)
        for name,z in [('original',pri),('supplement',extra),('combined',allhits)]:
            qset={row for row,t in z if bank[row][0]!=i}
            counts[name+'_other_pairs']+=len(qset)
            counts[name+'_other_starts']+=sum(bank[row][0]!=i for row,t in z)
            counts[name+'_other_intervals']+=sum(bank[row][0]!=i for row,t in runs(z))
            for j,(k,t,_,_)in enumerate(bank):
                if i==k:counts[name+'_self_near']+=int(close(z,j,t))
        counts['extra_only_pairs']+=len({j for j,t in extra if bank[j][0]!=i}-{j for j,t in pri})
    elapsed=time.process_time()-started
    # Two reversed leads are copied. The remaining leads come from a different
    # selected template. Pad both edges with the donor background.
    controls=Counter()
    for j,(idx,start,v,q)in enumerate(bank):
        other=bank[(j+4)%len(bank)]
        assert other[0]!=idx
        pad=50*FS
        a=np.pad(other[3],((0,0),(pad,pad)),mode='wrap')
        for offset in [37*FS,37*FS+13,37*FS+31]:
            b=a.copy()
            b[[0,3],offset:offset+W]=-q[[0,3]]
            hits=locate(b)
            old=close(hits[0]|hits[1],j,offset)
            new=close(hits[2]|hits[3],j,offset)
            third=close(hits[4]|hits[5],j,offset)
            controls.update(tests=1,original=int(old),supplement=int(new),middle=int(third),
                            extended=int(old or new or third),middle_rescued=int(third and not(old or new)),
                            combined=int(new or old),extra_only=int(new and not old))
            z=b[[0,3],offset:offset+W].astype(np.float64)
            r=q[[0,3]].astype(np.float64)
            z-=z.mean(axis=1,keepdims=True)
            r-=r.mean(axis=1,keepdims=True)
            assert np.all(((z*r).sum(axis=1)/np.linalg.norm(z,axis=1)/np.linalg.norm(r,axis=1))<-.995)
    eng.FFT_CACHE.clear()
    return dict(selected=len(ids),by_source=dict(Counter(sources[i] for i in ids)),
                usable_templates=len(bank),eligible_by_source=dict(Counter(sources[i]for i,_,_,_ in bank)),
                ordered_other_pairs=len(bank)*(len(ids)-1),real_scan=dict(counts),
                injected_two_leads=dict(controls),scan_cpu_seconds=round(elapsed,3),
                native_extra=dict(added),native_middle=dict(extended),
                coarse_only=native is None,changed_existing_flags=False)
