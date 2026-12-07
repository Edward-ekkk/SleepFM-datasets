"""Pilot gates and full native checks for two open respiratory sensor sources."""
import argparse,collections,hashlib,json,zipfile,re
import numpy as np
from lig_native_reader import read_lig_signal
from three_belt_native_reader import read_three_belt
from stage_two_tier_payloads import REPO,dump,sha

CACHE=REPO/'private_cache/two_tier_round004';OUT=REPO/'dataset/catalog/two_tier/round004'

def lig(pilot=False):
    root=CACHE/'18451416';names=['signal_01.csv','signal_45.csv','signal_89.csv'] if pilot else sorted(p.name for p in root.glob('signal_*.csv'))
    records=[];hashes=collections.defaultdict(list)
    for name in names:
        r=read_lig_signal(root,name);v=r['values'];h=sha(root/name)
        row={'file':name,'samples':len(v),'finite_fraction':float(np.isfinite(v).mean()),'range':[float(np.nanmin(v)),float(np.nanmax(v))],'sha256':h,'numeric_sha256':hashlib.sha256(v.astype('<f8').tobytes()).hexdigest(),'reference_spo2_scalar_percent':r['reference_spo2_scalar_percent'],'verified_duration_seconds':None,'sampling_hz':None,'event_supervision_windows':0}
        records.append(row);hashes[h].append(row)
    result={'status':'PILOT_PARTIAL_SENSOR_USE' if pilot else 'ALL_RELEASED_CSV_PARSED_PARTIAL_ONLY','records':records,'exact_duplicate_groups':[{'files':[r['file'] for r in group],'scalar_spo2_values':[r['reference_spo2_scalar_percent'] for r in group],'scalar_reference_conflict':len({r['reference_spo2_scalar_percent'] for r in group})>1} for group in hashes.values() if len(group)>1],'clock_status':'No explicit timestamp or sampling rate; publisher 20-30 s description is not an exact clock','participant_independence':'No participant map in release; record count is not person count','full_training_dedup_completed':False,'strict_training_nights_added':0,'expand_for_partial_use':pilot and len(records)==3 and all(r['finite_fraction']==1 for r in records)}
    dump(OUT/('LIG_pilot_gate.json' if pilot else 'LIG_full_native_audit.json'),result)
    print(json.dumps({'LIG_records':len(records),'pilot':pilot,'duplicates':result['exact_duplicate_groups']}),flush=True)

def belts(pilot=False):
    p=CACHE/'22101287/Dataset updated.zip';manifest=json.loads((OUT/'22101287_source_manifest.json').read_text('utf8'));assert hashlib.md5(p.read_bytes()).hexdigest()==manifest['files'][0]['checksum'].removeprefix('md5:')
    with zipfile.ZipFile(p) as z:
        assert z.testzip() is None
        members=sorted(n for n in z.namelist() if '/Raw Data/' in n and n.endswith('.xlsx') and not n.startswith('__MACOSX'))
        selected=[members[0],members[len(members)//2],members[-1]] if pilot else members
        records=[];errors=[];hashes=collections.defaultdict(list);signal_hashes=collections.defaultdict(list)
        for name in selected:
            try:r=read_three_belt(p,name)
            except Exception as e:
                errors.append({'member':name,'error':str(e)});print(json.dumps(errors[-1]),flush=True);continue
            v=r['signals'];h=hashlib.sha256(z.read(name)).hexdigest();vh=hashlib.sha256(v.astype('<f8').tobytes()).hexdigest();hashes[h].append(name);signal_hashes[vh].append(name)
            changes=[0]+[i for i in range(1,len(v)) if r['task_labels'][i]!=r['task_labels'][i-1]]+[len(v)]
            segments=[{'label':r['task_labels'][a],'array_row_start':a,'array_row_end_exclusive':b,'nominal_start_seconds':float(r['nominal_seconds_from_sheet_rows'][a]),'nominal_duration_seconds':(b-a)/10} for a,b in zip(changes[:-1],changes[1:])]
            row={'member':name,'file_sha256':h,'all_three_signals_sha256':vh,'participant_ids':sorted(set(r['participant_ids']),key=str),'group_labels':sorted(set(r['group_labels']),key=str),'signal_rows':len(v),'nominal_span_seconds':len(v)/10,'measured_clock_available':False,'nonconsecutive_sheet_row_boundaries':int(np.sum(np.diff(r['source_sheet_rows'])!=1)),'signals':[{'label':label,'finite_fraction':float(np.isfinite(v[:,i]).mean()),'minimum':float(np.nanmin(v[:,i])),'maximum':float(np.nanmax(v[:,i])),'adjacent_equal_fraction':float(np.mean(np.diff(v[:,i])==0))} for i,label in enumerate(r['columns'])],'task_segments':segments,'event_supervision_windows':0,'timebase_training_ready':False}
            records.append(row)
            row['original_column_headers']=r['original_column_headers']
            annotate_belt_identity(row)
            if len(records)%10==0:
                print(json.dumps({'three_belt_parsed':len(records),'of':len(selected)}),flush=True)
                dump(OUT/'THREE_BELT_running_checkpoint.json',{'status':'RUNNING','records':records,'errors':errors})
    result={'status':'PILOT_THREE_BELT_ROWS_PARSED' if pilot else 'ALL_RAW_WORKBOOKS_PARSED_PARTIAL_ONLY','source_record':'22101287','publisher_license':'CC-BY-4.0','full_zip_MD5_CRC_pass':True,'raw_workbooks_in_zip':len(members),'parsed_records':len(records),'records':records,'workbook_duplicate_groups':[v for v in hashes.values() if len(v)>1],'all_three_signal_exact_duplicate_groups':[v for v in signal_hashes.values() if len(v)>1],'full_training_dedup_completed':False,'strict_training_nights_added':0,'measured_clock_available':False,'nominal_rate_hz_source':'Original Documentation/README.txt reports 10 Hz. Worksheets have no timestamp column.','spirometry_reference_waveforms_verified':False,'publisher_scripts_executed':False}
    result['errors']=errors
    if errors:result['status']='PARTIAL_PARSE_ERRORS_HOLD_AFFECTED_RECORDS'
    dump(OUT/('THREE_BELT_pilot_gate.json' if pilot else 'THREE_BELT_full_native_audit.json'),result)
    if not pilot:dump(OUT/'THREE_BELT_running_checkpoint.json',{'status':'COMPLETE','parsed_records':len(records),'errors':errors,'final_evidence':'THREE_BELT_full_native_audit.json'})
    print(json.dumps({'three_belt_parsed':len(records),'pilot':pilot,'file_duplicates':result['workbook_duplicate_groups']}),flush=True)

def annotate_belt_identity(row):
    m=re.search(r'/(A|P)_P_(\d+)\.xlsx$',row['member']);expected=m[1]+'P'+m[2]
    ids=row['participant_ids'];count=row.get('participant_id_distinct_count',len(ids))
    row['participant_id_distinct_count']=count
    row['participant_id_matches_filename']=count==1 and ids==[expected]
    row['participant_id_examples_truncated']=count>10
    row['participant_ids']=ids[:10]
    row['expected_group_from_directory']='0' if m[1]=='A' else '1'
    row['source_group_label_matches_directory']=row['group_labels']==[row['expected_group_from_directory']]
    row['identity_or_group_issue_hold']=not row['participant_id_matches_filename'] or not row['source_group_label_matches_directory']
    row['task_label_whitespace_variants']={s['label']:s['label'].strip() for s in row['task_segments'] if s['label'] and s['label']!=s['label'].strip()}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--pilot',action='store_true');p.add_argument('--source',choices=['lig','belts','both'],default='both');a=p.parse_args()
    if a.source in ['lig','both']:lig(a.pilot)
    if a.source in ['belts','both']:belts(a.pilot)
