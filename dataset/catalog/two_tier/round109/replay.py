"""Replay the disjoint 24-record trial with previously frozen inputs.

Pass the 1108 source IDs in public order as sources. read(i) returns the
corresponding pre-aligned 4 by N array (flow, oxygen, thorax, abdomen).
This program neither acquires the arrays nor exposes any of their contents.
"""
from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent


def module(path,digest):
    raw=path.read_bytes().replace(b'\r\n',b'\n')
    if hashlib.sha256(raw).hexdigest()!=digest:
        raise ValueError('Source digest mismatch')
    spec=importlib.util.spec_from_file_location(path.stem,path)
    obj=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


def choose(sources,select):
    previous=set(select(sources))
    left=Counter(k for i,k in enumerate(sources)if i not in previous)
    seen=Counter()
    ids=[]
    for i,k in enumerate(sources):
        if i in previous:continue
        if seen[k] in {((2*a+1)*left[k])//8 for a in range(4)}:ids.append(i)
        seen[k]+=1
    assert len(ids)==24 and not previous.intersection(ids)
    assert select([sources[i]for i in ids])==list(range(24))
    return ids


def replay(sources,read):
    if not __debug__ or len(sources)!=1108:
        raise ValueError('Expected the frozen 1,108 inputs and enabled assertions')
    baseline=json.loads((HERE.parent/'round108/pilot.json').read_bytes())['holdout']
    result=json.loads((HERE/'rescore.json').read_bytes())
    src=module(HERE.parents[2]/'experiment_ready/remaining_v1/dedup_algorithm.py',baseline['engine_sha256'])
    native=module(HERE.parent/'round106/alternate_polarity.py',baseline['native_sha256'])
    mask=module(HERE.parent/'round107/support.py',result['support_sha256'])
    aux=module(HERE/'extra_intervals.py',result['program_sha256'])
    assert native.controls() and mask.controls()
    native.max_single=native.max_pair=0.
    aux.make_mask=mask.support
    aux.window_count=mask.count
    aux.test_class=mask.classify
    ids=choose(sources,aux.indices)
    x=aux.run([sources[i]for i in ids],lambda i:read(ids[i]),src,native)
    for k in ['real_scan','native_middle','native_extra','injected_two_leads']:
        assert x[k]==baseline[k]
    totals={}
    for (scope,k,other),bucket in native.results.items():
        key=scope+' / '+sources[ids[k]]+' / '+sources[ids[other]]
        totals.setdefault(key,Counter()).update(bucket)
    assert totals==result['by_source']
    assert sum(totals.values(),Counter())==Counter(result['total'])
    for a,b in zip((native.max_single,native.max_pair),result['peaks'],strict=True):
        assert abs(a-b)<1e-6
    return result['total']
