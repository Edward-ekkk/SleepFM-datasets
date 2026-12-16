"""Recalculate counts from each hash-bound source plan. Do not unlock model access."""
from hashlib import sha256
import io
import json
from pathlib import Path
import numpy as np

def run_length(starts,span):
    if not len(starts):return 0,0
    cuts=np.r_[0,np.flatnonzero(np.diff(starts)>span)+1,len(starts)]
    lengths=starts[cuts[1:]-1]-starts[cuts[:-1]]+span
    return int(lengths.sum()),int(lengths.max())

def recompute(r,b):
    assert sha256(b).hexdigest()==r['source_plan_sha256']
    prefix=r['selected_array_prefix']
    with np.load(io.BytesIO(b),allow_pickle=False)as p:
        x=p['input_starts_seconds']
        y=p[prefix+'respiratory_target']
        known=p[prefix+'center_event_all_known']
    assert x.ndim==1 and x.dtype.kind in 'iu' and y.shape==known.shape==x.shape
    x=x.astype(np.int64)
    assert np.isin(y,[-1,0,1]).all()and known.dtype.kind=='b'and np.array_equal(y>=0,known)
    n=r['record_duration_seconds']
    assert np.all(np.diff(x)>=10) and np.all((x-900)%10==0)
    assert x[0]>=900 and x[-1]+80<=n-900
    target=x[known]+40
    seconds,longest=run_length(target,10)
    span,peak=run_length(x,80)
    contexts,_=run_length(x[known],80)
    independent=0
    stop=-1
    for t in x[known]:
        if t>=stop:independent+=1;stop=t+80
    assert seconds==10*len(target)
    possible=(n-1880)//10+1
    assert len(x)<=possible
    values=dict(geometric_windows=possible,signal_valid_windows=len(x),supervised_windows=len(target),
                positive_windows=int((y==1).sum()),negative_windows=int((y==0).sum()),
                unknown_target_windows=int((y<0).sum()),unique_supervised_target_seconds=seconds,
                usable_signal_context_union_seconds=span,longest_signal_context_seconds=peak,
                longest_supervised_target_run_seconds=longest,supervised_context_union_seconds=contexts,
                disjoint_80s_supervised_context_windows=independent,
                signal_window_coverage=len(x)/possible,known_label_fraction=len(target)/len(x))
    for k,v in values.items():assert v==r[k],k
    assert seconds>=14400 and len(target)>=1440 and 5*len(x)>=4*possible and 5*len(target)>=4*len(x)
    return dict(supervised=len(target),positive=values['positive_windows'],unknown=values['unknown_target_windows'],
                target_seconds=seconds,uninterrupted_seconds=longest,sha256=r['source_plan_sha256'])

def run(roots,rows):
    out=[]
    roots=[Path(t).resolve()for t in roots]
    for i,r in enumerate(rows):
        name=r['source_plan_path']
        assert name.startswith('experiment_ready/') and name.endswith('.npz') and '..'not in name
        for base in roots:
            f=(base/name).resolve()
            assert f.is_relative_to(base)
            if f.is_file()and f.stat().st_size<8000000:
                b=f.read_bytes()
                if sha256(b).hexdigest()==r['source_plan_sha256']:
                    out.append(dict(ordinal=i,**recompute(r,b)))
                    break
    return out

if __name__=='__main__':
    import sys
    if not __debug__:raise RuntimeError('Keep assertions enabled')
    dataset=Path(__file__).resolve().parents[3]
    registry=dataset/'experiment_ready/training_ready_v2/registry.jsonl'
    rows=list(map(json.loads,registry.read_text('utf8').splitlines()))
    result=run([dataset,*sys.argv[1:]],rows)
    print(json.dumps(dict(checked=len(result),missing_or_hash_mismatch=len(rows)-len(result),
                          windows=sum(t['supervised']for t in result),strict_added=0)))
    if len(result)!=len(rows):raise SystemExit(2)
