"""Prepare a separate, explicit legacy-UCD pilot protocol; no frozen split changes."""
import collections
import hashlib
import json
import math
from pathlib import Path
import numpy as np
import pyedflib
from scipy.signal import resample_poly

ROOT=Path(__file__).resolve().parents[1]
CHANNELS=['Flow','SpO2','Thor','Abdo']

def robust95(values):
    values=np.asarray(values,np.float64)
    keep=max(2,int(math.floor(.95*len(values))))
    selected=values[np.argsort(np.abs(values-values.mean()),kind='stable')[:keep]]
    return float(selected.mean()),max(float(selected.std(ddof=1)),1e-6)

def file_sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
    return h.hexdigest()

def main():
    rows=[json.loads(l) for l in (ROOT/'catalog/records_UCDDB.jsonl').read_text(encoding='utf-8').splitlines()]
    by_record=collections.defaultdict(list)
    for line in (ROOT/'catalog/events_UCDDB.jsonl').read_text(encoding='utf-8').splitlines():
        e=json.loads(line);by_record[e['record_id']].append(e)
    outdir=ROOT/'derived/UCDDB_32Hz';outdir.mkdir(parents=True,exist_ok=True)
    manifest=[]
    for r in rows:
        rid=r['record_id'];edf=ROOT/'raw/UCDDB'/f'{rid}.rec';seconds=int(r['duration_seconds'])
        assert r['raw_pair_readable_with_unknown_label_mask'] and r['file_sha256_matches_official']
        with np.load(ROOT/'qc/UCDDB_masks'/f'{rid}.npz',allow_pickle=False) as z:signal_valid=z['signal_valid_1s'][:seconds]
        stage=np.loadtxt(ROOT/'raw/UCDDB'/f'{rid}_stage.txt',dtype=np.int16,ndmin=1)
        y_sleep=np.full(seconds,-1,dtype=np.int8)
        for i,v in enumerate(stage):
            target=0 if v==0 else 1 if 1<=v<=5 else -1
            y_sleep[i*30:min((i+1)*30,seconds)]=target
        y_event=np.zeros(seconds,dtype=np.int8)
        uncertain=np.zeros(seconds,dtype=bool)
        event_onsets=[];event_durations=[];event_types=[];event_ids=[]
        for e in by_record[rid]:
            onset=float(e['onset_seconds']);duration=float(e['duration_seconds']);end=onset+duration
            assert e['within_signal'] and 0<=onset<=end<=seconds
            # Retain continuous intervals; dense labels use explicit any-overlap.
            lo=max(0,int(math.floor(onset)));hi=min(seconds,int(math.ceil(end)))
            if e['is_apnea_or_hypopnea']:
                y_event[lo:hi]=1;event_onsets.append(onset);event_durations.append(duration);event_types.append(e['event_type']);event_ids.append(rid+':'+str(e['source_line']))
            else:uncertain[lo:hi]=True
        y_event[uncertain]=-1
        y_event[~signal_valid]=-1;y_sleep[~signal_valid]=-1
        signal=[];source_rates=[]
        with pyedflib.EdfReader(str(edf)) as f:
            for channel in CHANNELS:
                index=r['four_channel_mapping'][channel];rate=float(f.getSampleFrequency(index));raw=f.readSignal(index)
                assert rate==8 and len(raw)==seconds*8
                source_rates.append(rate)
                values=np.repeat(raw,4) if channel=='SpO2' else resample_poly(raw,4,1)
                assert len(values)==seconds*32 and np.isfinite(values).all()
                signal.append(values.astype(np.float32))
        physical=np.stack(signal);valid_samples=np.repeat(signal_valid,32)
        statistics_mask=valid_samples.copy();statistics_mask[:900*32]=False;statistics_mask[-900*32:]=False
        pairs=[robust95(v[statistics_mask]) if i!=1 else (0.,1.) for i,v in enumerate(physical)]
        means=np.array([p[0] for p in pairs]);scales=np.array([p[1] for p in pairs])
        assert (scales>0).all()
        x=((physical-means[:,None])/scales[:,None]).astype(np.float32)
        x[1]=np.clip(physical[1]*.01,0,1)
        x[:,~valid_samples]=0
        # Keep a reproducible window index, without assigning train/test roles.
        valid_prefix=np.r_[0,np.cumsum(signal_valid)]
        starts=np.arange(900,max(900,seconds-900-79),10,dtype=np.int32)
        starts=starts[(valid_prefix[starts+80]-valid_prefix[starts])==80]
        starts=np.array([s for s in starts if (y_sleep[s+40:s+50]>=0).any() and (y_event[s+40:s+50]>=0).any()],dtype=np.int32)
        out=outdir/(rid+'.npz')
        np.savez_compressed(out,x=x,y_sleep=y_sleep,y_event=y_event,signal_valid_1s=signal_valid,
                            event_onset_seconds=np.array(event_onsets),event_duration_seconds=np.array(event_durations),event_type=np.array(event_types),event_id=np.array(event_ids),
                            channel_names=np.array(CHANNELS),source_sampling_hz=np.array(source_rates),sampling_hz=np.array(32),
                            normalization_mean=means,normalization_std=scales,window_start_seconds=starts)
        with np.load(out,allow_pickle=False) as z:
            assert z['x'].shape==(4,seconds*32) and np.isfinite(z['x']).all()
            assert set(np.unique(z['y_sleep'])) <= {-1,0,1} and set(np.unique(z['y_event'])) <= {-1,0,1}
            for s in starts[[0,len(starts)//2,-1]] if len(starts) else []:
                assert z['x'][:,s*32:(s+80)*32].shape==(4,2560)
                assert z['y_sleep'][s+40:s+50].shape==(10,)
        result={'dataset_id':'UCDDB','record_id':rid,'subject_id':'UCDDB:'+rid,'derived_path':out.relative_to(ROOT).as_posix(),'derived_sha256':file_sha(out),
                'raw_sha256':r['signal_sha256'],'duration_seconds':seconds,'channel_order':CHANNELS,'native_sampling_hz':[8,8,8,8],'stored_sampling_hz':32,
                'valid_joint_windows':len(starts),'invalid_signal_seconds':int((~signal_valid).sum()),'unknown_sleep_seconds':int((y_sleep<0).sum()),
                'unknown_event_seconds':int((y_event<0).sum()),'native_annotated_event_count':len(event_onsets),
                'experiment_status':'pilot_ready_legacy_annotation_protocol','experiment_ready_for_current_four_channel_pilot':bool(len(starts)),
                'alignment_qualification':'Sleep labels are mapped in source order to 30s epochs from PSG start; no independent per-epoch clock exists. Tail/undefined codes remain unknown.',
                'event_definition':'Original legacy expert apnea/hypopnea; POSSIBLE/PB masked, not relabelled AHI3A/4.',
                'resampling':'Flow/Thor/Abdo scipy resample_poly 8->32; SpO2 zero-order hold. Upsampling creates no new physiological bandwidth.',
                'normalization':'record_robust95_v1 on QC-valid [900,duration-900); SpO2 divided by100 and clipped0..1; full waveform retained; eligible windows exclude900s at each end.',
                'adapter_version':2,
                'split_assignment':'none; same participant is one group; existing frozen SHHS/MESA/MrOS splits unchanged'}
        manifest.append(result);print(json.dumps({'record':rid,'windows':len(starts),'invalid':result['invalid_signal_seconds'],'status':result['experiment_status']}),flush=True)
    (ROOT/'catalog/prepared_UCDDB.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in manifest),encoding='utf-8')
    summary={'dataset_id':'UCDDB','prepared_records':len(manifest),'participants':len(manifest),'pilot_ready_records':sum(r['experiment_ready_for_current_four_channel_pilot'] for r in manifest),
             'total_joint_windows':sum(r['valid_joint_windows'] for r in manifest),'all_roundtrip_and_80s_window_checks_passed':True,
             'scope':'New legacy-UCD four-channel pilot; no training run launched, no claim of identical annotation standard or independently verified staging origin.'}
    (ROOT/'qc/UCDDB_prepared_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(summary),flush=True)

if __name__=='__main__':main()
