"""Losslessly publish deidentified numeric signals and native relative pediatric labels.

All9 remain on HOLD for exact joint training: respiratory clock correction in the
EDF export is unconfirmed. Stage schemes are preserved independently, never merged.
"""
import hashlib,json
import numpy as np
from qc_small_pediatric import BASE,dump,jsonl,hashes
from qc_pediatric_psg9 import header

def main():
 rows=[json.loads(l) for l in (BASE/'catalog/records_pediatric_psg9.jsonl').read_text(encoding='utf-8').splitlines()]
 events=[json.loads(l) for l in (BASE/'catalog/events_pediatric_psg9.jsonl').read_text(encoding='utf-8').splitlines()]
 stages=[json.loads(l) for l in (BASE/'catalog/stages_pediatric_psg9.jsonl').read_text(encoding='utf-8').splitlines()]
 ecodes={k:i for i,k in enumerate(sorted({x['native_type'] for x in events}))};ccodes={k:i for i,k in enumerate(sorted({x['native_class'] for x in events}))}
 scodes={'':-1,'W':0,'1':1,'2':2,'3':3,'4':4,'R':5};icodes={'':-1,'IW':0,'A':1,'Q':2,'T':3,'M':4}
 dest=BASE/'derived/pediatric_psg9_native';dest.mkdir(parents=True,exist_ok=True);prepared=[]
 for r in rows:
  rid=r['record_id'];path=BASE/r['source_edf_relative_path'];h=header(path);channels=r['signal_qc']['channels'];duration=r['signal_qc']['file_duration_seconds'];ev=[x for x in events if x['record_id']==rid];st=[x for x in stages if x['record_id']==rid]
  mm=np.memmap(path,dtype='<i2',mode='r',offset=h['header_bytes'],shape=(h['records'],sum(h['counts'])));offset=0;arrays={};ci=0
  for i,label in enumerate(h['labels']):
   raw=np.asarray(mm[:,offset:offset+h['counts'][i]]).reshape(-1);offset+=h['counts'][i]
   if label=='EDF Annotations':continue
   c=channels[ci];assert c['name']==label
   assert hashlib.sha256(raw.astype('<i4').tobytes()).hexdigest()==c['digital_samples_sha256']
   arrays[f'signal_{ci:02d}']=raw.astype('<i2');ci+=1
  assert ci==len(channels)
  factors=np.array([100. if c['name']=='SAO2' else 1. for c in channels]);valid_cal=np.array([c['calibration_valid'] for c in channels])
  arrays.update(sampling_hz=np.array([c['sampling_hz'] for c in channels],dtype='<f8'),
   calibration=np.array([[c['physical_min'],c['physical_max'],c['digital_min'],c['digital_max']] for c in channels],dtype='<f8'),calibration_valid_mask=valid_cal,physical_to_display_factor=factors,
   duration_seconds=np.array(duration),xdf_start_minus_edf_header_seconds=np.array(r['label_qc']['xdf_start_minus_edf_header_seconds']),
   observed_sync_marker_relative_seconds=np.array([x['relative_time_seconds'] for x in r['label_qc']['sync_markers']],dtype='<f8'),
   observed_sync_delta_seconds=np.array([x['sync_delta_seconds'] for x in r['label_qc']['sync_markers']],dtype='<f8'),
   exact_joint_training_ready=np.array(False),
   annotation_onset_seconds=np.array([x['onset_seconds'] for x in ev],dtype='<f8'),annotation_duration_seconds=np.array([x['duration_seconds'] for x in ev],dtype='<f8'),
   annotation_type_code=np.array([ecodes[x['native_type']] for x in ev],dtype='<i2'),annotation_class_code=np.array([ccodes[x['native_class']] for x in ev],dtype='<i2'),annotation_in_signal_mask=np.array([x['fully_inside_signal'] for x in ev],dtype=bool),
   stage_epoch_number=np.array([x['epoch_number'] for x in st],dtype='<i4'),stage_onset_seconds=np.array([x['onset_seconds'] for x in st],dtype='<f8'),stage_duration_seconds=np.array([x['duration_seconds'] for x in st],dtype='<f8'),
   stage_standard_native_code=np.array([scodes[x['native_stage']] for x in st],dtype='<i2'),stage_infant_native_code=np.array([icodes[x['native_infant_stage']] for x in st],dtype='<i2'),stage_in_signal_mask=np.array([x['fully_inside_signal'] for x in st],dtype=bool))
  target=dest/(rid+'.npz');np.savez_compressed(target,**arrays)
  with np.load(target,allow_pickle=False) as z:
   assert set(z.files)==set(arrays)
   for k,a in arrays.items():assert z[k].dtype.kind in 'biuf' and np.array_equal(z[k],a)
   for i,c in enumerate(channels):assert len(z[f'signal_{i:02d}'])/float(z['sampling_hz'][i])==duration
  pref='standard_W_N_REM' if any(x['native_stage'] for x in st) else 'native_InfStage_IW_A_Q_T_M'
  p={'dataset_id':'pediatric_psg9','record_id':rid,'subject_group_id':rid,'derived_relative_path':str(target.relative_to(BASE)).replace('\\','/'),**hashes(target),
   'channels':[{'array_key':f'signal_{i:02d}','name':c['name'],'source_unit':c['unit'],'display_unit':'%' if c['name']=='SAO2' else c['unit'],'sampling_hz':c['sampling_hz'],'samples':c['samples'],'digital_samples_sha256':c['digital_samples_sha256'],'physical_calibration_valid':c['calibration_valid'],'physical_to_display_factor':float(factors[i])} for i,c in enumerate(channels)],
   'duration_seconds':duration,'primary_stage_scheme':pref,'standard_scored_complete_epochs':sum(x['fully_inside_signal'] and bool(x['native_stage']) for x in st),'infant_scored_complete_epochs':sum(x['fully_inside_signal'] and bool(x['native_infant_stage']) for x in st),
   'apnea_hypopnea_events_in_signal':sum(x['fully_inside_signal'] and x['is_apnea_hypopnea'] for x in ev),'excluded_out_of_signal_events':sum(not x['fully_inside_signal'] for x in ev),'excluded_partial_or_out_of_signal_epochs':sum(not x['fully_inside_signal'] for x in st),
   'maximum_observed_sync_delta_seconds':max([abs(x['sync_delta_seconds']) for x in r['label_qc']['sync_markers']] or [0]),'exact_joint_training_ready':False,'scope':'native stage auxiliary tasks or respiratory research with declared clock uncertainty; no adult AHI conversion',
   'all_numeric_roundtrip_verified':True,'all_source_digital_samples_preserved':True,'absolute_times_identity_free':True,'source_edf_sha256':r['source_edf']['sha256'],'source_xdf_sha256':r['source_xdf']['sha256']}
  prepared.append(p);r['derived_relative_path']=p['derived_relative_path'];r['native_package_created']=True;r['primary_stage_scheme']=pref;print(json.dumps({'record_id':rid,'bytes':p['bytes'],'channels':ci,'scheme':pref}),flush=True)
 jsonl(BASE/'catalog/prepared_pediatric_psg9_native.jsonl',prepared);jsonl(BASE/'catalog/records_pediatric_psg9.jsonl',rows)
 summary={'dataset_id':'pediatric_psg9','status':'frozen_verified_native_auxiliary_exact_joint_HOLD','records':len(prepared),'total_bytes':sum(p['bytes'] for p in prepared),'primary_stage_scheme_counts':dict(__import__('collections').Counter(x['primary_stage_scheme'] for x in prepared)),
 'event_type_codes':ecodes,'event_class_codes':ccodes,'standard_stage_native_codes':scodes,'infant_stage_native_codes':icodes,'infant_stage_mapping_note':'Source codes kept as five distinct labels; M is retained as native code, not automatically treated as sleep. No adult stage equivalence imposed.',
 'all_numeric_roundtrip_verified':True,'all_source_digital_samples_preserved':True,'exact_joint_training_ready_records':0,'missing_second_session_record':'pediatric146','out_of_signal_labels_preserved_but_masked':True,
 'maximum_observed_sync_delta_seconds':max(x['maximum_observed_sync_delta_seconds'] for x in prepared),'clock_warning':'Max0.502s is the observed source SyncDelta, not a proven total-error bound. EDF exporter correction status is unconfirmed; relative event timestamps are XDF clock values, unwarped.',
 'clock_format_evidence_url':'https://www.openxdf.org/specs/OpenXDF_Specification_1.5.pdf',
 'calibration_rule':'(digital-dmin)*(pmax-pmin)/(dmax-dmin)+pmin; then multiply physical_to_display_factor. SAO2 factor100 is explicitly supported by all source XDF montage mappings. Invalid calibration channels remain digital-only.',
 'privacy':'Pure numeric NPZ; no patient/staff names, contact details, absolute dates, source headers or free-text annotations.'}
 dump(BASE/'qc/pediatric_psg9_adapter_summary.json',summary);print(json.dumps(summary),flush=True)

if __name__=='__main__':main()
