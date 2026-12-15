"""Rebuild the respiration subset from PhysioNet EDFs. No patient signals are exported."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import sys

import numpy as np
import pyedflib
from scipy.ndimage import maximum_filter1d
from scipy.signal import resample_poly

HERE=Path(__file__).resolve().parent
CAT=HERE.parent
DATASET=CAT.parents[1]
sys.path[:0]=[str(DATASET),str(CAT/'round070')]
import recover_pairs as raw
from experiment_ready.common import strict_starts

PUB=DATASET/'experiment_ready/additional_v1'
IDS=['SN'+str(i)+'_Respiration' for i in range(1,6)]
CHANNELS=['Flow','SpO2','Thor','Abdo']


def metadata():
    rows=[json.loads(v) for v in (PUB/'all_records.jsonl').read_text('utf-8-sig').splitlines()]
    return {r['record_id']:r for r in rows if r['record_id'] in IDS}


def ranges(x):
    pairs=np.flatnonzero(np.diff(np.r_[False,x,False])).reshape(-1,2)
    return len(pairs),int((pairs[:,1]-pairs[:,0]).max(initial=0))


def one(row):
    key=row['record_id']
    origin=json.loads((CAT/'round066/psgipa_mirror.json').read_bytes())
    old=next(r for r in origin['records'] if r['record_id']==key)
    assert old['native_path']==row['source_file'] and old['native_sha256']==row['source_signal_sha256']
    url=origin['upstream']+old['native_path']
    payload=raw.fetch(url,old['native_sha256'])
    assert len(payload)==old['bytes']==row['source_bytes'] and b'EDF+D' not in payload[192:236]
    print(key,'verified primary EDF',len(payload),flush=True)
    n=int(row['duration_seconds'])
    stats=dict(record_id=key,url=url,sha256=old['native_sha256'],bytes=len(payload),duration_seconds=n,channels={})
    initial=[]
    actual=[]
    values=[]
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/'input.edf'
        path.write_bytes(payload)
        del payload
        with pyedflib.EdfReader(str(path)) as edf:
            assert edf.file_duration==n
            for i,c in enumerate(row['channels']):
                name=c['canonical_channel']
                assert name==CHANNELS[i]
                j=edf.getSignalLabels().index(c['source_channel'])
                header=edf.getSignalHeader(j)
                v=edf.readSignal(j)
                digital=edf.readSignal(j,digital=True)
                hz=c['native_fs_hz']
                assert hz==edf.getSampleFrequency(j)==[256,4,32,32][i]
                assert len(v)==c['native_samples']==n*hz and np.isfinite(v).all()
                assert sha256(np.asarray(digital,dtype='<i4').tobytes()).hexdigest()==c['native_digital_int32_sha256']
                if name=='SpO2':
                    low,high=v<=0,v>100
                    bad=low|high
                    direct=mask=np.repeat(bad,8)
                    y=np.repeat(v,8)
                else:
                    low,high=digital==header['digital_min'],digital==header['digital_max']
                    bad=low|high
                    if hz==32:
                        y=v
                        direct=mask=bad
                    else:
                        direct=bad.reshape(-1,8).any(axis=1)
                        mask=maximum_filter1d(bad.astype('u1'),size=161,mode='constant',cval=1).reshape(-1,8).any(axis=1)
                        y=resample_poly(v,1,8)
                assert not np.any(direct&~mask)
                assert int(bad.sum())==c['native_invalid_samples']
                assert int(mask.sum())==row['invalid_samples_per_channel'][name]
                a=y.astype('<f4')
                assert sha256(a.tobytes()).hexdigest()==row['source_channel_sha256'][name]
                assert sha256(a[900*32:-900*32].tobytes()).hexdigest()==row['trimmed_channel_sha256'][name]
                norm=row['normalization']
                normalized=(a.astype('f8')-norm['mean'][i])/norm['std'][i] if i!=1 else np.clip(a.astype('f8')/100,0,1)
                normalized[mask]=np.nan
                values.append(normalized.astype('f4'))
                initial.append(direct)
                actual.append(mask)
                stats['channels'][name]=dict(label=c['source_channel'],hz=hz,samples=len(v),
                    low_samples=int(low.sum()),high_samples=int(high.sum()),direct_invalid_bins_32hz=int(direct.sum()),
                    extra_masked_bins_32hz=int((mask&~direct).sum()),final_invalid_bins_32hz=int(mask.sum()),
                    longest_low_run_samples=ranges(low)[1],longest_high_run_samples=ranges(high)[1])
    initial=np.stack(initial)
    actual=np.stack(actual)
    good=(~actual).all(axis=0).reshape(n,32).all(axis=1)
    starts,_=strict_starts(good,np.stack(values))
    assert len(starts)==row['strict_inference_windows']
    assert int((~actual[:,900*32:-900*32].any(axis=0)).sum())==row['normalization']['statistics_valid_samples']
    # Return only per-second invalid counts and starts to the window audit.
    print(key,len(starts),'accepted inputs',flush=True)
    return dict(stats=stats,starts=starts.tolist(),
        direct=initial.reshape(4,n,32).sum(axis=2).tolist(),
        actual=actual.reshape(4,n,32).sum(axis=2).tolist())


def batch(out):
    out.mkdir(exist_ok=True,parents=True)
    inputs=metadata()
    assert set(inputs)==set(IDS)
    def read(k):
        z=one(inputs[k])
        (out/(k+'.json')).write_text(json.dumps(z,separators=(',',':'))+'\n',encoding='utf8')
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(read,IDS))


if __name__=='__main__':
    batch(Path(sys.argv[1]))
