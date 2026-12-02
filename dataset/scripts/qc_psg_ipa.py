"""Incremental full PSG-IPA audit; source bytes never edited. Annotation-only EDF
exports have zero record duration, rejected by edflib; native TAL decoding is
checked against the independent companion text export for every scoring file.
"""
import os
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1';os.environ['MKL_NUM_THREADS']='1'
from pathlib import Path
from collections import Counter,defaultdict
import argparse,csv,datetime as dt,hashlib,json,re,time,xml.etree.ElementTree as ET
import numpy as np
from signal_qc import edf_qc_with_fallback
B=Path(__file__).resolve().parents[1];ROOT=B/'raw/PSG_IPA';D=B/'qc/psg_ipa_details';D.mkdir(exist_ok=True)
PLAN=[json.loads(x) for x in (B/'catalog/additional_task_plan.jsonl').read_text().splitlines() if 'PSG_IPA' in x]
PLAN={x['file_name']:x for x in PLAN}
STAGES={'Sleep stage W':0,'Sleep stage N1':1,'Sleep stage N2':2,'Sleep stage N3':3,'Sleep stage R':4,'Sleep stage ?':-1,'Sleep stage M':-1}

def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(2**20),b''):h.update(b)
 return h.hexdigest()
def jw(p,v):p.write_text(json.dumps(v,ensure_ascii=True,indent=2,allow_nan=False),encoding='utf-8')
def jl(p,r):p.write_text(''.join(json.dumps(x,ensure_ascii=True,allow_nan=False)+'\n' for x in r),encoding='utf-8')
def clock(b):return dt.datetime.strptime((b[168:176]+b[176:184]).decode(),'%d.%m.%y%H.%M.%S')
def readhead(p):
 with p.open('rb') as f:b=f.read(256)
 return b
def privacy(b):
 p=b[8:88].decode('latin1').strip().split();r=b[88:168].decode('latin1').strip().split()
 # Only EDF+ placeholders and documented study IDs allowed; never log raw values.
 patient_safe=not p or (len(p)>=4 and all(x in ['X','M','F'] or bool(re.fullmatch('SN\\d+(?:_\\w+)?',x)) for x in p))
 record_safe=not r or (r[0]=='Startdate' and len(r)>=5 and all(x=='X' for x in r[2:]))
 return {'patient_field_nonempty':bool(p),'recording_field_nonempty':bool(r),'patient_header_only_placeholders_or_study_id':patient_safe,
         'recording_header_only_shifted_date_and_placeholders':record_safe,'suspected_direct_identifiers':not(patient_safe and record_safe),
         'identity_values_not_serialized':True}
def safe_label(s):return bool(re.fullmatch(r'(Sleep stage (?:W|N1|N2|N3|R|\?|M)|Lights (on|off)|.*(?:arousal|apnea|hypopnea|movement|desaturation|RERA|artifact).*)',s,re.I)) and len(s)<100

def tal_annotations(p):
 b=p.read_bytes();ns=int(b[252:256]);hb=int(b[184:192]);nr=int(b[236:244]);rd=float(b[244:252]);pos=256
 names=[b[pos+16*i:pos+16*(i+1)].decode().strip() for i in range(ns)]
 assert ns==1 and names==['EDF Annotations'];off=256+(16+80+8*5+80)*ns;spr=int(b[off:off+8]);assert len(b)==hb+nr*spr*2
 out=[];timekeeping=0
 for chunk in b[hb:].split(b'\x00'):
  if not chunk:continue
  fields=chunk.split(b'\x14');timing=fields[0].split(b'\x15');onset=float(timing[0]);duration=float(timing[1]) if len(timing)>1 else 0.
  descriptions=[x.decode('utf-8') for x in fields[1:] if x]
  if not descriptions:timekeeping+=1
  for desc in descriptions:
   text,*ch=desc.split('@@',1);out.append((round(onset,6),round(duration,6),text,ch[0] if ch else ''))
 return out,{'full_annotation_payload_decoded':True,'native_format':'EDF+ TAL annotation-only','header_duration_zero':rd==0,'pyedflib_compatibility':'zero-duration annotation export rejected by strict edflib; native TAL vs companion CSV validated','timekeeping_tals':timekeeping,'privacy':privacy(b[:256])},clock(b[:256])

def csv_annotations(p,start):
 out=[];mismatch=0;maxround=0.
 with p.open(encoding='utf-8-sig',newline='') as f:
  for r in csv.DictReader(f,skipinitialspace=True):
   onset=float(r['Recording onset']);duration=float(r['Duration']);s=(r['Annotation'] or '').strip();ch=(r.get('Linked channel') or '').strip()
   stamp=r['Date'].strip()+' '+r['Time'].strip();fmt='%d.%m.%y %H.%M.%S.%f' if len(r['Time'].split('.'))==4 else '%d.%m.%y %H.%M.%S'
   absolute=dt.datetime.strptime(stamp,fmt);precise=(absolute-start).total_seconds();err=abs(precise-onset);mismatch+=err>.0011;maxround=max(maxround,err)
   out.append((round(precise,6),round(duration,6),s,ch))
 return out,mismatch,maxround

def annot_record(p,psg):
 edf,formatq,start=tal_annotations(p);txt,mismatch,maxround=csv_annotations(p.with_suffix('.txt'),start);same=Counter(edf)==Counter(txt)
 left=defaultdict(list);right=defaultdict(list)
 for t,d,s,ch in edf:left[(s,ch)].append((t,d))
 for t,d,s,ch in txt:right[(s,ch)].append((t,d))
 near=set(left)==set(right);max_clock_error=0.;max_duration_error=0.
 for k in set(left)|set(right):
  x=sorted(left[k]);y=sorted(right[k])
  if len(x)!=len(y):near=False;continue
  if x:
   delta=np.abs(np.asarray(x)-np.asarray(y));max_clock_error=max(max_clock_error,float(delta[:,0].max()));max_duration_error=max(max_duration_error,float(delta[:,1].max()))
   duration_roundtrip=all(abs(a[1]-b[1])<=.0000011 or abs(float(format(a[1],'.6g'))-b[1])<=1e-8 for a,b in zip(x,y))
   near=near and bool(np.all(delta[:,0]<=.00051) and duration_roundtrip)
 task=p.relative_to(ROOT).parts[0];setting=p.parent.name;scorer=re.search(r'_scorer(\d+)$',p.stem);dur=psg['duration_seconds']
 labels=Counter(s for t,d,s,ch in txt);unknown={s:cnt for s,cnt in labels.items() if not safe_label(s)}
 stages=[(t,d,s) for t,d,s,ch in txt if s.startswith('Sleep stage')];stages.sort();events=[(t,d,s) for t,d,s,ch in txt if re.search('apnea|hypopnea',s,re.I)]
 bad=sum(t<-.001 or d<0 or t+d>dur+.001 for t,d,s,ch in txt)
 stage_overlap=sum(stages[i][0]<stages[i-1][0]+stages[i-1][1]-.001 for i in range(1,len(stages)))
 sleep_seconds=sum(d for t,d,s in stages if STAGES.get(s,-1)>0)
 lights={k:[t for t,d,s,ch in txt if s==k] for k in ['Lights off','Lights on']}
 if task=='Sleep_stages':role='target_rescored_stages' if setting!='auto' else 'algorithm_prefill_stages'
 else:role='fixed_clinical_context_hypnogram_not_independent_rater_rescoring'
 def target(s):
  return (s.startswith('Sleep stage') if task=='Sleep_stages' else 'arousal' in s.lower() if task=='EEG_arousals' else bool(re.search('apnea|hypopnea|RERA|desaturation',s,re.I)) if task=='Resp_events' else 'movement' in s.lower())
 derived=None
 if formatq['privacy']['suspected_direct_identifiers']:
  payload=p.read_bytes();hb=int(payload[184:192]);clean=bytearray(payload);clean[8:88]=b'X X X X'.ljust(80,b' ')
  clean[88:168]=('Startdate '+start.strftime('%d-%b-%Y').upper()+' X X X').encode().ljust(80,b' ')
  dest=B/'derived_deidentified/PSG_IPA'/p.relative_to(ROOT);dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(clean)
  same_payload=payload[hb:]==clean[hb:];assert same_payload;assert not privacy(clean[:256])['suspected_direct_identifiers']
  derived={'source_sha256':sha(p),'derived_sha256':sha(dest),'derived_file':dest.relative_to(B).as_posix(),'derived':True,'only_patient_recording_header_fields_replaced':True,'annotation_payload_unchanged':True,'shifted_recording_dates_and_timing_unchanged':True}
 return {'analysis_version':4,'dataset_id':'PSG_IPA','record_id':psg['record_id'],'task':task,'scoring_id':p.stem,'setting':setting,'scorer_id':int(scorer[1]) if scorer else None,
         'scorer_is_participant':False,'edf_file':p.relative_to(ROOT).as_posix(),'text_file':p.with_suffix('.txt').relative_to(ROOT).as_posix(),
         **formatq,'edf_text_annotation_multisets_equal':same,'edf_annotations':len(edf),'text_annotations':len(txt),
         'edf_text_match_within_csv_millisecond_precision':near,'edf_vs_csv_clock_max_difference_seconds':max_clock_error,'edf_vs_csv_duration_max_difference_seconds':max_duration_error,'csv_duration_precision_rule':'Exact duration or round-trip through six significant digits; onset clock rounded to millisecond. EDF TAL used for derived truth.',
         'csv_numeric_onset_rounding_rows':mismatch,'csv_numeric_onset_max_rounding_seconds':maxround,'csv_time_precision_policy':'Use full Date+Time column minus shifted start; numeric Recording onset column is rounded to six significant digits, up to 0.05 seconds.',
         'edf_vs_csv_clock_disagreement':not near,'annotation_header_matches_psg_clock':start==dt.datetime.fromisoformat(psg['shifted_start_datetime']),
         'annotation_intervals_outside_psg':bad,'safe_label_counts':{s:n for s,n in labels.items() if safe_label(s)},
         'unreviewed_annotation_text_types':len(unknown),'unreviewed_annotation_text_hash_counts':{hashlib.sha256(s.encode()).hexdigest():n for s,n in unknown.items()},
         'target_annotation_counts':{s:n for s,n in labels.items() if target(s) and safe_label(s)},'sleep_stage_label_role':role,
         'stage_interval_count':len(stages),'stage_total_seconds':sum(d for t,d,s in stages),'stage_overlap_count':stage_overlap,
         'stage_non30s_intervals':sum(abs(d-30)>.001 for t,d,s in stages),'unrecognized_stage_codes':sum(s not in STAGES for t,d,s in stages),
         'tst_seconds_from_provided_stages':sleep_seconds,'lights_markers':lights,
         'stage_sequence_sha256':hashlib.sha256(json.dumps(stages,ensure_ascii=True,separators=(',',':')).encode()).hexdigest(),
         'respiratory_event_count':len(events),'native_event_index_per_tst_hour':len(events)/(sleep_seconds/3600) if sleep_seconds else None,
         'computed_index_is_aasm3a_validated':False,'respiratory_labels_role':'target_expert_rescoring' if task=='Resp_events' and setting!='auto' else 'algorithm_target_prefill' if task=='Resp_events' else 'prefilled_clinical_context_not_target_rescored',
         'automatic_is_gold_standard':False,'source_files_unmodified':True,'deidentified_annotation_copy':derived}

def run(watch=False):
 checks={};cp=D/'file_checks.jsonl'
 if cp.exists():checks={x['file_name']:x for x in map(json.loads,cp.read_text().splitlines())}
 while True:
  available={n for n,r in PLAN.items() if (ROOT/n).is_file() and (ROOT/n).stat().st_size==r['size_bytes']}
  # Full hashes once per complete immutable source file.
  for n in sorted(available-set(checks)):
   p=ROOT/n;checks[n]={'file_name':n,'size_bytes':p.stat().st_size,'size_verified':True,'sha256':sha(p)}
   if p.suffix=='.txt':p.read_text(encoding='utf-8-sig');checks[n]['text_decoded']=True
   elif p.suffix=='.xml':ET.parse(p);checks[n]['xml_parsed']=True
  jl(cp,list(checks.values()))
  primary=[n for n in sorted(available) if '/PSG/' in n and n.endswith('.edf')]
  for n in primary:
   p=ROOT/n;rid=p.stem;dp=D/(rid+'.json')
   if dp.exists():continue
   b=readhead(p);q=edf_qc_with_fallback(p);q['edf_annotations']=[{'onset':x['onset'],'duration':x['duration'],'text':x['text'] if safe_label(x['text']) else '[unreviewed_text_redacted]'} for x in q['edf_annotations']]
   channels={c['name']:c for c in q['channels']};mapping={k:next((x for x in channels if x.lower()==name),None) for k,name in [('Flow','resp nasal'),('Thor','resp chest'),('Abdo','resp abdomen'),('SpO2','sao2')]}
   rec={'dataset_id':'PSG_IPA','record_id':rid,'task':n.split('/')[0],'subject_id':rid,'night_id':rid,'identity_semantics':'task-specific surrogate recording ID; SN number is local to task, not shared across tasks',
        'source_file':n,'source_edf_sha256':checks[n]['sha256'],'source_url':'https://physionet.org/content/psg-ipa/1.0.0/',
        'license':'CC-BY-4.0','duration_seconds':q['file_duration_seconds'],'shifted_start_datetime':clock(b).isoformat(),
        'source_declares_anonymized_and_shifted_dates':True,'privacy':privacy(b),'full_signal_qc':q,'four_channel_mapping':mapping,
        'four_channel_signal_present':all(v is not None for v in mapping.values()),'current_joint_ahi_training_ready':False,
        'scoring_strategy':'Keep 12 manual raters, 12 human-reviewed algorithm-assisted raters, and one automatic prefill separate; no majority gold chosen.'}
   jw(dp,rec);print(json.dumps({'new_psg_decoded':rid,'channels':len(q['channels']),'duration':q['file_duration_seconds']}),flush=True)
  records={p.stem:json.loads(p.read_text()) for p in D.glob('SN*.json') if '_scoring_' not in p.stem}
  annpath=D/'annotation_checks.jsonl';annrows=[json.loads(x) for x in annpath.read_text().splitlines()] if annpath.exists() else [];annrows=[a for a in annrows if a.get('analysis_version')==4];done={x['edf_file'] for x in annrows}
  for n in sorted(available):
   if '/Annotations/' not in n or not n.endswith('.edf') or n in done or n[:-4]+'.txt' not in available:continue
   p=ROOT/n;rid=re.sub(r'_(auto|manual|semiauto)(?:_scorer\d+)?$','',p.stem)
   if rid not in records:continue
   annrows.append(annot_record(p,records[rid]));done.add(n)
  jl(annpath,annrows)
  complete=len(available)==len(PLAN) and len(records)==20 and len(annrows)==500
  summarize(records,annrows,checks,complete)
  print(json.dumps({'available_files':len(available),'expected_files':len(PLAN),'psg_decoded':len(records),'annotation_pairs_decoded':len(annrows),'complete':complete}),flush=True)
  if complete or not watch:return
  time.sleep(20)

def summarize(records,annrows,checks,complete):
 official={}
 if (ROOT/'SHA256SUMS.txt').exists():
  for line in (ROOT/'SHA256SUMS.txt').read_text().splitlines():
   h,n=line.split(maxsplit=1);official[n.lstrip('*')]=h
 for n,c in checks.items():c['official_sha256_listed']=n in official;c['official_sha256_match']=c['sha256']==official[n] if n in official else None
 jl(B/'qc/PSG_IPA_file_integrity.jsonl',list(checks.values()))
 isle=[]
 for p in (B/'qc/isleeps_details').glob('SN*.json'):
  if not re.fullmatch('SN\\d+\\.json',p.name):continue
  try:isle.append(json.loads(p.read_text()))
  except (ValueError,OSError):pass
 cross=[];groups=defaultdict(list)
 for rid,r in records.items():
  r['source_recording_surrogate_id']=rid;r['subject_id']=None;r['person_identity_independently_verified']=False
  ars=[a for a in annrows if a['record_id']==rid];r['annotation_sets_checked']=len(ars);r['scoring_settings_counts']=dict(Counter(a['setting'] for a in ars));r['all_annotation_pairs_match']=all(a['edf_text_annotation_multisets_equal'] for a in ars)
  r['all_annotation_pairs_agree_at_export_precision']=all(a['edf_text_match_within_csv_millisecond_precision'] for a in ars)
  r['stage_context_hash_count']=len({a['stage_sequence_sha256'] for a in ars});r['manual_tst_seconds']={str(a['scorer_id']):a['tst_seconds_from_provided_stages'] for a in ars if a['setting']=='manual'}
  r['manual_resp_event_counts']={str(a['scorer_id']):a['respiratory_event_count'] for a in ars if a['setting']=='manual'}
  r['joint_signal_and_reference_candidate']=r['task'] in ['Resp_events','Limb_movements'] and r['four_channel_signal_present'] and any(a['setting']=='manual' and a['tst_seconds_from_provided_stages']>0 for a in ars) and r['all_annotation_pairs_agree_at_export_precision']
  r['has_any_native_apnea_hypopnea_event']=any(a['respiratory_event_count']>0 for a in ars)
  r['zero_event_context_note']='A zero-event clinical context is retained as a candidate negative recording, not discarded or counted as a missing hypnogram; current training admission remains false.'
  r['joint_reference_role']='expert_rescored_respiratory_events_with_fixed_clinical_hypnogram' if r['task']=='Resp_events' else 'fixed_clinical_context_events_not_target_rescored' if r['task']=='Limb_movements' else 'no_respiratory_reference_expected'
  r['original_annotation_publish_hold']=any(a['privacy']['suspected_direct_identifiers'] for a in ars)
  r['deidentified_annotation_replacements']=sum(a['deidentified_annotation_copy'] is not None for a in ars)
  r['publication_hold']=r['privacy']['suspected_direct_identifiers'] or any(a['unreviewed_annotation_text_types'] for a in ars)
  groups[r['full_signal_qc']['canonical_signal_sha256']].append(rid)
  matches=[]
  for other in isle:
   oq=other.get('full_signal_qc',{});qc=r['full_signal_qc'];matched=[]
   for c in qc['channels']:
    if any(c.get('digital_samples_sha256')==d.get('digital_samples_sha256') and c.get('samples')==d.get('samples') for d in oq.get('channels',[])):matched.append(c['name'])
   if r['source_edf_sha256']==other.get('source_edf_sha256') or qc['canonical_signal_sha256']==oq.get('canonical_signal_sha256') or matched:
    matches.append({'other_record_id':other.get('record_id',other.get('id')),'file_sha_equal':r['source_edf_sha256']==other.get('source_edf_sha256'),'canonical_signal_equal':qc['canonical_signal_sha256']==oq.get('canonical_signal_sha256'),'exact_full_channel_matches':matched})
  r['isleeps_comparison']={'completed_records_compared':len(isle),'matches':matches,'no_match_proves_independence':False,'limitation':'Exact full-file/full-channel hashes do not detect cropped, filtered, reordered or resampled overlaps.'};cross.append({'record_id':rid,**r['isleeps_comparison']})
 jl(B/'catalog/records_PSG_IPA.jsonl',list(records.values()));jl(B/'catalog/scorings_PSG_IPA.jsonl',annrows);jl(B/'qc/PSG_IPA_isleeps_comparison.jsonl',cross)
 s={'dataset_id':'PSG_IPA','source_url':'https://physionet.org/content/psg-ipa/1.0.0/','license':'CC-BY-4.0','expected_files':1026,'completed_files':len(checks),'all_expected_files_complete':complete,
    'downloaded_bytes_checked':sum(x['size_bytes'] for x in checks.values()),'source_reported_psg_recordings':20,'decoded_signal_files':len(records),'unique_canonical_signal_fingerprints':len(groups),'within_dataset_exact_signal_duplicate_groups':[v for v in groups.values() if len(v)>1],
    'task_record_counts':dict(Counter(r['task'] for r in records.values())),'scorers':12,'scorers_are_not_patients':True,
    'annotation_edf_txt_pairs_checked':len(annrows),'annotation_setting_counts':dict(Counter(a['setting'] for a in annrows)),
    'annotation_pairs_differ':sum(not a['edf_text_annotation_multisets_equal'] for a in annrows),'csv_numeric_onset_rounding_rows':sum(a['csv_numeric_onset_rounding_rows'] for a in annrows),'csv_numeric_onset_max_rounding_seconds':max((a['csv_numeric_onset_max_rounding_seconds'] for a in annrows),default=0.),
    'annotation_pairs_differ_beyond_export_precision':sum(not a['edf_text_match_within_csv_millisecond_precision'] for a in annrows),
    'csv_date_time_vs_edf_clock_disagreements':sum(a['edf_vs_csv_clock_disagreement'] for a in annrows),'annotation_deidentified_copies':sum(a['deidentified_annotation_copy'] is not None for a in annrows),
    'annotation_headers_not_matching_psg':sum(not a['annotation_header_matches_psg_clock'] for a in annrows),'annotation_intervals_outside_signal':sum(a['annotation_intervals_outside_psg'] for a in annrows),
    'official_sha256_checked':sum(x['official_sha256_listed'] for x in checks.values()),'official_sha256_mismatches':[x['file_name'] for x in checks.values() if x['official_sha256_match'] is False],
    'privacy_hold_records':[r['record_id'] for r in records.values() if r['publication_hold']],'joint_signal_and_reference_candidate_records':[r['record_id'] for r in records.values() if r['joint_signal_and_reference_candidate']],
    'current_joint_ahi_training_ready':False,'automatic_is_gold_standard':False,'isleeps_completed_records_compared':len(isle),'isleeps_matches':[x for x in cross if x['matches']],
    'limitations':['Context hypnograms/events are prefilled and must not be counted as 12 independent expert rescoring votes','Algorithm-prefill and human-assisted labels remain separate from manual labels','Native event/TST index is not yet validated against current AHI3A label protocol','Exact hash nonmatches cannot exclude cropped/source-patient overlap with iSLEEPS or HMC','SN numbering restarts per task; 500 scoring sets are 20 recordings, not 500 patients']}
 jw(B/'qc/PSG_IPA_summary.json',s)
 jl(B/'catalog/PSG_IPA_deidentification_map.jsonl',[a['deidentified_annotation_copy'] for a in annrows if a['deidentified_annotation_copy'] is not None])

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--watch',action='store_true');run(p.parse_args().watch)
