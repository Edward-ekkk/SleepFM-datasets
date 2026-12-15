"""Find native range-end samples behind the two archived reference masks."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pyedflib
from scipy.ndimage import maximum_filter1d
from scipy.signal import resample_poly

from native_osasud import CAT,BASE,KEY,LEADS,bm,first,load,records,standardize


def longest(mask):
    changes=np.flatnonzero(np.diff(np.r_[False,mask,False])).reshape(-1,2)
    return int((changes[:,1]-changes[:,0]).max(initial=0))


def one(item,ref,row,origins):
    key=ref['key']
    original=next(z for z in origins['records'] if z['record_id']==key)
    assert original['native_sha256']==row['source_signal_sha256']
    url=origins['upstream']+original['native_path']
    raw=bm.rec.fetch(url,original['native_sha256'])
    assert len(raw)==original['bytes'] and b'EDF+D' not in raw[192:236]
    print('Verified primary EDF',key,len(raw),flush=True)
    r=bm.rec.reference_data(first.reference_input(ref))
    lo,hi=item['relative_shift_intervals_samples'][0]
    n=next(z for z in load(BASE/'inputs.json')['queries'] if z['key']==KEY)['expected_shape'][1]
    begin,end=n+lo-64,n+hi-1
    report=dict(reference=key,url=url,bytes=len(raw),sha256=original['native_sha256'],
                boundary_union_32hz=[begin,end],channels={})
    joint=[]
    with TemporaryDirectory() as tmp:
        source=Path(tmp)/'psg.edf'
        source.write_bytes(raw)
        del raw
        with pyedflib.EdfReader(str(source)) as edf:
            for i,c in enumerate(row['channels']):
                j=edf.getSignalLabels().index(c['source_channel'])
                header=edf.getSignalHeader(j)
                hz=edf.getSampleFrequency(j)
                values=edf.readSignal(j,digital=True)
                v=edf.readSignal(j)
                assert hz==c['native_fs_hz'] and len(v)==c['native_samples']
                assert sha256(np.asarray(values,dtype='<i4').tobytes()).hexdigest()==c['native_digital_int32_sha256']
                assert np.isfinite(v).all()
                if i==1:
                    assert hz==4
                    bad=(v<=0)|(v>100)
                    mask=np.repeat(bad,8)
                    oxygen=np.repeat(np.clip(v.astype('f4').astype('f8')/100,0,1).astype('f4'),8)
                    oxygen[mask]=np.nan
                    scales=[f for f in (1,100) if np.array_equal(oxygen*f,r[i],equal_nan=True)]
                    assert len(scales)==1
                    report['oxygen']=dict(hz=hz,native_invalid=int(bad.sum()),legacy_scale=scales[0],
                                          archived_mask_and_values_match=True)
                else:
                    low=values==header['digital_min']
                    high=values==header['digital_max']
                    bad=low|high
                    d=int(hz/32)
                    assert d in (1,8) and hz==d*32
                    if d==1:
                        mask=bad
                        filtered=v
                    else:
                        mask=maximum_filter1d(bad.astype('u1'),size=20*d+1,mode='constant',cval=1).reshape(-1,d).any(axis=1)
                        filtered=resample_poly(v,1,d)
                    y=standardize(filtered,row,i)
                    y[mask]=np.nan
                    assert np.array_equal(y,r[i],equal_nan=True),(key,i)
                    # In this interior interval, every rejected sample must
                    # derive from at least one observed endpoint within FIR reach.
                    assert begin>10 and end<len(mask)-10
                    direct=bad.reshape(-1,d).any(axis=1)
                    region=slice(begin*d,end*d)
                    m=mask[begin:end]
                    assert np.all(mask[begin:end]>=direct[begin:end])
                    joint.append(np.array([mask[n+k-64:n+k].any() for k in range(lo,hi)]))
                    report['channels'][bm.rec.ROLES[i]]=dict(hz=hz,native_samples=len(v),
                        low_samples=int(low.sum()),high_samples=int(high.sum()),mask_count_32hz=int(mask.sum()),
                        longest_native_low_samples=longest(low),longest_native_high_samples=longest(high),
                        boundary_low_samples=int(low[region].sum()),boundary_high_samples=int(high[region].sum()),
                        boundary_masked_32hz=int(m.sum()),boundary_direct_endpoint_bins=int(direct[begin:end].sum()),
                        boundary_fir_neighbour_only=int((m & ~direct[begin:end]).sum()),affected_lags=int(joint[-1].sum()),
                        archived_mask_and_values_match=True)
                assert int(bad.sum())==c['native_invalid_samples']
    report['distinct_affected_lags']=int(np.any(joint,axis=0).sum())
    report['two_or_more_affected_lags']=int((np.sum(joint,axis=0)>=2).sum())
    print(key,report['distinct_affected_lags'],report['two_or_more_affected_lags'],flush=True)
    return report


def run():
    refs={z['key']:z for z in load(BASE/'inputs.json')['references']}
    source=records('additional_v1')
    origins=load(CAT/'round066/psgipa_mirror.json')
    rows=[one(item,refs[item['reference'][1]],source[item['reference'][1]],origins)
          for item in load(BASE/'osasud_dutch.json')['pairs']]
    assert sum(r['distinct_affected_lags'] for r in rows)==573
    assert sum(r['two_or_more_affected_lags'] for r in rows)==337
    return dict(results=rows,scope='Range-end codes and filter support only. Cannot identify the cause of clipping.',
                respiratory_reference_task=False,strict_added=0)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    args=p.parse_args()
    args.output.write_text(json.dumps(run(),indent=2)+'\n',encoding='utf8')
