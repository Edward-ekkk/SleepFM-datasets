"""Fully decode pediatric9 EDF payloads and parse only approved relative XDF fields.

Malformed calibration is recorded, never silently repaired. DefaultScorerID selects
one existing label layer; additional scorers are not additional patients.
"""
from pathlib import Path
import collections, datetime as dt, hashlib, json, re
import xml.etree.ElementTree as ET
import numpy as np
import mne
from qc_small_pediatric import BASE,dump,jsonl,hashes,header_privacy

def header(path):
 with path.open('rb') as f:h=f.read(256);n=int(h[252:256]);hb=int(h[184:192]);s=f.read(hb-256)
 assert h[:8].strip()==b'0';cursor=0
 def field(w,conv=str):
  nonlocal cursor
  v=[conv(s[cursor+i*w:cursor+(i+1)*w].decode('latin1').strip()) for i in range(n)];cursor+=n*w;return v
 labels=field(16);field(80);units=field(8);pmin=field(8,float);pmax=field(8,float);dmin=field(8,int);dmax=field(8,int);field(80);counts=field(8,int)
 record_s=float(h[244:252]);nr=int(h[236:244]);assert path.stat().st_size==hb+2*nr*sum(counts)
 assert b'EDF+D' not in h[192:236]
 origin=dt.datetime.strptime(h[168:184].decode(),'%d.%m.%y%H.%M.%S')
 return dict(labels=labels,units=units,pmin=pmin,pmax=pmax,dmin=dmin,dmax=dmax,counts=counts,records=nr,record_s=record_s,header_bytes=hb,origin=origin)

def decode(path):
 h=header(path);data=np.memmap(path,dtype='<i2',mode='r',offset=h['header_bytes'],shape=(h['records'],sum(h['counts'])))
 independent=mne.io.read_raw_edf(path,preload=False,verbose='error');offset=0;channels=[];fingerprint=hashlib.sha256()
 for i,label in enumerate(h['labels']):
  raw=np.asarray(data[:,offset:offset+h['counts'][i]]).reshape(-1);offset+=h['counts'][i]
  if label=='EDF Annotations':continue
  fs=h['counts'][i]/h['record_s'];pmin=h['pmin'][i];pmax=h['pmax'][i];dmin=h['dmin'][i];dmax=h['dmax'][i];valid=pmin<pmax and dmin<dmax
  digest=hashlib.sha256(raw.astype('<i4').tobytes()).hexdigest();constant=bool(raw.min()==raw.max())
  row={'index':i,'name':label,'unit':h['units'][i],'sampling_hz':fs,'samples':len(raw),'duration_seconds':len(raw)/fs,
   'digital_samples_sha256':digest,'physical_min':pmin,'physical_max':pmax,'digital_min':dmin,'digital_max':dmax,
   'digital_observed_min':int(raw.min()),'digital_observed_max':int(raw.max()),'calibration_valid':valid,'all_constant':constant,
   'consecutive_equal_fraction':float(np.mean(np.diff(raw)==0)),'digital_saturation_fraction':float(np.mean((raw==dmin)|(raw==dmax)))}
  if valid:
   x=(raw.astype(np.float64)-dmin)*(pmax-pmin)/(dmax-dmin)+pmin
   row.update(finite_fraction=float(np.isfinite(x).mean()),minimum=float(x.min()),maximum=float(x.max()),mean=float(x.mean()),std=float(x.std()))
   if 'sao2' in label.lower() or 'spo2' in label.lower():row.update(spo2_outside_0_100_fraction=float(np.mean((x<0)|(x>100))),spo2_zero_fraction=float(np.mean(np.abs(x)<(pmax-pmin)/(dmax-dmin)/2)),calibration_percent_range_suspicious=bool(pmax<50 or pmin>50))
   if fs==independent.info['sfreq']:
    factor={'uv':1e-6,'mv':1e-3,'v':1}.get(h['units'][i].lower(),1.);errors=[]
    for start in [0,len(raw)//2,len(raw)-10]:
     expected=independent.get_data(picks=[label],start=start,stop=start+10)[0]
     errors.append(float(np.max(np.abs(expected-x[start:start+10]*factor))))
    row['mne_crosscheck_max_abs_error_SI']=max(errors);assert np.allclose(max(errors),0,atol=1e-8)
  else:row.update(finite_fraction=None,minimum=None,maximum=None,mean=None,std=None,calibration_issue='physical_min_equals_max; physical signal undefined, source digital samples remain intact')
  fingerprint.update(json.dumps({k:row[k] for k in ['name','unit','sampling_hz','samples','physical_min','physical_max','digital_min','digital_max','digital_samples_sha256']},sort_keys=True).encode());channels.append(row)
 return {'decoder':'native_EDF16_full_payload_with_MNE_valid_channel_crosscheck','full_signal_payload_decoded':True,'file_duration_seconds':h['records']*h['record_s'],'channels':channels,'canonical_signal_sha256':fingerprint.hexdigest(),'constant_channels':[c['name'] for c in channels if c['all_constant']],'invalid_calibration_channels':[c['name'] for c in channels if not c['calibration_valid']],'all_channels_duration_match':len({c['duration_seconds'] for c in channels})==1},h

def xml_labels(path,rid,h,duration):
 raw=path.read_bytes();assert b'<!DOCTYPE' not in raw.upper() and b'<!ENTITY' not in raw.upper()
 root=ET.fromstring(raw)
 for e in root.iter():e.tag=e.tag.rsplit('}',1)[-1]
 session=root.findall('.//Session');assert len(session)>=1
 matched=[(i,se) for i,se in enumerate(session) if 0<=(dt.datetime.fromisoformat(se.findtext('StartTime')).replace(tzinfo=None)-h['origin']).total_seconds()<1]
 assert len(matched)==1,'Cannot unambiguously match EDF to XDF session start'
 selected_session_index,selected_session=matched[0]
 origin=dt.datetime.fromisoformat(selected_session.findtext('StartTime')).replace(tzinfo=None)
 delta=(origin-h['origin']).total_seconds();epoch=float(root.findtext('EpochLength'))
 default=root.findtext('DefaultScorerID');scorers=root.findall('.//Scorer');matches=[i for i,s in enumerate(scorers) if s.findtext('ScorerID')==default];assert len(matches)==1
 s=scorers[matches[0]];stage_rows=[];event_rows=[]
 mapping={'W':0,'1':1,'2':2,'3':3,'4':3,'R':4}
 for e in s.findall('./SleepStages/SleepStage'):
  number=int(e.findtext('EpochNumber'));label=e.findtext('Stage') or '';infant=e.findtext('InfStage') or ''
  assert label in ('','W','1','2','3','4','R','M','?','A','I','Q'),'review new stage enum'
  a=(number-1)*epoch;b=a+epoch
  stage_rows.append({'dataset_id':'pediatric_psg9','record_id':rid,'epoch_number':number,'onset_seconds':a,'duration_seconds':epoch,'native_stage':label,'native_infant_stage':infant,'stage5':mapping.get(label,-1),'fully_inside_signal':bool(0<=a<b<=duration)})
 for tag in ['Apnea','Hypopnea','RERA','Desaturation','Microarousal','Snore','FlowLimitation','LegMovement']:
  for number,e in enumerate(s.findall('.//'+tag),1):
   t=e.findtext('Time');length=float(e.findtext('Duration') or 0);onset=(dt.datetime.fromisoformat(t).replace(tzinfo=None)-origin).total_seconds()
   cls=e.findtext('Class') or '';assert not cls or re.fullmatch('[A-Za-z _-]+',cls)
   event_rows.append({'dataset_id':'pediatric_psg9','record_id':rid,'event_id':f'{rid}:{tag}:{number}','native_type':tag,'native_class':cls,'manual':e.findtext('Manual')=='true','onset_seconds':onset,'duration_seconds':length,'end_seconds':onset+length,'is_apnea_hypopnea':tag in ['Apnea','Hypopnea'],'fully_inside_signal':bool(0<=onset<=onset+length<=duration)})
 profile=[]
 for i,sc in enumerate(scorers):
  profile.append({'anonymous_scorer_index':i,'selected_by_default_scorer_id':i==matches[0],'stage_counts':dict(collections.Counter(e.findtext('Stage') or 'EMPTY_STANDARD_FIELD' for e in sc.findall('./SleepStages/SleepStage'))),'infant_stage_counts':dict(collections.Counter(e.findtext('InfStage') or 'EMPTY_INFANT_FIELD' for e in sc.findall('./SleepStages/SleepStage'))),'apnea_count':len(sc.findall('./Apneas/Apnea')),'hypopnea_count':len(sc.findall('./Hypopneas/Hypopnea'))})
 sync=[]
 for e in root.findall('.//SyncMarker'):
  t=(dt.datetime.fromisoformat(e.findtext('Time')).replace(tzinfo=None)-origin).total_seconds()
  if 0<=t<=duration:sync.append({'relative_time_seconds':t,'sync_delta_seconds':float(e.findtext('SyncDelta'))})
 patient=root.find('PatientInformation');sensitive=['FirstName','MiddleName','LastName','ID','BirthDate','DOB','Street','HomePhone','CellPhone','Email']
 privacy={tag:{'nonempty':bool((patient.findtext(tag) or '').strip()),'sha256':hashlib.sha256((patient.findtext(tag) or '').encode()).hexdigest()} for tag in sensitive}
 montages=[]
 for c in root.findall('.//Montage/Channels/Channel'):
  if c.findtext('Label')=='SAO2':
   m={k:c.findtext(k) for k in ['G1','G2','Label','Type','PhysRangeMin','PhysRangeMax','GridRangeMin','GridRangeMax','GridUnit']}
   if m not in montages:montages.append(m)
 assert len(montages)==1 and [montages[0][k] for k in ['PhysRangeMin','PhysRangeMax','GridRangeMin','GridRangeMax','GridUnit']]==['0','1','0','100','%']
 audit={'source_format':'OpenXDF XML, not LabStreamingLayer XDF','scorer_profiles':profile,'selected_scorer_index':matches[0],'selection_rule':'exact DefaultScorerID match; no automatic scorer combination','epoch_seconds':epoch,'epoch_numbering':'1-based','epoch_indices_unique':len({x['epoch_number'] for x in stage_rows})==len(stage_rows),'session_count':len(session),'selected_session_index':selected_session_index,'selected_session_rule':'unique XDF session whose start is within [0,1) seconds after truncated EDF start','missing_source_sessions':len(session)-1,'session_continuity_flag':root.findtext('SessionContinuity'),'xdf_start_minus_edf_header_seconds':delta,'sync_markers':sync,'time_alignment_status':'relative to XDF Session/StartTime; EDF header omits subsecond start; explicit residual sync deltas preserved, not silently time warped','spo2_montage_evidence':montages[0],'spo2_export_physical_to_percent_factor':100.0,'source_identity_field_audit':privacy,'xdf_raw_publication_allowed':False,'absolute_times_and_identity_values_exported':False}
 assert audit['epoch_indices_unique'];stage_rows.sort(key=lambda x:x['epoch_number'])
 return audit,stage_rows,event_rows

def main():
 base=BASE/'raw/pediatric_psg9/extracted';rows=[];events=[];stages=[];details=BASE/'qc/pediatric_psg9_details';details.mkdir(parents=True,exist_ok=True)
 paths=sorted(base.rglob('*.edf'));assert len(paths)==9
 for path in paths:
  rid='pediatric'+re.search(r'(\d+)',path.parent.name).group(1).zfill(3);xdf=list(path.parent.glob('*.xdf'));assert len(xdf)==1
  cache=details/(rid+'.json')
  if cache.exists():q=json.loads(cache.read_text())['signal_qc'];h=header(path)
  else:q,h=decode(path)
  audit,s,e=xml_labels(xdf[0],rid,h,q['file_duration_seconds']);ch={c['name']:c for c in q['channels']}
  mapping={'Flow':'Thermistor','Thor':'Chest','Abdo':'Abdomen','SpO2':'SAO2'};missing=[k for k,v in mapping.items() if v not in ch];constant=[k for k,v in mapping.items() if v in ch and ch[v]['all_constant']]
  r={'dataset_id':'pediatric_psg9','record_id':rid,'subject_group_id':rid,'source_url':'https://zenodo.org/records/23222498','license':'CC BY 4.0','source_edf_relative_path':str(path.relative_to(BASE)).replace('\\','/'),'source_xdf_relative_path':str(xdf[0].relative_to(BASE)).replace('\\','/'),'source_edf':hashes(path),'source_xdf':hashes(xdf[0]),'privacy_review':header_privacy(path),'signal_qc':q,'label_qc':audit,'label_counts':dict(collections.Counter(x['native_type'] for x in e)),'selected_stage_counts':dict(collections.Counter(x['native_stage'] or 'EMPTY_STANDARD_FIELD' for x in s)),'selected_infant_stage_counts':dict(collections.Counter(x['native_infant_stage'] or 'EMPTY_INFANT_FIELD' for x in s)),'out_of_signal_event_count':sum(not x['fully_inside_signal'] for x in e),'partial_or_out_of_signal_stage_count':sum(not x['fully_inside_signal'] for x in s),'four_channel_mapping':mapping,'missing_required_channels':missing,'constant_required_channels':constant,'joint_adult_task_ready':False,'pediatric_joint_ready':False,'hold_reasons':['XDF SyncDelta is acquisition clock drift per OpenXDF1.5 p25; whether EDF export already corrects it is unconfirmed. Preserve up to0.502s residual clock evidence.','InfStage is a source-specific infant code system; retain raw codes without forcing adult N1/N2/REM equivalence.','Separate pediatric label protocol; do not use adult AHI severity thresholds.'],'calibration_resolution':'SAO2 EDF physical values are fractions: every XDF montage explicitly maps physical0..1 to grid0..100 percent; multiply100. Source unit text alone is misleading.','available_scope':'full native digital signals and default-scorer labels; stage epochs can use native standard/infant protocols separately, precise respiratory alignment retains documented subsecond uncertainty','_events':e,'_stages':s}
  dump(cache,r);events.extend(e);stages.extend(s);rows.append({k:v for k,v in r.items() if not k.startswith('_')});print(json.dumps({'record_id':rid,'hours':q['file_duration_seconds']/3600,'channels':len(ch),'stage_counts':r['selected_stage_counts'],'events':r['label_counts'],'alignment_offset':audit['xdf_start_minus_edf_header_seconds'],'bad_calibration':q['invalid_calibration_channels'],'SAO2':{k:ch.get('SAO2',{}).get(k) for k in ['minimum','maximum','mean','physical_min','physical_max','all_constant']}}),flush=True)
 jsonl(BASE/'catalog/records_pediatric_psg9.jsonl',rows);jsonl(BASE/'catalog/events_pediatric_psg9.jsonl',events);jsonl(BASE/'catalog/stages_pediatric_psg9.jsonl',stages)
 summary={'dataset_id':'pediatric_psg9','records':len(rows),'people_reported':9,'edf_files_full_payload_decoded':len(rows),'xdf_files_full_xml_parsed':len(rows),'hours':sum(r['signal_qc']['file_duration_seconds'] for r in rows)/3600,'unique_canonical_signal_count':len({r['signal_qc']['canonical_signal_sha256'] for r in rows}),'label_counts':dict(collections.Counter(e['native_type'] for e in events)),'standard_stage_counts':dict(collections.Counter(e['native_stage'] or 'EMPTY_STANDARD_FIELD' for e in stages)),'infant_stage_counts':dict(collections.Counter(e['native_infant_stage'] or 'EMPTY_INFANT_FIELD' for e in stages)),'records_with_standard_stage_labels':sum(any(x['record_id']==r['record_id'] and x['native_stage'] for x in stages) for r in rows),'records_with_infant_stage_labels':sum(any(x['record_id']==r['record_id'] and x['native_infant_stage'] for x in stages) for r in rows),'out_of_signal_event_count':sum(not e['fully_inside_signal'] for e in events),'partial_or_out_of_signal_stage_count':sum(not e['fully_inside_signal'] for e in stages),'joint_adult_ready':0,'pediatric_joint_ready':0,'status':'all9 payloads and native labels checked; percent calibration resolved from XDF, respiratory subsecond clock uncertainty remains explicit','privacy_policy':'Raw EDF/XDF stay local. Only field names/nonempty/hash audit and relative labels exported; source staff/patient fields omitted.','native_protocol':'Polysmith default-scorer standard and infant stages retained separately; an empty standard field can coexist with a valid infant stage; never converted into adult AHI classes','source_url':'https://zenodo.org/records/23222498','format_evidence_url':'https://www.openxdf.org/specs/OpenXDF_Specification_1.5.pdf'}
 dump(BASE/'qc/pediatric_psg9_summary.json',summary);print(json.dumps(summary),flush=True)

if __name__=='__main__':main()
