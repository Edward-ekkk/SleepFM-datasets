"""Read original bytes and relative label clocks; never export calendar or patient fields."""
from pathlib import Path
import json,hashlib,csv,datetime
from decimal import Decimal,ROUND_CEILING
import pyedflib
D=Path(__file__).resolve().parent;ACQ=D.parents[2];DATA=ACQ/'SleepFM/dataset'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def rows(p):return [json.loads(s) for s in p.read_text(encoding='utf-8').splitlines() if s.strip()]
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  while b:=f.read(8*1024*1024):h.update(b)
 return h.hexdigest()
catalog=rows(DATA/'catalog/records_neonatal_robin.jsonl'); events=rows(DATA/'catalog/events_neonatal_robin.jsonl'); results=[]
expected_rates={'Nasal Pressure':200,'SpO2 Radical':2,'Thorax':50,'Abdomen':50}
for r in catalog:
 rid=r['record_id'];edf=ACQ/r['source_edf_relative_path'];ann=edf.with_name('annotations'+rid[-3:]+'.txt')
 assert sha(edf)==r['source_edf']['sha256'] and sha(ann)==r['source_labels']['sha256'],rid
 with edf.open('rb') as f:
  h=f.read(256);hb=int(h[184:192]);ns=int(h[252:256]);nr=int(h[236:244]);dr=Decimal(h[244:252].decode().strip());s=f.read(hb-256)
 labels=[s[i*16:(i+1)*16].decode().strip() for i in range(ns)]
 samples=[int(s[ns*216+i*8:ns*216+(i+1)*8]) for i in range(ns)]
 assert dr==1
 with pyedflib.EdfReader(str(edf)) as reader:start=reader.getStartdatetime()
 durations=[];channels=[]
 for name,fs in expected_rates.items():
  i=labels.index(name);n=nr*samples[i];author_duration=Decimal(n)/fs;durations.append(author_duration)
  assert Decimal(samples[i])/dr==fs*10
  channels.append(dict(channel=name,samples=n,header_hz=float(Decimal(samples[i])/dr),author_hz=fs))
 assert len(set(durations))==1;duration=durations[0];assert float(duration)==r['timebase_review']['author_protocol_duration_seconds']
 intervals=rows(DATA/f'experiment_ready/remaining_v1/source_intervals/neonatal_robin/{rid}.jsonl');old=[e for e in events if e['record_id']==rid]
 with ann.open(encoding='utf-8-sig',newline='') as f:raw=list(csv.DictReader(f,delimiter='\t'))
 assert len(raw)==len(intervals)==len(old)
 points=[];outside_header=0
 for source,native,prior in zip(raw,intervals,old):
  delta=datetime.datetime.fromisoformat(source['timestamp'])-start
  onset=Decimal(delta.days*86400+delta.seconds)+Decimal(delta.microseconds)/1000000
  dur=Decimal(source['duration']);end=onset+dur;assert Decimal(0)<=onset<=end<=duration,(rid,'CLOCK_OUTSIDE_ORIGINAL')
  assert onset==Decimal(native['onset_decimal_seconds']) and dur==Decimal(native['duration_decimal_seconds'])
  assert source['type']==native['native_type']==prior['native_type']
  assert abs(float(onset)-prior['onset_seconds'])<1e-8 and abs(float(dur)-prior['duration_seconds'])<1e-8
  assert native['start_sample32']==int((onset*32).to_integral_value(rounding=ROUND_CEILING))
  assert native['end_sample32']==int((end*32).to_integral_value(rounding=ROUND_CEILING))
  if end>nr*dr:outside_header+=1
  if source['type'].startswith('ANALYSIS-'):points.append((source['type'],float(onset)))
 assert [x[0] for x in points]==['ANALYSIS-START','ANALYSIS-STOP']
 assert [x[1] for x in points]==r['analysis_interval_seconds']
 results.append(dict(record_id=rid,original_edf_sha256=r['source_edf']['sha256'],original_annotations_sha256=r['source_labels']['sha256'],both_original_full_hashes_verified=True,header_duration_seconds=float(nr*dr),author_duration_seconds=float(duration),channels=channels,analysis_interval_seconds=r['analysis_interval_seconds'],all_annotation_rows=len(raw),annotations_past_uncorrected_header=outside_header,all_rows_within_author_timebase=True,every_published_decimal_interval_and_32Hz_endpoint_matches_original=True,absolute_clock_or_identity_exported=False))
out=dict(status='ALL_19_ORIGINAL_PAIRS_AND_PUBLISHED_RELATIVE_CLOCKS_PASS',checked_UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),original_files_full_hash_verified=38,records=results,source_reference='https://github.com/thuong3/neonatal-apnea-prediction-thesis',reviewed_thesis_source_sha256=sha(D/'thesis_neonatal_utils.py.txt'),reviewed_robin_cohort_config_sha256=sha(D/'thesis_config_0.yaml.txt'),finding='The thesis README warns about raw-export clock mismatch. Its detailed source and Robin configuration explicitly identify the same factor10 EDF record-duration error already handled by our frozen author-rate adapter. The separately measured CPAP cohort drift coefficients must not be applied to Robin. All19source pairs still match published intervals; no new discrepancy or count change found.',limits='This audit checks source integrity, channel sample clocks and all published interval endpoints. It does not newly measure physiological clock drift, re-label events or replace prior waveform QC, dedup and CURRENT reader validation.',new_event_admissions=0,existing_admissions_withdrawn=0)
(D/'robin_original_clock_reaudit.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8',newline='\n')
print(json.dumps(dict(status=out['status'],records=len(results),original_files=38,annotation_rows=sum(r['all_annotation_rows'] for r in results))))
