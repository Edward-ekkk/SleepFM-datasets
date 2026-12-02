"""Full local QC of two published pediatric PSG archives; never exports identity fields."""
from pathlib import Path, PurePosixPath
import argparse, collections, csv, datetime as dt, hashlib, json, re, shutil, stat, zipfile
import numpy as np
from signal_qc import edf_qc_with_fallback

BASE=Path(__file__).resolve().parents[1]
SOURCES={
 'neonatal_robin':('neonatal_robin_polysomnography.zip','8087d8906e7756644793b473f92014a4',961250582,'https://zenodo.org/records/7711137'),
 'pediatric_psg9':('Pediatric_Sleep_Studies.zip','a1cbae35017d6b6b924d02375cdcc73c',1436384667,'https://zenodo.org/records/23222498'),
}
def dump(path,obj):
 path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')
def jsonl(path,rows):
 path.parent.mkdir(parents=True,exist_ok=True);path.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf-8')
def hashes(path):
 h=hashlib.sha256();m=hashlib.md5()
 with path.open('rb') as f:
  for b in iter(lambda:f.read(2**22),b''):h.update(b);m.update(b)
 return {'sha256':h.hexdigest(),'md5':m.hexdigest(),'bytes':path.stat().st_size}
def extract(dataset):
 filename,md5,size,url=SOURCES[dataset];archive=BASE/'raw'/dataset/filename
 integrity=hashes(archive);assert integrity['bytes']==size and integrity['md5']==md5,'publisher archive mismatch'
 dest=(archive.parent/'extracted').resolve();dest.mkdir(exist_ok=True)
 members=[]
 with zipfile.ZipFile(archive) as z:
  assert sum(i.file_size for i in z.infolist())<10_000_000_000
  seen=set()
  for info in z.infolist():
   raw=info.filename.replace('\\','/');p=PurePosixPath(raw)
   assert not p.is_absolute() and '..' not in p.parts and not re.match(r'^[A-Za-z]:',raw)
   assert not info.flag_bits&1 and not stat.S_ISLNK(info.external_attr>>16)
   target=(dest/Path(*p.parts)).resolve();assert target==dest or dest in target.parents
   assert str(target).casefold() not in seen;seen.add(str(target).casefold())
   if info.is_dir():target.mkdir(parents=True,exist_ok=True);continue
   target.parent.mkdir(parents=True,exist_ok=True)
   h=hashlib.sha256();n=0
   # ZipExtFile verifies CRC at EOF; all members are consumed even on a rerun.
   with z.open(info) as src,target.open('wb') as out:
    for b in iter(lambda:src.read(2**22),b''):out.write(b);h.update(b);n+=len(b)
   assert n==info.file_size
   members.append({'relative_path':str(target.relative_to(BASE)).replace('\\','/'),'bytes':n,'sha256':h.hexdigest(),'zip_crc32':f'{info.CRC:08x}'})
 result={'dataset_id':dataset,'source_url':url,'publisher_md5':md5,'publisher_md5_matches':True,'archive':integrity,'safe_paths':True,'all_member_crc_verified':True,'member_count':len(members),'uncompressed_bytes':sum(x['bytes'] for x in members),'members':members}
 dump(BASE/'qc'/f'{dataset}_archive_integrity.json',result)
 print(json.dumps({k:v for k,v in result.items() if k!='members'}),flush=True)
 return dest

def header_privacy(path):
 with path.open('rb') as f:h=f.read(256)
 patient=h[8:88].decode('latin-1').strip();recording=h[88:168].decode('latin-1').strip()
 tokens=patient.split();r=recording.split()
 # Values stay in memory only: retain explicit booleans and SHA, never identity text.
 is_edfplus=h[192:236].strip().startswith(b'EDF+')
 return {'edf_variant':h[192:236].decode('latin-1').strip() or 'EDF',
   'patient_field_nonempty':bool(patient),'recording_field_nonempty':bool(recording),
   'patient_field_sha256':hashlib.sha256(h[8:88]).hexdigest(),'recording_field_sha256':hashlib.sha256(h[88:168]).hexdigest(),
   'edfplus_name_nonplaceholder':bool(is_edfplus and len(tokens)>3 and not re.fullmatch(r'X+|ANONYMOUS|ANONYMIZED',tokens[3],re.I)),
   'edfplus_birthdate_nonplaceholder':bool(is_edfplus and len(tokens)>2 and tokens[2].upper()!='X'),
   'raw_header_values_exported':False,'raw_release_requires_review':bool(patient or recording)}

def robin_qc(dest):
 dataset='neonatal_robin';rows=[];events=[];details=BASE/'qc'/f'{dataset}_details';details.mkdir(exist_ok=True)
 paths=sorted(dest.rglob('*.edf'));assert len(paths)==19
 for path in paths:
  suffix=re.search(r'(\d+)\.edf$',path.name).group(1);rid='robin'+suffix;label=path.with_name('annotations'+suffix+'.txt')
  cache=details/(rid+'.json')
  if cache.exists():
   row=json.loads(cache.read_text(encoding='utf-8'));row['privacy_review']=header_privacy(path);dump(cache,row);events.extend(row.pop('_events'));rows.append(row);continue
  q=edf_qc_with_fallback(path);origin=dt.datetime.fromisoformat(q.pop('start_datetime')).replace(tzinfo=None)
  annotations=q.pop('edf_annotations');assert not annotations,'review embedded annotations before export'
  duration=q['file_duration_seconds'];privacy=header_privacy(path);assert privacy['edf_variant']!='EDF+D','discontinuous EDF unsupported'
  author_hz={'EKG':200,'Nasal Pressure':200,'Thorax':50,'Abdomen':50,'Pleth Radical':100,'Sentec PCO2':2,'SpO2 Radical':2,'Heart Rate B2B':1,'Heart rate B2B':1}
  verified=[{'channel':c['name'],'header_hz':c['sampling_hz'],'author_hz':author_hz[c['name']],'header_to_author_hz_ratio':c['sampling_hz']/author_hz[c['name']],'duration_from_author_hz_seconds':c['samples']/author_hz[c['name']]} for c in q['channels'] if c['name'] in author_hz]
  assert {x['header_to_author_hz_ratio'] for x in verified}=={10.0}
  assert {x['duration_from_author_hz_seconds'] for x in verified}=={duration*10}
  author_duration=duration*10
  rr=[]
  with label.open(encoding='utf-8-sig',newline='') as f:
   for line,x in enumerate(csv.DictReader(f,delimiter='\t'),start=2):
    start=(dt.datetime.fromisoformat(x['timestamp'])-origin).total_seconds();length=float(x['duration'])
    assert np.isfinite(start) and np.isfinite(length) and length>=0
    rr.append({'dataset_id':dataset,'record_id':rid,'event_id':f'{rid}:row{line}','onset_seconds':start,'duration_seconds':length,'end_seconds':start+length,'native_type':x['type'],'is_apnea_hypopnea':x['type'].startswith(('APNEA-','HYPOPNEA-'))})
  starts=[x['onset_seconds'] for x in rr if x['native_type']=='ANALYSIS-START'];ends=[x['onset_seconds'] for x in rr if x['native_type']=='ANALYSIS-STOP']
  assert len(starts)==len(ends)==1 and 0<=starts[0]<ends[0]<=author_duration+1
  out=[x['event_id'] for x in rr if x['onset_seconds']<0 or x['end_seconds']>author_duration+1e-6]
  header_out=[x['event_id'] for x in rr if x['onset_seconds']<0 or x['end_seconds']>duration+1e-6]
  outside_analysis=[x['event_id'] for x in rr if x['onset_seconds']<starts[0]-1e-6 or x['end_seconds']>ends[0]+1e-6]
  channels={x['name']:x for x in q['channels']};mapping={'Flow':'Nasal Pressure','SpO2':'SpO2 Radical','Thor':'Thorax','Abdo':'Abdomen'}
  missing=[key for key,v in mapping.items() if v not in channels];constant=[key for key,v in mapping.items() if v in channels and channels[v]['all_constant']]
  row={'dataset_id':dataset,'record_id':rid,'subject_group_id':rid,'subject_group_evidence':'publication reports n=19 infants and patient-based leave-one-out; one numbered recording per infant',
   'source_url':SOURCES[dataset][3],'source_edf_relative_path':str(path.relative_to(BASE)).replace('\\','/'),'source_edf':hashes(path),'source_labels':hashes(label),
   'license':'CC BY 4.0','privacy_review':privacy,'signal_qc':q,'four_channel_mapping':mapping,'missing_required_channels':missing,'constant_required_channels':constant,
   'annotation_time_alignment':'exact shifted ISO timestamp minus EDF start, author read_data algorithm; exported only relative seconds',
   'timebase_review':{'status':'source_header_conflict_author_protocol_reconstruction_required','header_duration_seconds':duration,'author_protocol_duration_seconds':author_duration,'header_frequencies_are_10_times_author_frequencies':True,'verified_author_channels':verified,'labels_outside_header_timeline_count':len(header_out),'source_files_modified':False,'basis':'Official author code SIGNAL_TYPE hardcodes rates and read_data constructs labels at 200 Hz independent of EDF metadata. All eight scientific modalities agree on factor 10.','limitation':'Original EDF timebase is not directly compatible. Require explicit documented author-rate override in a future adapter; never silently use header sampling rates.'},
   'analysis_interval_seconds':[starts[0],ends[0]],'annotated_analysis_seconds':ends[0]-starts[0],
   'label_counts':dict(collections.Counter(x['native_type'] for x in rr)),
   'out_of_signal_event_ids':out,'outside_analysis_event_ids':outside_analysis,
   'sleep_labels_available':False,'sleep_label_evidence':'all TXT types inspected; no sleep stage/wake labels supplied',
   'pediatric_respiratory_candidate':not(missing or constant or out),'requires_author_rate_override':True,
   'joint_adult_task_ready':False,'respiratory_adapter_created':False,
   'task_limits':['No sleep/wake truth: cannot train joint sleep head or calculate measured TST/AHI from release.','Neonatal AASM2020 annotations include short events; preserve original duration, do not impose adult 10s minimum or adult severity cutoffs.','Native labels include movement/artifact/low-quality flags; exclude these intervals and outside ANALYSIS markers in future adapter.','No model-ready input tensor generated in this QC step.'],
   'primary_evidence_urls':['https://journals.plos.org/digitalhealth/article?id=10.1371/journal.pdig.0000678','https://github.com/mackelab/neonatal_apnea_prediction/blob/main/src/neonatal_utils.py',SOURCES[dataset][3]],'_events':rr}
  dump(cache,row);rows.append({k:v for k,v in row.items() if k!='_events'});events.extend(rr)
  print(json.dumps({'record_id':rid,'channels':len(channels),'author_protocol_hours':author_duration/3600,'events':len(rr),'out_of_signal_author_timeline':len(out),'out_of_header_timeline':len(header_out),'constant_required':constant,'privacy':privacy}),flush=True)
 jsonl(BASE/'catalog'/f'records_{dataset}.jsonl',rows);jsonl(BASE/'catalog'/f'events_{dataset}.jsonl',events)
 hashes_by=collections.defaultdict(list)
 for row in rows:hashes_by[row['signal_qc']['canonical_signal_sha256']].append(row['record_id'])
 ahe=[x for x in events if x['is_apnea_hypopnea']]
 summary={'dataset_id':dataset,'records':len(rows),'reported_people':19,'full_signal_payloads_decoded':sum(x['signal_qc']['full_signal_payload_decoded'] for x in rows),
 'header_reported_hours':sum(x['signal_qc']['file_duration_seconds'] for x in rows)/3600,'author_protocol_hours':sum(x['timebase_review']['author_protocol_duration_seconds'] for x in rows)/3600,'annotated_analysis_hours':sum(x['annotated_analysis_seconds'] for x in rows)/3600,
 'unique_canonical_signal_count':len(hashes_by),'whole_signal_duplicates':[v for v in hashes_by.values() if len(v)>1],
 'native_label_counts':dict(collections.Counter(x['native_type'] for x in events)),'apnea_hypopnea_events':len(ahe),'apnea_hypopnea_shorter_than_10s':sum(x['duration_seconds']<10 for x in ahe),
 'apnea_hypopnea_duration_range_seconds':[min(x['duration_seconds'] for x in ahe),max(x['duration_seconds'] for x in ahe)],
 'records_four_channel_respiratory_candidates':sum(x['pediatric_respiratory_candidate'] for x in rows),'joint_adult_task_ready':0,'sleep_label_records':0,
 'current_status':'full signal bytes decoded and relative pediatric labels checked against documented author-rate timeline; source EDF timebase has factor10 conflict, so any auxiliary neonatal adapter must explicitly override rates; no sleep/TST supervision',
 'raw_publication_policy':'Do not publish raw EDF/TXT automatically. Relative catalog excludes all absolute timestamps and identity header text.',
 'privacy_name_nonplaceholder_records':[x['record_id'] for x in rows if x['privacy_review']['edfplus_name_nonplaceholder']],
 'privacy_birthdate_nonplaceholder_records':[x['record_id'] for x in rows if x['privacy_review']['edfplus_birthdate_nonplaceholder']],
 'native_scoring_protocol':'2020 AASM neonatal criteria as reported in paper; short events retained; no adult AHI transformation',
 'source_url':SOURCES[dataset][3]}
 dump(BASE/'qc'/f'{dataset}_summary.json',summary);print(json.dumps(summary),flush=True)

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('dataset',choices=SOURCES);p.add_argument('--extract-only',action='store_true');p.add_argument('--skip-extract',action='store_true');args=p.parse_args()
 dest=BASE/'raw'/args.dataset/'extracted' if args.skip_extract else extract(args.dataset)
 if not args.extract_only:
  if args.dataset=='neonatal_robin':robin_qc(dest)
  else:raise NotImplementedError('XDF schema review required before pediatric9 full QC')
