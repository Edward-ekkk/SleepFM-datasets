"""Reproduce the archived mask and evaluate the unmasked filter output for identity checks only."""
import argparse
from collections import Counter
from fractions import Fraction
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

import h5py
import numpy as np
from scipy.signal import resample_poly

HERE = Path(__file__).resolve().parent
CAT = HERE.parent
DATASET = CAT.parents[1]
BASE = CAT/'round075'
sys.path[:0] = [str(BASE),str(CAT/'round087')]
import bound_missing as bm
import recheck_first_batch as first

REV = '8575a3dbfb19eb328f3f54ffd4bdc33615e98b09'
MEDIA = 'https://media.githubusercontent.com/media/Edward-ekkk/SleepFM-datasets/'+REV+'/'
KEY = 'patient_26'
LEADS = list(bm.rec.LEADS)


def load(path):
    return json.loads(path.read_bytes())


def records(version):
    path=DATASET/'experiment_ready'/version/'all_records.jsonl'
    return {r['record_id']:r for r in map(json.loads,path.read_text('utf-8-sig').splitlines())}


def standardize(raw, meta, idx):
    norm=meta['normalization']
    raw=np.asarray(raw,dtype='<f4').astype('f8')
    return ((raw-norm['mean'][idx])/norm['std'][idx]).astype('<f4')


def inventory():
    cohort=[r for r in records('remaining_v1').values() if r['dataset_id']=='OSASUD']
    assert len(cohort)==30
    raw=load(DATASET/'partially_compatible/OSASUD/PAYLOADS.json')['files']
    files={Path(a['path']).stem:a for a in raw if a['path'].endswith('.h5')}
    assert len(files)==len(cohort)
    for r in cohort:
        f=files[r['record_id']]
        assert f['sha256']==r['source_signal_sha256'] and f['bytes']==r['source_bytes']
        assert [c['native_fs_hz'] for c in r['channels']]==[20,1,10,10]
        assert [c['canonical_channel'] for c in r['channels']]==list(bm.rec.ROLES)
    summary=dict(linked_native_files=len(files),metadata_only_beyond_index_case=True,
                 channels_with_native_invalid_samples={bm.rec.ROLES[i]:sum(
                 r['channels'][i]['native_invalid_samples']>0 for r in cohort) for i in range(4)})
    return summary,files[KEY],next(t for t in cohort if t['record_id']==KEY)


def rebuild():
    summary,f,row=inventory()
    x=first.query_array(next(s for s in load(BASE/'inputs.json')['queries'] if s['key']==KEY))
    raw=bm.rec.fetch(MEDIA+f['path'],f['sha256'])
    assert len(raw)==f['bytes']
    report=dict(query=KEY,manifest=summary,native_archive_url=MEDIA+f['path'],native_sha256=f['sha256'],
                bytes=len(raw),signals={},training_mask_modified=False)
    recon={mode:[] for mode in ('constant','line','reflect')}
    with h5py.File(BytesIO(raw),'r') as h:
        t=h['time_since_record_start_ns'][:]
        assert np.array_equal(t,np.arange(len(t),dtype='i8')*10**9) and len(t)*32==x.shape[1]
        events=h['labels/event'].asstr()[:]
        assert len(events)==len(t) and Counter(events)==row['source_event_counts']
        assert np.array_equal(h['project_event_auxiliary/event_subtype_1s'][:]>0,events!='NONE')
        report.update(duration_seconds=len(t),event_1s_counts=dict(Counter(events)))
        for i,c in enumerate(row['channels']):
            name=c['source_channel']
            hz=c['native_fs_hz']
            if i==1:
                v=h['scalar/'+name][:]
                valid=h['scalar_valid/'+name][:].astype(bool)&np.isfinite(v)&(v>0)&(v<=100)
            else:
                base=h['waveforms/'+name]
                v=base['values'][:].ravel()
                valid=base['valid'][:].ravel().astype(bool)&np.isfinite(v)
                assert int(base.attrs['modal_samples_per_one_second_row'])==hz
            assert len(v)==len(t)*hz
            assert sha256(np.asarray(v,dtype='<f4').tobytes()).hexdigest()==c['native_float32_sha256']
            assert int((~valid).sum())==c['native_invalid_samples']
            d=dict(hz=hz,source_count=len(v),native_invalid=int((~valid).sum()),
                   head_2s_valid=int(valid[:2*hz].sum()),tail_2s_valid=int(valid[-2*hz:].sum()),
                   archived_invalid=int((~np.isfinite(x[i])).sum()))
            if i==1:
                expect=np.repeat(np.clip(v.astype('f4').astype('f8')/100,0,1).astype('f4'),32)
                expect[~np.repeat(valid,32)]=np.nan
                # The legacy dedup reader checks both encodings against its
                # original NPZ and per-channel hashes before selecting a scale.
                factors=[f for f in (1,100) if np.array_equal(x[i],expect*f,equal_nan=True)]
                assert len(factors)==1, (np.nanmedian(x[i]),np.nanmedian(expect))
                d['legacy_comparison_scale_from_unit_fraction']=factors[0]
            else:
                assert valid.all()
                rate=Fraction(32,hz)
                d['distinct_tail_values']=len(np.unique(v[-2*hz:]))
                d['resampled_tail_changed_vs_constant']={}
                for mode in recon:
                    a=resample_poly(v.astype('f8'),rate.numerator,rate.denominator,padtype=mode)
                    y=standardize(a,row,i)
                    assert y.shape==x[i].shape and np.isfinite(y).all()
                    copy=y.copy()
                    copy[:64]=np.nan
                    copy[-64:]=np.nan
                    assert np.array_equal(copy,x[i],equal_nan=True), (i,mode)
                    recon[mode].append(y)
                    d['resampled_tail_changed_vs_constant'][mode]=int(np.count_nonzero(y[-64:]!=recon['constant'][-1][-64:]))
            d['archived_mask_and_values_match']=True
            report['signals'][bm.rec.ROLES[i]]=d
    print('Hash, one-second time, events, values and masks verified',report['manifest'],flush=True)
    return x,{k:np.stack(v).astype('f8') for k,v in recon.items()},report


def run():
    _,alternatives,report=rebuild()
    report['pairs']=[]
    refs={r['key']:r for r in load(BASE/'inputs.json')['references']}
    previous=json.loads((CAT/'round088/bounds.json').read_bytes())
    for pair in load(BASE/'osasud_dutch.json')['pairs']:
        key=pair['reference'][1]
        assert pair['query']==KEY
        old=next(r for r in previous['pairs'] if r['query']==KEY and r['reference']==pair['reference'])
        ref=bm.rec.reference_data(first.reference_input(refs[key]))[LEADS].astype('f8')
        lo,hi=pair['relative_shift_intervals_samples'][0]
        # All windows touched by the 64-sample terminal guard are included.
        # The query's leading guard is outside every relevant aligned region.
        n=alternatives['constant'].shape[1]
        assert hi<=-64 and lo+n>=bm.W+64 and n+hi-1<=ref.shape[1]
        coincident=np.array([(~np.isfinite(ref[:,n+k-64:n+k])).any() for k in range(lo,hi)])
        assert int(coincident.sum())==old['query_gap_tail']['unresolved_at_095']['distinct_lags']
        tests={}
        for mode,q in alternatives.items():
            # One 64-start group per lag, ending at the final query sample.
            # The common reference core depends on lag, so compute all 64
            # bounds for that lag from a single direct least-squares fit.
            lag_peaks=np.zeros((len(q),hi-lo))
            for j,k in enumerate(range(lo,hi)):
                stop=n+k
                for i,(x,y) in enumerate(zip(q,ref)):
                    lag_peaks[i,j]=bm.direct(x,y,stop-bm.W-63,stop-bm.W+1,k,bm.W)
            best=lag_peaks.max(axis=1)
            tests[mode]=dict(maximum_by_lead=dict(zip(bm.NAMES,best.tolist())),
                  at_or_above_095=int((lag_peaks>=.95).any(axis=0).sum()),
                  at_or_above_0995_two_leads=int(((lag_peaks>=.995).sum(axis=0)>=2).sum()),
                  maximum_previously_unresolved=float(lag_peaks[:,coincident].max()))
            print(key,mode,tests[mode]['maximum_previously_unresolved'],flush=True)
        report['pairs'].append(dict(reference=key,lag_range=[lo,hi],distinct_lags=hi-lo,
            starts_over_lags=(hi-lo)*64,previously_unresolved_lags=int(coincident.sum()),tests=tests))
    report['original_continuity_gate_passed']=False
    report['strict_added']=0
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    args=p.parse_args()
    args.output.write_text(json.dumps(run(),indent=2)+'\n',encoding='utf8')
