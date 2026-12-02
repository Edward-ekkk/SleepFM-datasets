"""Preserve all EDF digital samples, explicitly reconstruct the published author timebase.

No original file is edited. Every NPZ field is numeric and contains no identity or
absolute calendar time. Source 1-second EDF records represent 10 author seconds.
"""
from pathlib import Path
import collections, hashlib, json
import numpy as np
from qc_small_pediatric import BASE,dump,jsonl,hashes

def physical_signal(npz,index):
 raw=npz[f'signal_{index:02d}'].astype(np.float64)
 pmin,pmax,dmin,dmax=npz['calibration'][index]
 return (raw-dmin)*(pmax-pmin)/(dmax-dmin)+pmin

def main():
 rows=[json.loads(x) for x in (BASE/'catalog/records_neonatal_robin.jsonl').read_text(encoding='utf-8').splitlines()]
 all_events=[json.loads(x) for x in (BASE/'catalog/events_neonatal_robin.jsonl').read_text(encoding='utf-8').splitlines()]
 codes={v:i for i,v in enumerate(sorted({x['native_type'] for x in all_events}))}
 dest=BASE/'derived/neonatal_robin_author_native';dest.mkdir(parents=True,exist_ok=True);manifest=[]
 for row in rows:
  rid=row['record_id'];path=BASE/row['source_edf_relative_path'];events=[e for e in all_events if e['record_id']==rid]
  with path.open('rb') as f:h=f.read(256);hb=int(h[184:192]);n=int(h[252:256]);s=f.read(hb-256)
  labels=[s[i*16:(i+1)*16].decode().strip() for i in range(n)]
  counts=[int(s[n*216+i*8:n*216+(i+1)*8]) for i in range(n)]
  data=np.memmap(path,dtype='<i2',mode='r',offset=hb,shape=(int(h[236:244]),sum(counts)))
  arrays={};offset=0;ci=0;channels=[]
  for i,label in enumerate(labels):
   raw=np.asarray(data[:,offset:offset+counts[i]]).reshape(-1);offset+=counts[i]
   if label=='EDF Annotations':continue
   ch=row['signal_qc']['channels'][ci];assert ch['name']==label
   assert hashlib.sha256(raw.astype('<i4').tobytes()).hexdigest()==ch['digital_samples_sha256']
   arrays[f'signal_{ci:02d}']=raw.astype('<i2');channels.append(ch);ci+=1
  assert ci==11
  duration=row['timebase_review']['author_protocol_duration_seconds'];a,b=row['analysis_interval_seconds'];seconds=np.arange(int(duration))
  analysis=(seconds>=a)&(seconds+1<=b);exclude=np.zeros(len(seconds),bool);resp=np.zeros(len(seconds),np.int8)
  for e in events:
   lo=max(0,int(np.floor(e['onset_seconds'])));hi=min(len(seconds),int(np.ceil(e['end_seconds'])))
   if e['is_apnea_hypopnea']:resp[lo:hi]=1
   if e['native_type'] in ['ACTIVITY-MOVE','SIGNAL-ARTIFACT','SIGNAL-QUALITY-LOW']:exclude[lo:hi]=1
  resp[~analysis|exclude]=-1
  si=next(i for i,c in enumerate(channels) if c['name']=='SpO2 Radical');sc=channels[si]
  spo2=(arrays[f'signal_{si:02d}'].astype(np.float64)-sc['digital_min'])*(sc['physical_max']-sc['physical_min'])/(sc['digital_max']-sc['digital_min'])+sc['physical_min']
  quantum=(sc['physical_max']-sc['physical_min'])/(sc['digital_max']-sc['digital_min'])
  spo2_valid=((spo2>quantum/2)&(spo2<=100+quantum/2)).reshape(-1,2).all(axis=1)
  respiration_and_spo2_valid=(resp>=0)&spo2_valid
  arrays.update(calibration=np.array([[c['physical_min'],c['physical_max'],c['digital_min'],c['digital_max']] for c in channels],dtype='<f8'),
   source_header_sampling_hz=np.array([c['sampling_hz'] for c in channels],dtype='<f8'),
   author_sampling_hz=np.array([c['sampling_hz']/10 for c in channels],dtype='<f8'),
   source_header_duration_seconds=np.array(row['signal_qc']['file_duration_seconds']),
   author_duration_seconds=np.array(duration),author_time_scale_factor=np.array(10,dtype=np.int16),
   analysis_interval_seconds=np.array([a,b],dtype='<f8'),analysis_mask_1hz=analysis,
   movement_quality_exclusion_mask_1hz=exclude,event_mask_1hz=resp,spo2_valid_mask_1hz=spo2_valid,four_channel_valid_mask_1hz=respiration_and_spo2_valid,
   annotation_onset_seconds=np.array([e['onset_seconds'] for e in events],dtype='<f8'),
   annotation_duration_seconds=np.array([e['duration_seconds'] for e in events],dtype='<f8'),
   annotation_type_code=np.array([codes[e['native_type']] for e in events],dtype='<i2'))
  target=dest/(rid+'.npz');np.savez_compressed(target,**arrays)
  with np.load(target,allow_pickle=False) as z:
   assert set(z.files)==set(arrays)
   for key,expected in arrays.items():
    got=z[key];assert got.dtype.kind in 'biuf' and np.array_equal(got,expected)
   for i,c in enumerate(channels):
    assert len(z[f'signal_{i:02d}'])/float(z['author_sampling_hz'][i])==duration
    physical=physical_signal(z,i)
    assert np.isclose(physical.min(),c['minimum']) and np.isclose(physical.max(),c['maximum'])
  m={'dataset_id':'neonatal_robin','record_id':rid,'subject_group_id':rid,'derived_relative_path':str(target.relative_to(BASE)).replace('\\','/'),**hashes(target),
   'channels':[{'array_key':f'signal_{i:02d}','name':c['name'],'unit':c['unit'],'samples':c['samples'],'source_header_hz':c['sampling_hz'],'author_hz':c['sampling_hz']/10,'digital_samples_sha256':c['digital_samples_sha256'],'rate_evidence':'author SIGNAL_TYPE' if c['name'] in {v['channel'] for v in row['timebase_review']['verified_author_channels']} else 'inferred from common record duration; not explicitly used in author model'} for i,c in enumerate(channels)],
   'scope':'neonatal respiratory event task; all native waveforms preserved, no sleep head or adult AHI',
   'author_duration_seconds':duration,'analysis_interval_seconds':[a,b],'analysis_valid_seconds':int(analysis.sum()),'event_valid_seconds_excluding_movement_quality':int(np.count_nonzero(resp>=0)),
   'four_channel_valid_seconds_after_spo2_screen':int(respiration_and_spo2_valid.sum()),'spo2_invalid_seconds':int((~spo2_valid).sum()),
   'source_edf_sha256':row['source_edf']['sha256'],'all_numeric_roundtrip_verified':True,'all_original_digital_samples_preserved':True,'absolute_times_or_identity_fields_exported':False}
  manifest.append(m);print(json.dumps({'record_id':rid,'bytes':m['bytes'],'channels':ci}),flush=True)
 jsonl(BASE/'catalog/prepared_neonatal_robin_author_native.jsonl',manifest)
 dump(BASE/'qc/neonatal_robin_adapter_summary.json',{'dataset_id':'neonatal_robin','status':'frozen_verified','records':len(manifest),'channels_per_record':11,'total_bytes':sum(x['bytes'] for x in manifest),'event_type_codes':codes,'analysis_valid_seconds':sum(x['analysis_valid_seconds'] for x in manifest),'respiratory_supervised_seconds_after_movement_quality_exclusion':sum(x['event_valid_seconds_excluding_movement_quality'] for x in manifest),'four_channel_valid_seconds_after_spo2_screen':sum(x['four_channel_valid_seconds_after_spo2_screen'] for x in manifest),'spo2_rule':'Both 2Hz samples in a second must be above half a digital quantization step and <=100 plus half step; preserve source values, no clipping or imputation. Source out-of-range values are frequent, use mask for SpO2-inclusive tasks.','all_original_digital_samples_preserved':True,'all_numeric_roundtrip_verified':True,'source_header_conflict_factor':10,'source_files_modified':False,'sleep_supervision':False,'adult_joint_ahi_ready':False,'scope':'author-timebase neonatal respiratory event detection only','event_mask_rule':'any overlap marks apnea/hypopnea positive, ANALYSIS requires whole-second inclusion, movement and quality-low intervals are unknown(-1); exact subsecond intervals separately retained','physical_signal_rule':'(digital - digital_min)*(physical_max-physical_min)/(digital_max-digital_min)+physical_min, calibration columns [physical_min, physical_max, digital_min, digital_max]','time_rule':'sample i occurs at i/author_sampling_hz, origin is source signal start represented as relative zero; do not use source_header_sampling_hz to align labels','all_full_waveform_duplicate_count':0})

if __name__=='__main__':main()
