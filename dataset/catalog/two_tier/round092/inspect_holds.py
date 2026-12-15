"""Trace both untestable alignments to native EDF endpoints without changing any mask."""
from itertools import combinations
from pathlib import Path
import argparse
import json
import sys

import numpy as np
import pyedflib
from scipy.ndimage import maximum_filter1d
from scipy.signal import resample_poly
from plan import HERE,PREV,WIDTH,read
from slices import digest,save
from screen_public import load_ref,screen,LEADS

def longest(mask):
    return max((b-a for a,b in screen.interval_runs(mask)),default=0)

def evidence(tmp,cache):
    assert __debug__
    key='SN1_SleepStages'
    pub=HERE.parents[2]/'experiment_ready/additional_v1'
    row=next(r for r in map(json.loads,(pub/'all_records.jsonl').read_text('utf-8-sig').splitlines()) if r['record_id']==key)
    manifest=json.loads((HERE.parent/'round066/psgipa_mirror.json').read_bytes())
    src=next(r for r in manifest['records'] if r['record_id']==key)
    ref=next(v for v in read('references') if v['canonical_key']==['PSG_IPA',key])
    url=manifest['upstream']+src['native_path']
    assert src['native_sha256']==row['source_signal_sha256']
    path=tmp/(key+'.edf')
    if not path.exists():
        path.write_bytes(screen.fetch(url,src['native_sha256']))
    assert digest(path.read_bytes())==src['native_sha256'] and src['bytes']==path.stat().st_size
    with path.open('rb') as f:
        assert b'EDF+D' not in f.read(256)[192:236]
    data=load_ref(ref,cache)
    norm=row['normalization']
    direct={}
    excluded={}
    channels={}
    with pyedflib.EdfReader(str(path)) as edf:
        assert edf.file_duration==row['duration_seconds']
        for k,c in enumerate(row['channels']):
            lead=c['canonical_channel']
            j=edf.getSignalLabels().index(c['source_channel'])
            v=edf.readSignal(j)
            integers=edf.readSignal(j,digital=True)
            h=edf.getSignalHeader(j)
            hz=int(edf.getSampleFrequency(j))
            assert hz==c['native_fs_hz'] and v.size==c['native_samples'] and np.isfinite(v).all()
            assert digest(integers.astype('<i4').tobytes())==c['native_digital_int32_sha256']
            if k==1:
                bad=(v<=0)|(v>100)
                oxygen=np.repeat(np.clip(v.astype('f4').astype('f8')/100,0,1).astype('f4'),8)
                oxygen[np.repeat(bad,8)]=np.nan
                assert hz==4 and any(np.array_equal(oxygen*m,data[k],equal_nan=True) for m in (1,100))
            else:
                d=hz//32
                assert d in (1,8) and hz==d*32
                bad=(integers==h['digital_min'])|(integers==h['digital_max'])
                direct[lead]=bad.reshape(-1,d).any(axis=1)
                masked=bad if d==1 else maximum_filter1d(bad.astype('u1'),size=20*d+1,mode='constant',cval=1).reshape(-1,d).any(axis=1)
                excluded[lead]=masked
                filtered=v if d==1 else resample_poly(v,1,d)
                y=((filtered.astype('f4').astype('f8')-norm['mean'][k])/norm['std'][k]).astype('<f4')
                y[masked]=np.nan
                assert np.array_equal(y,data[k],equal_nan=True)
            assert int(bad.sum())==c['native_invalid_samples']
            channels[lead]=dict(hz=hz,native_rejected=int(bad.sum()),archive_signal_match=True)
    holds=json.loads((HERE/'comparison.json').read_bytes())['held']
    lengths={r['record_id']:r['shape'][1] for r in read('inputs')}
    output=[]
    for p in holds:
        assert p['reference']==['PSG_IPA',key]
        ((a,b),)=p['no_reference_intervals']
        q=p['query']
        # All lags are negative. The largest prefix is the union of all overlaps.
        bound=lengths[q]+b-1
        assert a<b<0 and WIDTH<bound<=data.shape[1]
        def summary(masks):
            return {x+'+'+y:longest(~(masks[x][:bound]|masks[y][:bound])) for x,y in combinations(masks,2)}
        direct_max=summary(direct)
        archived_max=summary(excluded)
        assert max(archived_max.values())<WIDTH
        output.append(dict(query=q,lag_interval=[a,b],positions=b-a,max_reference_overlap_32hz=bound,
            native_endpoint_bins_32hz={k:int(m[:bound].sum()) for k,m in direct.items()},
            additional_filter_or_boundary_bins_32hz={k:int((m[:bound]&~direct[k][:bound]).sum()) for k,m in excluded.items()},
            longest_without_native_endpoints_32hz=direct_max,longest_after_full_mask_32hz=archived_max))
    return dict(reference=key,task=row['task'],official_url=url,sha256=src['native_sha256'],bytes=src['bytes'],
        channels=channels,required_samples=WIDTH,frequency=32,overlap_bounds=output)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('tmp',type=Path)
    parser.add_argument('--refs',type=Path)
    args=parser.parse_args()
    report=evidence(args.tmp,args.refs)
    save(HERE/'holds.json',report)
    print(report['overlap_bounds'])
