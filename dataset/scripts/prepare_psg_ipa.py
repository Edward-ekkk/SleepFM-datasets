"""Portable deidentified PSG-IPA and explicit-rater 32-Hz respiratory experiment.
Source EDF waveform payloads are never modified. No consensus labels are inferred.
"""
import os
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
from pathlib import Path
import csv,datetime as dt,hashlib,json,math,shutil
import numpy as np
import pyedflib
from scipy.signal import resample_poly
from scipy.ndimage import maximum_filter1d
import qc_psg_ipa as audit
B=audit.B;OUT=B/'prepared/PSG_IPA';OUT.mkdir(parents=True,exist_ok=True)
RECORDS=[json.loads(x) for x in (B/'catalog/records_PSG_IPA.jsonl').read_text().splitlines()]
SCORES=[json.loads(x) for x in (B/'catalog/scorings_PSG_IPA.jsonl').read_text().splitlines()]
ORDER=['Flow','SpO2','Thor','Abdo'];FS=32
EVENT_BITS={'obstructive apnea':1,'central apnea':2,'mixed apnea':4,'hypopnea':8,'central hypopnea':8,'obstructive hypopnea':8,'apnea':16,'rera':32,'desaturation':64}

def jw(p,o):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(o,ensure_ascii=True,indent=2,allow_nan=False),encoding='utf-8')
def jl(p,o):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(''.join(json.dumps(x,ensure_ascii=True)+'\n' for x in o),encoding='utf-8')
def shafrom(p,offset=0):
 h=hashlib.sha256()
 with p.open('rb') as f:
  f.seek(offset)
  for b in iter(lambda:f.read(2**20),b''):h.update(b)
 return h.hexdigest()
def clean_signal(r):
 src=audit.ROOT/r['source_file'];dst=OUT/'signals_native'/r['task']/(r['record_id']+'.edf');mp=dst.with_suffix('.provenance.json')
 if mp.exists():
  old=json.loads(mp.read_text())
  if old['source_sha256']==r['source_edf_sha256'] and dst.exists() and shafrom(dst)==old['derived_sha256']:return old
 with src.open('rb') as f:
  fixed=f.read(256);hb=int(fixed[184:192]);header=bytearray(fixed+f.read(hb-256));date=audit.clock(fixed)
  header[8:88]=b'X X X X'.ljust(80,b' ');header[88:168]=('Startdate '+date.strftime('%d-%b-%Y').upper()+' X X X').encode().ljust(80,b' ')
  assert not audit.privacy(header[:256])['suspected_direct_identifiers']
  dst.parent.mkdir(parents=True,exist_ok=True);source_payload=hashlib.sha256()
  with dst.open('wb') as out:
   out.write(header)
   for buf in iter(lambda:f.read(2**20),b''):out.write(buf);source_payload.update(buf)
 assert source_payload.hexdigest()==shafrom(dst,hb)
 assert not any(x['text']=='[unreviewed_text_redacted]' for x in r['full_signal_qc']['edf_annotations'])
 with pyedflib.EdfReader(str(dst)) as f:
  assert not f.getPatientName() and not f.getBirthdate() and not f.getPatientCode()
  assert f.file_duration==r['duration_seconds']
 m={'record_id':r['record_id'],'source_sha256':r['source_edf_sha256'],'derived_sha256':shafrom(dst),'derived_file':dst.relative_to(OUT).as_posix(),
    'derived':True,'signal_payload_sha256':source_payload.hexdigest(),'all_signal_payload_bytes_unchanged':True,
    'modification':'Patient and recording identification fields replaced by EDF+ placeholders; previously shifted recording date/time and every waveform byte preserved.',
    'source_header_qc':r['privacy'],'direct_id_fields_cleared':True,'source_files_modified':False}
 jw(mp,m);return m

def export_score(s):
 p=audit.ROOT/s['edf_file'];ann,_,_=audit.tal_annotations(p)
 assert s['edf_text_match_within_csv_millisecond_precision'],'EDF and TXT disagree beyond export precision'
 assert not s['unreviewed_annotation_text_types'],'unreviewed text cannot be copied into portable package'
 dst=OUT/'annotations_relative'/s['task']/s['record_id']/(s['scoring_id']+'.csv');dst.parent.mkdir(parents=True,exist_ok=True)
 with dst.open('w',newline='',encoding='utf-8') as f:
  w=csv.writer(f);w.writerow(['onset_seconds','duration_seconds','label','linked_signal_channel'])
  for t,d,label,ch in ann:
   assert audit.safe_label(label)
   w.writerow([t,d,label,ch])
 return {'record_id':s['record_id'],'scoring_id':s['scoring_id'],'setting':s['setting'],'scorer_id':s['scorer_id'],
         'file':dst.relative_to(OUT).as_posix(),'source_annotation_edf_sha256':shafrom(p),'derived_sha256':shafrom(dst),
         'derived':True,'source_times_from':'EDF+ TAL, full precision; absolute dates and patient header omitted',
         'stage_label_role':s['sleep_stage_label_role'],'respiratory_label_role':s['respiratory_labels_role'],'automatic_is_gold_standard':False}

def indices(t,d,n):return max(0,min(n,int(math.ceil(t*FS-1e-8)))),max(0,min(n,int(math.ceil((t+d)*FS-1e-8))))
def bit(label):
 l=label.lower()
 if l in EVENT_BITS:return EVENT_BITS[l]
 if 'desaturation' in l:return 64
 return 0
def experiment(r):
 rid=r['record_id'];path=audit.ROOT/r['source_file'];n=round(r['duration_seconds']*FS);xs=[];masks=[];channelmeta=[]
 with pyedflib.EdfReader(str(path)) as f:
  names=f.getSignalLabels()
  for name in ORDER:
   source=r['four_channel_mapping'][name];i=names.index(source);h=f.getSignalHeader(i);fs=float(f.getSampleFrequency(i));raw=f.readSignal(i,digital=True);x=f.readSignal(i)
   good=np.isfinite(x)
   if name=='SpO2':good&=(x>0)&(x<=100)
   else:good&=(raw!=h['digital_min'])&(raw!=h['digital_max'])
   if fs==FS:y=x.copy();valid=good;method='native 32 Hz; no resampling'
   elif name=='SpO2' and FS%int(fs)==0:
    repeat=int(FS/fs);y=np.repeat(x,repeat);valid=np.repeat(good,repeat);method=f'zero-order hold from {fs:g} to 32 Hz'
   elif fs>FS and fs%FS==0:
    down=int(fs/FS);y=resample_poly(x,up=1,down=down,window=('kaiser',5.0),padtype='constant')
    # Conservative validity over the full default anti-alias FIR support.
    invalid=maximum_filter1d((~good).astype(np.uint8),size=20*down+1,mode='constant',cval=1)
    valid=np.array([not invalid[i*down:min((i+1)*down,len(invalid))].any() for i in range(len(y))]);method=f'polyphase anti-alias FIR (Kaiser beta5), downsample {fs:g}/32'
   else:raise ValueError('unreviewed_sample_rate')
   assert len(y)==n and len(valid)==n and np.isfinite(y).all()
   xs.append(y.astype(np.float32));masks.append(valid);channelmeta.append({'name':name,'source_channel':source,'source_sampling_hz':fs,'sampling_hz':FS,'unit':h['dimension'],'resampling':method,'valid_samples':int(valid.sum()),'total_samples':n,
      'invalid_policy':'SpO2 nonfinite/zero/>100; other signals nonfinite or exact ADC rails. Exact constant runs are retained. Downsample mask conservatively expands bad input over FIR support.'})
 signal=np.stack(xs);signal_valid=np.stack(masks);arrays={'signal':signal,'signal_valid':signal_valid,'fs':np.array(FS,dtype=np.int16),'channel_names':np.array(ORDER)};labelmeta=[]
 for setting in ['manual','semiauto','auto']:
  scorings=sorted([s for s in SCORES if s['record_id']==rid and s['setting']==setting],key=lambda s:s['scorer_id'] or 0)
  assert len(scorings)==(1 if setting=='auto' else 12)
  allbits=[];allstages=[];allvalid=[];ids=[]
  for s in scorings:
   a,_,_=audit.tal_annotations(audit.ROOT/s['edf_file']);bits=np.zeros(n,dtype=np.uint8);stages=np.full(n,-1,dtype=np.int8)
   off=[t for t,d,l,c in a if l=='Lights off'];on=[t for t,d,l,c in a if l=='Lights on'];assert len(off)==len(on)==1
   tib=np.zeros(n,dtype=bool);i,j=indices(off[0],on[0]-off[0],n);tib[i:j]=True;counts={};resp_events=[]
   for t,d,label,ch in a:
    i,j=indices(t,d,n)
    if label in audit.STAGES:stages[i:j]=audit.STAGES[label]
    eventbit=bit(label)
    if eventbit:
     bits[i:j]|=eventbit;counts[label]=counts.get(label,0)+1
     if eventbit&31:resp_events.append((t,d,label))
   valid=tib&signal_valid.all(axis=0)
   allbits.append(bits);allstages.append(stages);allvalid.append(valid);ids.append(s['scorer_id'] or 0)
   labelmeta.append({'setting':setting,'scorer_id':s['scorer_id'],'source_scoring_id':s['scoring_id'],'event_counts_by_source_label':counts,
      'native_apnea_hypopnea_count':len(resp_events),'tst_seconds_from_prefilled_clinical_hypnogram':s['tst_seconds_from_provided_stages'],
      'native_count_div_tst_hour':len(resp_events)/(s['tst_seconds_from_provided_stages']/3600) if s['tst_seconds_from_provided_stages'] else None,
      'clinical_ahi3a_validated':False,'sample_tst_seconds':float((stages>0).sum()/FS),'scored_tib_seconds':float(tib.sum()/FS),'signal_and_tib_valid_samples':int(valid.sum()),
      'hypnogram_is_expert_repeated_scoring':False,'auto_output_is_reference_gold':False})
  arrays[setting+'_event_bits']=np.stack(allbits);arrays[setting+'_stage_ids']=np.stack(allstages);arrays[setting+'_label_valid']=np.stack(allvalid);arrays[setting+'_scorer_ids']=np.array(ids,dtype=np.int8)
 dest=OUT/'respiration_32hz'/f'{rid}.npz';dest.parent.mkdir(exist_ok=True);np.savez_compressed(dest,**arrays)
 with np.load(dest,allow_pickle=False) as z:
  assert set(z.files)==set(arrays)
  for key,value in arrays.items():assert np.array_equal(z[key],value)
 meta={'record_id':rid,'experiment':'PSG_IPA_Respiration_32Hz_4channel_multirater','derived':True,'source_edf_sha256':r['source_edf_sha256'],
       'file':dest.relative_to(OUT).as_posix(),'sha256':shafrom(dest),'size_bytes':dest.stat().st_size,'duration_seconds':r['duration_seconds'],
       'signal_shape':list(signal.shape),'signal_dtype':'float32 physical units; no model normalization fitted','channels':channelmeta,
       'signal_valid_shape':list(signal_valid.shape),'expert_settings':labelmeta,'event_bit_mapping':EVENT_BITS,'apnea_hypopnea_bit_mask':31,
       'stage_mapping':{'-1':'unknown/unscored','0':'Wake','1':'N1','2':'N2','3':'N3','4':'REM'},
       'label_rasterization':'Sample timestamp i/32 belongs to [onset,onset+duration); overlapping event types preserved as bitwise OR.',
       'label_valid_scope':'Inside that scorer lights-off/on TIB and all four signal masks valid; unknown stage remains -1 separately.',
       'sampling_rate_adapted':True,'full_npz_roundtrip_verified':True,'gold_standard_strategy':'No vote/consensus selected; caller must choose setting and scorer explicitly.',
       'current_joint_ahi_training_ready':False,'remaining_protocol_work':['Native event definitions and TST denominator must be harmonized to the project LABEL_PROTOCOL before pooled training','Subject/cohort overlap with other HMC data requires group-aware experiment design','TIB mask is not a claim of perfectly scored artifact-free ground truth']}
 jw(dest.with_suffix('.json'),meta);print(json.dumps({'prepared_experiment':rid,'bytes':dest.stat().st_size,'scoring_sets':len(labelmeta)}),flush=True);return meta

def main():
 summary=json.loads((B/'qc/PSG_IPA_summary.json').read_text());assert summary['all_expected_files_complete'];assert summary['annotation_pairs_differ_beyond_export_precision']==0
 signals=[clean_signal(r) for r in RECORDS];annotations=[export_score(s) for s in SCORES]
 shutil.copyfile(audit.ROOT/'LICENSE.txt',OUT/'LICENSE.txt')
 jw(OUT/'scorers.json',{'scorers':[{'scorer_id':i,'role':'certified expert sleep technologist; anonymous source ID'} for i in range(1,13)],'settings':{'manual':'independent visual expert task scoring','semiauto':'same expert reviews/edits algorithm prefill','auto':'algorithm prefill; no expert review'},'context_hypnogram_role':'For respiratory/event tasks the clinical hypnogram is fixed, not 12 independent rescored hypnograms.'})
 experiments=[experiment(r) for r in RECORDS if r['task']=='Resp_events']
 jl(OUT/'native_signal_manifest.jsonl',signals);jl(OUT/'annotation_manifest.jsonl',annotations);jl(OUT/'respiration_32hz/manifest.jsonl',experiments)
 manifest={'dataset_id':'PSG_IPA','derived_portable_package':True,'source_url':'https://physionet.org/content/psg-ipa/1.0.0/','doi':'10.13026/esx0-nw71','study_doi':'10.1371/journal.pone.0275530','license':'CC-BY-4.0',
           'native_psg_files':len(signals),'relative_annotation_files':len(annotations),'manual_annotation_sets':240,'semiauto_annotation_sets':240,'auto_prefill_sets':20,'experts':12,
           'respiration_32hz_records':len(experiments),'respiration_expert_scoring_sets_per_record':{'manual':12,'semiauto':12,'auto':1},
           'original_patient_recording_identifiers_published':False,'native_signal_payloads_unchanged':True,'absolute_recording_dates_in_csv':False,
           'shifted_native_edf_dates_preserved':True,'does_not_claim_20_distinct_people_independently_verified':True,'does_not_claim_independent_of_isleeps_hmc':True,
           'training_admission':'Standalone multirater experiment package; existing frozen train/test cohort splits remain separate and no consensus is silently selected.'}
 jw(OUT/'manifest.json',manifest);jw(B/'qc/PSG_IPA_prepared_summary.json',manifest)
 print(json.dumps({'prepared_complete':True,'signals':len(signals),'relative_annotations':len(annotations),'experiments':len(experiments)}),flush=True)
if __name__=='__main__':main()
