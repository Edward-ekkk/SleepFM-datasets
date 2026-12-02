"""Evidence-gated 32-Hz adapter for Respiration in insomnia.

Input: unchanged downloaded archives, full-signal QC and same-signal clock fits.
Output: one HDF5 per accepted subject with four channels, masks, stage labels,
event intervals, provenance, and an explicit accepted/hold registry. No training.
"""
import argparse,collections,datetime,gc,hashlib,io,json,math,shutil,subprocess
from pathlib import Path
import h5py,numpy as np,scipy.io
from scipy.ndimage import maximum_filter1d
from scipy.signal import resample_poly
from qc_respiration_insomnia import ROOT,RAW,OUT,SCRATCH,TAR,ident,names,FS,STAGE_MAP

DEST=ROOT/'processed/respiration_insomnia_32hz';DEST.mkdir(parents=True,exist_ok=True)
CHANNELS=['PressureFlow','Thorax','Abdom','SpO2'];TARGET_FS=32
STAGE_CODE={'W':0,'N1':1,'N2':2,'N3':3,'R':4}
EVENT_CODE={'Hypopnea':1,'Hypopnoea':1,'Obstructive Apnea':2,'Central Apnea':3,'Mixed Apnea':4,'Apnea':5,'Apnoea':5}
MASK_BITS={'1':'nonfinite_native','2':'SpO2_zero_or_above100','4':'respiratory_export_rail_abs_ge999.99','8':'invalid_resampling_support_or_edge','16':'invalid_resampled_value'}
GATES={'full_night_exact_value_fraction_min':.98,'each_quarter_exact_value_fraction_min':.95,'quarter_best_offset_range_max_s':1.,'near_best_offset_range_max_s':1.5,'minimum_eligible_30s_epochs':20,'epoch_joint_valid_fraction_min':.8}

def stamp(s):
    try:return datetime.datetime.strptime(s,'%m/%d/%Y %I:%M:%S %p')
    except ValueError:return datetime.datetime.strptime(s,'%m/%d/%Y')

def asjson(value):return json.dumps(value,ensure_ascii=False)

def decisions():
    point={r['subject_id']:r for r in map(json.loads,(OUT/'spo2_clock_alignment_diagnostics.jsonl').read_text(encoding='utf-8').splitlines())}
    means={r['subject_id']:r for r in map(json.loads,(OUT/'spo2_clock_alignment_mean30.jsonl').read_text(encoding='utf-8').splitlines())}
    qc={r['subject_id']:r for r in map(json.loads,(OUT/'subject_signal_label_qc.jsonl').read_text(encoding='utf-8').splitlines())}
    labs={}
    for r in map(json.loads,(OUT/'decoded_labels.jsonl').read_text(encoding='utf-8').splitlines()):labs.setdefault(r['subject_id'],{})[r['kind']]=r
    result=[]
    for sid,pt in point.items():
        src=means.get(sid,pt);f=src['fit'];q=f['quarters'];reasons=[]
        width=f['within_0_001_of_best_shift_max_s']-f['within_0_001_of_best_shift_min_s'];spread=max(x['best_shift_s'] for x in q)-min(x['best_shift_s'] for x in q)
        if f['exact_fraction']<.98:reasons.append('full-night same-signal match below98%')
        if min(x['exact_fraction'] for x in q)<.95:reasons.append('one quarter same-signal match below95%')
        if spread>1:reasons.append('quarter offsets differ by more than1s')
        if width>1.5:reasons.append('offset peak ambiguous by more than1.5s')
        reference=stamp(src['source_spo2_txt_start_time']);shift=f['best_shift_s'];offsets={}
        for k,label in labs[sid].items():
            delta=(stamp(label['start_time'])-reference).total_seconds()
            offsets[k]=delta+shift
            if abs(delta)>120:reasons.append('source file StartTime disagreement exceeds120s: '+k)
        row={'subject_id':sid,'alignment_status':'accepted' if not reasons else 'hold','hold_reasons':reasons,'acceptance_gates':GATES,
             'alignment_source':'30s_forward_mean_of_same_SpO2' if sid in means else 'native_same_SpO2_values','txt_time_to_mat_shift_s':shift,
             'all_source_clock_to_mat_offsets_s':offsets,'reference_spo2_start_time':src['source_spo2_txt_start_time'],
             'source_time_equation':'MAT time = original TXT onset relative to its own StartTime + all_source_clock_to_mat_offsets_s[kind]',
             'exact_fraction':f['exact_fraction'],'quarter_exact_fractions':[x['exact_fraction'] for x in q],
             'quarter_offset_range_s':spread,'peak_ambiguity_range_s':width,'time_uncertainty_s':max(.25,spread,width),
             'signal_duration_s':qc[sid]['signals']['SpO2']['duration_s'],'signal_sampling_hz_native':{k:FS[k] for k in CHANNELS},
             'labels':labs[sid],'signal_qc':qc[sid]['signals'],'clinical_ahi_validated':False}
        result.append(row)
    return result

def create_record(row):
    sid=row['subject_id'];n=round(row['signal_duration_s']*32);path=DEST/(sid+'.h5')
    stages=np.full(n,-1,dtype=np.int8);unknown_intervals=[];clipped_stage_count=0
    for lab in row['labels']['stages']['rows']:
        t=lab['onset_s']+row['all_source_clock_to_mat_offsets_s']['stages'];end=t+30
        a=max(0,math.ceil(t*32));b=min(n,math.ceil(end*32))
        if b<=a:continue
        if t<0 or end>n/32:clipped_stage_count+=1
        canonical=STAGE_MAP.get(lab['label']);code=STAGE_CODE.get(canonical,-1);stages[a:b]=code
        if code<0:unknown_intervals.append({'onset_s':max(0,t),'end_s':min(n/32,end),'original_label':lab['label']})
    event_class=np.zeros(n,dtype=np.int8);events=[];outside=0;clipped_event_count=0
    for lab in row['labels']['flow_events']['rows']:
        t=lab['onset_s']+row['all_source_clock_to_mat_offsets_s']['flow_events'];end=t+lab['duration_s']
        if end<=0 or t>=n/32:outside+=1;continue
        if t<0 or end>n/32:clipped_event_count+=1
        event={**lab,'onset_mat_s':max(0,t),'end_mat_s':min(n/32,end),'unclipped_onset_mat_s':t,'source_duration_s':lab['duration_s'],'target_code':EVENT_CODE.get(lab['event_type'],0)}
        events.append(event)
        if event['target_code']:
            a=max(0,math.ceil(t*32));b=min(n,math.ceil(end*32));event_class[a:b]=event['target_code']
    with h5py.File(path,'w') as h:
        h.create_dataset('signals',shape=(4,n),dtype='f4',chunks=(1,min(n,9600)),compression='gzip',compression_opts=4,shuffle=True,fillvalue=np.nan)
        h.create_dataset('invalid_reason_mask',shape=(4,n),dtype='u1',chunks=(1,min(n,9600)),compression='gzip',compression_opts=1,fillvalue=255)
        h.create_dataset('sleep_stage',data=stages,compression='gzip',compression_opts=1)
        h.create_dataset('respiratory_event_class',data=event_class,compression='gzip',compression_opts=1)
        h.create_dataset('source_respiratory_events_json',data=asjson(events),dtype=h5py.string_dtype('utf-8'))
        h.create_dataset('unknown_stage_intervals_json',data=asjson(unknown_intervals),dtype=h5py.string_dtype('utf-8'))
        h.attrs['subject_id']=sid;h.attrs['sampling_hz']=32;h.attrs['channels_json']=asjson(CHANNELS)
        h.attrs['stage_codes_json']=asjson(STAGE_CODE);h.attrs['event_codes_json']=asjson(EVENT_CODE);h.attrs['invalid_mask_bits_json']=asjson(MASK_BITS)
        h.attrs['source_doi']='10.17632/zt4rgyf5yf.2';h.attrs['source_license']='CC BY 4.0';h.attrs['clinical_ahi_validated']=False
        h.attrs['time_alignment_json']=asjson({k:v for k,v in row.items() if k not in ['labels','signal_qc']})
        h.attrs['units_note']='Respiratory source scaling retained (exported approximately +/-1000); SpO2 in percent. No z-normalization.'
        h.attrs['source_native_hz_json']=asjson(row['signal_sampling_hz_native']);h.attrs['creation_complete']=False
        h.attrs['resampling_json']=asjson({'PressureFlow':'256to32Hz scipy resample_poly(1,8), invalid filter-support masked','Thorax':'native32Hz','Abdom':'native32Hz','SpO2':'native4Hz zero-order hold repeated8times to32Hz; no new temporal information'})
        h.attrs['clipped_stage_intervals']=clipped_stage_count;h.attrs['clipped_event_intervals']=clipped_event_count;h.attrs['outside_event_intervals']=outside
    row['prepared_path']=str(path)

def convert_signal(a,channel):
    a=np.asarray(a).ravel().astype(np.float32);reason=np.zeros(len(a),dtype=np.uint8)
    reason[~np.isfinite(a)]|=1
    if channel=='SpO2':reason[(a<=0)|(a>100)]|=2
    else:reason[np.abs(a)>=999.99]|=4
    bad=reason>0;clean=np.where(bad,0,a)
    fs=FS[channel]
    if fs==32:return clean,reason
    if fs==256:
        y=resample_poly(clean,1,8);support=maximum_filter1d(bad.astype(np.uint8),size=161,mode='constant',cval=1)[::8][:len(y)]
        mask=reason[::8][:len(y)].copy();mask[support>0]|=8
    elif fs==4:
        # Saturation is a slow percentage/step series: preserve each native
        # observation without FIR gain ripple, overshoot or invented dynamics.
        y=np.repeat(clean,8);mask=np.repeat(reason,8)
    else:raise ValueError(fs)
    mask[~np.isfinite(y)]|=16
    if channel=='SpO2':mask[(y<=0)|(y>100)]|=16
    return y,mask

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--finalize-only',action='store_true');args=ap.parse_args()
    rows=decisions();accepted={r['subject_id']:r for r in rows if r['alignment_status']=='accepted'}
    for r in accepted.values():
        if args.finalize_only:r['prepared_path']=str(DEST/(r['subject_id']+'.h5'))
        else:create_record(r)
    for channel in ([] if args.finalize_only else CHANNELS):
        for member in names(RAW/(channel+'.rar'),'.mat'):
            if shutil.disk_usage(ROOT).free<14*1024**3:raise OSError('Preserve12GiB plus temp headroom')
            temp=SCRATCH/'adapter_decode.mat'
            with temp.open('wb') as f:subprocess.run([TAR,'-xOf',str(RAW/(channel+'.rar')),member],stdout=f,stderr=subprocess.PIPE,check=True)
            data=scipy.io.loadmat(temp,simplify_cells=True)
            for group,struct in data.items():
                if group.startswith('__'):continue
                for key,arr in struct.items():
                    sid=ident(key)
                    if sid not in accepted:continue
                    y,mask=convert_signal(arr,channel);row=accepted[sid]
                    with h5py.File(row['prepared_path'],'r+') as h:
                        assert len(y)==h['signals'].shape[1]
                        h['signals'][CHANNELS.index(channel)]=np.where(mask==0,y,np.nan)
                        h['invalid_reason_mask'][CHANNELS.index(channel)]=mask
            del data,struct,arr;gc.collect();temp.unlink()
            print(json.dumps({'adapted':member,'channel':channel}),flush=True)
    for row in rows:
        if row['alignment_status']=='accepted':
            path=Path(row['prepared_path'])
            with h5py.File(path,'r+') as h:
                masks=h['invalid_reason_mask'][:];stages=h['sleep_stage'][:];joint=np.all(masks==0,axis=0)&(stages>=0)
                usable=[]
                for epoch in row['labels']['stages']['rows']:
                    code=STAGE_CODE.get(STAGE_MAP.get(epoch['label']),-1)
                    start=math.ceil((epoch['onset_s']+row['all_source_clock_to_mat_offsets_s']['stages'])*32)
                    if code<0 or start<0 or start+960>len(stages):continue
                    part=joint[start:start+960]
                    if part.mean()>=.8 and np.all(stages[start:start+960]==code):usable.append(start)
                if 'eligible_30s_window_start_samples'in h:del h['eligible_30s_window_start_samples']
                h.create_dataset('eligible_30s_window_start_samples',data=np.asarray(usable,dtype=np.int64))
                h.attrs['creation_complete']=True
                row['valid_fraction_per_channel']={c:float((masks[i]==0).mean()) for i,c in enumerate(CHANNELS)}
                row['joint_signal_and_stage_valid_fraction']=float(joint.mean());row['eligible_30s_epochs']=len(usable)
                row['mask_bit_counts']={c:{bit:int(np.count_nonzero(masks[i]&int(bit))) for bit in MASK_BITS} for i,c in enumerate(CHANNELS)}
                row['clipped_stage_intervals']=int(h.attrs['clipped_stage_intervals']);row['clipped_event_intervals']=int(h.attrs['clipped_event_intervals'])
                if len(usable)<20:row['alignment_status']='hold_quality';row['hold_reasons'].append('fewer than20 eligible30s windows')
            sha=hashlib.sha256()
            with path.open('rb') as f:
                for b in iter(lambda:f.read(4*1024*1024),b''):sha.update(b)
            row['prepared_sha256']=sha.hexdigest();row['prepared_bytes']=path.stat().st_size
        row.pop('labels');row.pop('signal_qc')
    (OUT/'adapter_record_registry.jsonl').write_text(''.join(asjson(r)+'\n' for r in rows),encoding='utf-8')
    (OUT/'accepted_record_ids.txt').write_text('\n'.join(r['subject_id'] for r in rows if r['alignment_status']=='accepted')+'\n',encoding='utf-8')
    summary={'source_records':len(rows),'prepared_hdf5':sum('prepared_path'in r for r in rows),'accepted_records':sum(r['alignment_status']=='accepted' for r in rows),
             'held_records':sum(r['alignment_status']!='accepted' for r in rows),'bytes':sum(r.get('prepared_bytes',0) for r in rows),'eligible_30s_windows':sum(r.get('eligible_30s_epochs',0) for r in rows if r['alignment_status']=='accepted'),
             'acceptance_gates':GATES,'channels':CHANNELS,'sampling_hz':32,'clinical_ahi_validated':False,'training_performed':False,
             'important_note':'Same-signal offset estimates have explicit<=1s quarter consistency. Epoch means use source30s window semantics, while native SpO2 directly matches irregularTXT. Source event definitions retained; not asserted identical to currentAASM. All original archives retained.'}
    (OUT/'adapter_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8');print(asjson(summary),flush=True)

if __name__=='__main__':main()
