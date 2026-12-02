"""Decode every local MIT-BIH PSG / UCDDB waveform and audit paired labels.

No source file is edited. Outputs are evidence, not trained-model admissions.
Run with scripts/wfdb_env/Scripts/python.exe; local dependencies only.
"""
import argparse, collections, datetime, hashlib, json, pathlib, re, sys, warnings
import numpy as np
import pyedflib

ROOT=pathlib.Path(__file__).resolve().parent.parent
SOURCES={
 'MITBIH_PSG':'https://physionet.org/content/slpdb/1.0.0/',
 'UCDDB':'https://physionet.org/content/ucddb/1.0.0/',
}

def dump(path, value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')

def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(8*1024**2),b''):h.update(b)
    return h.hexdigest()

def file_audit(folder):
    expected={}
    for s in (folder/'SHA256SUMS.txt').read_text().splitlines():
        if s.strip():
            digest,name=s.split(maxsplit=1);expected[name.lstrip('*')]=digest
    results=[]
    for name,digest in expected.items():
        p=folder/name
        actual=sha(p) if p.is_file() else None
        results.append(dict(path=name,size_bytes=p.stat().st_size if p.is_file() else None,
                            sha256=actual,expected_sha256=digest,match=actual==digest))
    return results

def runs_equal(x):
    """Exact equal-value runs; low-rate SpO2 plateaus and apnea are not auto-artifact."""
    cuts=np.flatnonzero(x[1:]!=x[:-1])+1
    starts=np.concatenate(([0],cuts));lengths=np.diff(np.concatenate((starts,[len(x)])))
    return starts,lengths

def stats(x,fs,digital=None,digital_min=None,digital_max=None):
    finite=np.isfinite(x); z=x[finite]
    starts,lengths=runs_equal(x)
    long=lengths>=max(2,int(np.ceil(10*fs)))
    ans={'samples':len(x),'sampling_hz':float(fs),'duration_seconds':len(x)/float(fs),
         'nonfinite_samples':int((~finite).sum()),'finite_fraction':float(finite.mean()),
         'min':float(z.min()) if len(z) else None,'max':float(z.max()) if len(z) else None,
         'mean':float(z.mean()) if len(z) else None,'std':float(z.std()) if len(z) else None,
         'zero_samples':int(np.sum(x==0)),'longest_exact_constant_seconds':float(lengths.max()/fs),
         'constant_run_ge10s_count':int(long.sum()),'constant_run_ge10s_seconds':float(lengths[long].sum()/fs),
         'constant_run_ge10s_examples':[{'onset_seconds':int(a)/fs,'duration_seconds':int(n)/fs,'value':float(x[a]) if np.isfinite(x[a]) else None} for a,n in zip(starts[long][:10],lengths[long][:10])],
         'constant_runs_are_diagnostic_not_automatic_exclusion':True,
         'physical_array_sha256':hashlib.sha256(np.asarray(x,dtype='<f8').tobytes()).hexdigest()}
    if digital is not None:
        ans.update(digital_min_observed=int(digital.min()),digital_max_observed=int(digital.max()),
                   digital_low_rail_samples=int(np.sum(digital==digital_min)),digital_high_rail_samples=int(np.sum(digital==digital_max)))
    return ans

def known_stage_intervals(samples, notes, fs, duration):
    mapping={'W':0,'R':4,'1':1,'2':2,'3':3,'4':3}
    result=[]
    for sample,note in zip(samples,notes):
        clean=note.replace('\x00','').strip();tokens=clean.split()
        # WFDB's first annotation is sometimes at sample1 rather than sample0.
        onset=float(sample)/fs
        if sample%int(30*fs) in (0,1):onset=float(sample//int(30*fs)*30)
        result.append(dict(onset_seconds=onset,duration_seconds=min(30,max(0,duration-onset)),
                           source_sample=int(sample),raw_note=clean,
                           sleep_stage_5=mapping.get(tokens[0],-1) if tokens else -1,
                           sleep_wake=(0 if tokens[0]=='W' else 1 if tokens[0] in mapping else -1) if tokens else -1,
                           epoch_event_tokens=tokens[1:] if tokens else []))
    return result

def mit():
    import wfdb
    name='MITBIH_PSG';folder=ROOT/'raw'/name
    integrity=file_audit(folder);lookup={r['path']:r for r in integrity}
    dump(ROOT/'qc'/f'{name}_file_integrity.json',integrity)
    records=[];annotations=[]
    for rid in (folder/'RECORDS').read_text().split():
        p=folder/rid
        try:
            h=wfdb.rdheader(str(p));r=wfdb.rdrecord(str(p),physical=False,return_res=16)
            arr=r.d_signal
            channels=[]
            for i,label in enumerate(h.sig_name):
                raw=arr[:,i]
                x=(raw.astype(np.float64)-h.baseline[i])/h.adc_gain[i]
                # Native format212 uses -2048 as WFDB missing sentinel.
                missing=-2048 if str(h.fmt[i])=='212' else -32768
                x[raw==missing]=np.nan
                q=stats(x,h.fs,raw,-2048,2047)
                q.update(index=i,label=label,unit=h.units[i],adc_gain=h.adc_gain[i],baseline=h.baseline[i],
                         header_checksum=h.checksum[i],computed_checksum=int(np.sum(raw,dtype=np.int64))&65535,
                         checksum_matches=(int(np.sum(raw,dtype=np.int64))&65535)==(int(h.checksum[i])&65535))
                channels.append(q);del x
            a=wfdb.rdann(str(p),'st');duration=h.sig_len/h.fs
            ann=known_stage_intervals(a.sample,a.aux_note,h.fs,duration)
            annotations.extend({'dataset_id':name,'record_id':rid,**x} for x in ann)
            stage_counts=collections.Counter(str(x['sleep_stage_5']) for x in ann)
            event_tokens=collections.Counter(t for x in ann for t in x['epoch_event_tokens'])
            person=re.sub(r'[ab]$','',rid) if rid.startswith(('slp01','slp02')) else rid
            available={'Flow':any('nasal' in x for x in h.sig_name),'SpO2':'SO2' in h.sig_name,
                       'Thor':any('chest' in x for x in h.sig_name),
                       'Abdo':any('abdom' in x for x in h.sig_name)}
            outside=[x for x in ann if x['onset_seconds']<0 or x['onset_seconds']>=duration]
            row={'dataset_id':name,'record_id':rid,'person_group_id':person,'source_url':SOURCES[name],
                 'signal_path':str(p.with_suffix('.dat')),'annotation_path':str(p.with_suffix('.st')),
                 'signal_sha256':lookup[rid+'.dat']['sha256'],'file_sha256_matches_official':all(lookup[rid+x]['match'] for x in ['.dat','.hea','.st']),
                 'full_signal_decoded':True,'decoder':'wfdb '+wfdb.__version__,'sampling_hz':h.fs,
                 'duration_seconds':duration,'channel_count':h.n_sig,'channels':channels,
                 'header_demographic_comment_present':bool(h.comments),'native_start_time':str(h.base_time),
                 'annotation_epochs':len(ann),'sleep_stage_5_epoch_counts':dict(stage_counts),
                 'first_scored_second':ann[0]['onset_seconds'] if ann else None,
                 'last_scored_end_second':max(x['onset_seconds']+x['duration_seconds'] for x in ann) if ann else None,
                 'scored_seconds':sum(x['duration_seconds'] for x in ann if x['sleep_stage_5']>=0),
                 'out_of_range_annotations':len(outside),'epoch_event_token_counts':dict(event_tokens),
                 'native_sleep_labels':'R&K W/R/1/2/3/4; 3+4 -> N3; unknown=-1',
                 'event_label_resolution':'event codes attached to 30-second sleep epochs; exact onset/duration not present',
                 'four_channel_availability':available,'current_four_channel_model_eligible':all(available.values()),
                 'current_joint_ahi_training_ready':False,
                 'usability':'modified_channel_staging_or_epoch_respiration_auxiliary',
                 'exclusion_from_current_model_reason':'No record contains all Flow/SpO2/Thor/Abdo. Respiratory codes are epoch-level, not exact event intervals. CPAP/intervention and unknown leading intervals need separate protocol.',
                 'physical_signal_identity_sha256':hashlib.sha256(np.ascontiguousarray(arr).tobytes()).hexdigest()}
            records.append(row);print(name,rid,'decoded',duration,'seconds',flush=True);del arr,r
        except Exception as e:
            records.append({'dataset_id':name,'record_id':rid,'full_signal_decoded':False,'error':repr(e),'current_joint_ahi_training_ready':False})
    write_rows(ROOT/'catalog'/f'records_{name}.jsonl',records)
    write_rows(ROOT/'catalog'/f'annotations_{name}.jsonl',annotations)
    success=[r for r in records if r['full_signal_decoded']]
    groups=collections.defaultdict(list)
    for r in success:groups[r['person_group_id']].append(r['record_id'])
    duplicates=collections.defaultdict(list)
    for r in success:duplicates[r['physical_signal_identity_sha256']].append(r['record_id'])
    summary={'dataset_id':name,'source_url':SOURCES[name],'record_count':len(records),'decoded_record_count':len(success),
      'person_groups':len(groups),'multiple_record_person_groups':{k:v for k,v in groups.items() if len(v)>1},
      'file_integrity_checked':len(integrity),'file_integrity_failures':[r['path'] for r in integrity if not r['match']],
      'total_signal_hours':sum(r['duration_seconds'] for r in success)/3600,
      'current_four_channel_eligible_records':sum(r['current_four_channel_model_eligible'] for r in success),
      'current_joint_ahi_training_ready_records':0,
      'all_signal_checksums_match':all(c['checksum_matches'] for r in success for c in r['channels']),
      'full_decoded_signal_duplicates':[v for v in duplicates.values() if len(v)>1],
      'decision':'仅改通道分期/30秒呼吸辅助；当前四通道联合AHI不可直接用。',
      'required_protocol_changes':['依据每记录实际通道另设输入协议，不能零填冒充缺失胸腹/SpO2','30秒事件码不能改造成精确秒级事件起止','slp01a/b、slp02a/b按同人分区','R&K3/4合N3，缺评分前段保留unknown','CPAP/干预信息与人群局限明确报告'],
      'flat_run_caveat':'精确恒值段只报告，不自动认定坏信号；8-bit/12-bit量化、暂停和SpO2平台本身都可产生恒值。',
      'decoder_version':wfdb.__version__,'raw_files_modified':False}
    dump(ROOT/'qc'/f'{name}_summary.json',summary);print(json.dumps(summary,ensure_ascii=False),flush=True)

def write_rows(path, rows):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(''.join(json.dumps(r,ensure_ascii=False,allow_nan=False)+'\n' for r in rows),encoding='utf-8')

def ucd_events(path,clock,duration):
    events=[];unparsed=[]
    for lineno,line in enumerate(path.read_text().splitlines(),1):
        if not re.match(r'^\d\d:\d\d:\d\d',line):continue
        match=re.match(r'^(\d\d):(\d\d):(\d\d)\s+(APNEA-[OCM]|HYP-[OCM]|POSSIBLE|PB EVENT)\s+(?:(PB|CS)\s+)?(\d+(?:\.\d+)?)',line)
        if not match:unparsed.append({'line':lineno,'raw':line});continue
        hh,mm,ss,kind,pb,dur=match.groups();onset=(int(hh)*3600+int(mm)*60+int(ss)-clock)%86400
        seconds=float(dur);apnea=kind.startswith(('APNEA-','HYP-'))
        events.append({'source_line':lineno,'time_of_day':f'{hh}:{mm}:{ss}','onset_seconds':onset,'duration_seconds':seconds,
                       'event_type':kind,'periodic_breathing_or_cheyne_stokes':pb,
                       'is_apnea_or_hypopnea':apnea,'is_uncertain_or_non_ahi_event':not apnea,
                       'within_signal':onset>=0 and onset+seconds<=duration,'raw_line':line})
    return events,unparsed

def ucd():
    import mne
    name='UCDDB';folder=ROOT/'raw'/name
    integrity=file_audit(folder);lookup={r['path']:r for r in integrity}
    dump(ROOT/'qc'/f'{name}_file_integrity.json',integrity)
    records=[];all_events=[];holter=[]
    stage_map={0:0,1:4,2:1,3:2,4:3,5:3,6:-1,7:-1}
    for p in sorted(folder.glob('*.rec')):
        rid=p.stem
        try:
            f=pyedflib.EdfReader(str(p));headers=f.getSignalHeaders();duration=float(f.file_duration);start=f.getStartdatetime()
            channels=[];digital_hash=hashlib.sha256()
            for i,h in enumerate(headers):
                # Both digital and physical payloads are read over the entire record.
                d=f.readSignal(i,digital=True);x=f.readSignal(i);digital_hash.update(d.astype('<i4').tobytes())
                calc=(d-h['digital_min'])*(h['physical_max']-h['physical_min'])/(h['digital_max']-h['digital_min'])+h['physical_min']
                q=stats(x,h['sample_frequency'],d,h['digital_min'],h['digital_max'])
                q.update(index=i,label=h['label'],unit=h['dimension'],prefilter=h['prefilter'],transducer=h['transducer'],
                         header_physical_min=h['physical_min'],header_physical_max=h['physical_max'],
                         physical_calibration_max_abs_diff=float(np.max(np.abs(calc-x))))
                if h['label'].lower()=='spo2':q.update(spo2_nonpositive_samples=int(np.sum(x<=0)),spo2_above100_samples=int(np.sum(x>100)),spo2_below50_samples=int(np.sum(x<50)))
                channels.append(q)
            f.close()
            labels=np.loadtxt(folder/(rid+'_stage.txt'),dtype=np.int16).reshape(-1)
            unknown=sorted(set(labels.tolist())-set(stage_map))
            mapped=np.array([stage_map.get(int(v),-1) for v in labels],dtype=np.int8)
            ev,bad=ucd_events(folder/(rid+'_respevt.txt'),start.hour*3600+start.minute*60+start.second,duration)
            all_events.extend({'dataset_id':name,'record_id':rid,**e} for e in ev)
            apnea=[e for e in ev if e['is_apnea_or_hypopnea']]
            a_onsets=np.array([e['onset_seconds'] for e in apnea]);order=np.argsort(a_onsets)
            overlap=sum(a_onsets[order[i]]<a_onsets[order[i-1]]+apnea[order[i-1]]['duration_seconds'] for i in range(1,len(order)))
            available={k:next((x['index'] for x in channels if x['label'].lower()==label),None) for k,label in [('Flow','flow'),('SpO2','spo2'),('Thor','ribcage'),('Abdo','abdo')]}
            pair_ok=all(lookup[rid+ext]['match'] for ext in ['.rec','_stage.txt','_respevt.txt'])
            out=sum(not e['within_signal'] for e in ev)
            # Epoch count agreement demonstrates coverage; source start convention remains explicit.
            label_match=len(labels)*30==duration
            row={'dataset_id':name,'record_id':rid,'person_group_id':rid,'source_url':SOURCES[name],
                 'signal_path':str(p),'signal_sha256':lookup[p.name]['sha256'],'file_sha256_matches_official':pair_ok,
                 'full_signal_decoded':True,'decoder':'pyedflib '+pyedflib.__version__,
                 'duration_seconds':duration,'native_start_time':start.time().isoformat(),'date_is_deidentified_not_collection_date':True,
                 'channel_count':len(channels),'channels':channels,'physical_signal_identity_sha256':digital_hash.hexdigest(),
                 'four_channel_mapping':available,'four_channel_native_hz':{k:channels[i]['sampling_hz'] if i is not None else None for k,i in available.items()},
                 'sleep_stage_epoch_seconds':30,'native_stage_counts':dict(collections.Counter(str(int(v)) for v in labels)),
                 'stage_5_epoch_counts':dict(collections.Counter(str(int(v)) for v in mapped)),
                 'sleep_label_seconds':len(labels)*30,'sleep_labels_cover_exact_signal_duration':label_match,
                 'sleep_label_alignment':'stage row i provisionally covers [30i,30(i+1)) from PSG start; complete duration match checked; no separate per-row timestamps in source',
                 'unrecognized_stage_codes':unknown,'native_stage_mapping':{str(k):v for k,v in stage_map.items()},
                 'total_sleep_seconds_from_native_staging':int(np.sum(mapped>0))*30,
                 'respiratory_event_count_all':len(ev),'apnea_hypopnea_count_native':len(apnea),
                 'respiratory_event_type_counts':dict(collections.Counter(e['event_type'] for e in ev)),
                 'events_outside_signal':out,'events_unparsed':bad,'apnea_hypopnea_interval_overlaps':int(overlap),
                 'events_shorter_than10_seconds':sum(e['duration_seconds']<10 for e in apnea),
                 'event_clock_alignment':'time-of-day minus native EDF start time modulo 86400, not time from midnight; no artificial zero-shift',
                 'event_definition':'legacy expert annotations; no claim of exact AHI3A compatibility; POSSIBLE and PB EVENT excluded from apnea/hypopnea positives',
                 'current_four_channel_signal_compatible':all(i is not None for i in available.values()),
                 'raw_pair_parser_pass':bool(pair_ok and not bad and not unknown and all(i is not None for i in available.values())),
                 'current_joint_ahi_training_ready':False,
                 'usability':'four_channel_joint_candidate_requires_native_label_protocol_and_qc_mask_adapter',
                 'remaining_admission':['8Hz四呼吸导显式重采样到32Hz(SpO2 zero-order hold)，不是原生32Hz','逐秒/80秒窗口mask应反映有效范围、饱和和缺失；恒值暂停不能自动删除','旧呼吸事件定义不能直接改名AHI3A；事件/评分时间覆盖需按现有训练规则验证','外部数据新实验清单独立于现有冻结SHHS/MESA/MrOS分区'],
                 'unknown_or_artifact_epochs_preserved':True}
            records.append(row);print(name,rid,'decoded',duration,'seconds','events',len(ev),'outside',out,flush=True)
        except Exception as e:records.append({'dataset_id':name,'record_id':rid,'full_signal_decoded':False,'error':repr(e),'current_joint_ahi_training_ready':False})
        # Holter is a second modality of the same participant, not another patient.
        hp=folder/(rid+'_lifecard.edf')
        try:
            with warnings.catch_warnings(record=True) as captured:
                hf=mne.io.read_raw_edf(str(hp),preload=True,verbose='ERROR');hx=hf.get_data()
            hc=[{'index':i,'label':label,**stats(hx[i],hf.info['sfreq'])} for i,label in enumerate(hf.ch_names)]
            equal=[(i,j) for i in range(len(hc)) for j in range(i+1,len(hc)) if np.array_equal(hx[i],hx[j])]
            holter.append({'dataset_id':name,'record_id':rid+'_lifecard','person_group_id':rid,'full_signal_decoded':True,
                           'signal_sha256':lookup[hp.name]['sha256'],'file_sha256_matches_official':lookup[hp.name]['match'],
                           'decoder':'mne '+mne.__version__,'channels':hc,'identical_channel_pairs':equal,
                           'warnings':[str(w.message) for w in captured],
                           'clock_validated':False,'clock_note':'官方说明Holter真实日期时间不可用；头中占位日期和解析器默认时间不能作为与PSG同步证据。',
                           'current_joint_ahi_training_ready':False})
            del hx,hf
        except Exception as e:holter.append({'dataset_id':name,'record_id':rid+'_lifecard','person_group_id':rid,'full_signal_decoded':False,'error':repr(e)})
    write_rows(ROOT/'catalog'/f'records_{name}.jsonl',records)
    write_rows(ROOT/'catalog'/f'holter_{name}.jsonl',holter)
    write_rows(ROOT/'catalog'/f'events_{name}.jsonl',all_events)
    ok=[r for r in records if r['full_signal_decoded']];dups=collections.defaultdict(list)
    for r in ok:dups[r['physical_signal_identity_sha256']].append(r['record_id'])
    summary={'dataset_id':name,'source_url':SOURCES[name],'record_count':len(records),'decoded_psg_count':len(ok),
      'decoded_holter_count':sum(h['full_signal_decoded'] for h in holter),'participant_groups':len(records),
      'file_integrity_checked':len(integrity),'file_integrity_failures':[r['path'] for r in integrity if not r['match']],
      'total_psg_hours':sum(r['duration_seconds'] for r in ok)/3600,
      'four_channel_signal_compatible_records':sum(r['current_four_channel_signal_compatible'] for r in ok),
      'raw_pair_parser_pass_records':sum(r['raw_pair_parser_pass'] for r in ok),
      'exact_stage_duration_match_records':sum(r['sleep_labels_cover_exact_signal_duration'] for r in ok),
      'out_of_range_event_count':sum(r['events_outside_signal'] for r in ok),
      'unparsed_event_count':sum(len(r['events_unparsed']) for r in ok),
      'native_apnea_hypopnea_event_count':sum(r['apnea_hypopnea_count_native'] for r in ok),
      'full_decoded_psg_duplicates':[v for v in dups.values() if len(v)>1],
      'current_joint_ahi_training_ready_records':0,
      'decision':'四导和双任务原始资料候选可解析；经8→32Hz适配、质量mask、旧事件定义与评分时间对齐审计后方可进入新的联合AHI实验。',
      'critical_mapping':'0 Wake,1 REM,2 N1,3 N2,4 N3,5 N4,6 Artifact,7 Indeterminate；不是常用0W/1N1/2N2/3N3/4R编码。',
      'event_clock':'事件是钟表时间；须减去每夜EDF起始时间并处理跨午夜。',
      'holter_caveat':'官方说明真实时间不可用；ucddb002第二第三Holter导重复。全部Holter只算同25人的配对模态。',
      'raw_files_modified':False,'resampling_performed':False,'source_evidence_urls':[SOURCES[name]]}
    dump(ROOT/'qc'/f'{name}_summary.json',summary);print(json.dumps(summary,ensure_ascii=False),flush=True)

def privacy_review():
    """Header direct-identifier review only; never copy names or birth dates into reports."""
    checks=[]
    for p in sorted((ROOT/'raw'/'UCDDB').glob('*')):
        if p.suffix.lower() not in ('.rec','.edf'):continue
        with p.open('rb') as f:h=f.read(256)
        checks.append({'dataset_id':'UCDDB','record_id':p.stem,
                       'edf_patient_identification_blank':not h[8:88].strip(),
                       'edf_recording_identification_blank':not h[88:168].strip(),
                       'raw_identifiers_not_exported':True})
    for p in sorted((ROOT/'raw'/'MITBIH_PSG').glob('slp*.hea')):
        comments=[s[1:].strip() for s in p.read_text().splitlines() if s.startswith('#')]
        # Actual legacy format: age sex weight source code, plus occasional calibration note.
        recognized=all(bool(re.fullmatch(r'(?:\d+|x) M (?:\d+|x) \d{2}-\d{2}-\d{2}',c)) or c.startswith('BP gain and baseline are guesses;') for c in comments)
        checks.append({'dataset_id':'MITBIH_PSG','record_id':p.stem,'header_comment_template_recognized':recognized,
                       'name_or_birthdate_field_present':False if recognized else None,
                       'contains_nonidentifying_demographic_comment':bool(comments),'raw_identifiers_not_exported':True})
    write_rows(ROOT/'qc'/'physionet_header_privacy_review.jsonl',checks)
    for dataset in ('MITBIH_PSG','UCDDB'):
        p=ROOT/'catalog'/f'records_{dataset}.jsonl'
        if p.is_file():
            rows=[json.loads(s) for s in p.read_text(encoding='utf-8').splitlines()]
            for r in rows:
                r.pop('header_comments',None);r.pop('native_start_date',None)
                dt=r.pop('native_startdate',None)
                if dt:r['native_start_time']=dt.split('T')[-1]
                r['header_direct_identifier_review']=next((x for x in checks if x['dataset_id']==dataset and x['record_id']==r['record_id']),None)
            write_rows(p,rows)
        p=ROOT/'qc'/f'{dataset}_summary.json'
        if p.is_file():
            value=json.loads(p.read_text(encoding='utf-8'));sub=[x for x in checks if x['dataset_id']==dataset]
            value['direct_identifier_header_review']={'reviewed_files':len(sub),'raw_name_birthdate_values_exported':False,
              'edf_identification_fields_all_blank':all(x.get('edf_patient_identification_blank') and x.get('edf_recording_identification_blank') for x in sub) if dataset=='UCDDB' else None,
              'mit_nonidentifying_comment_template_all_recognized':all(x.get('header_comment_template_recognized') for x in sub) if dataset=='MITBIH_PSG' else None,
              'scope_limit':'Header patient/recording fields and WFDB comments; not a claim of comprehensive re-identification risk elimination.'}
            dump(p,value)
    print('Header direct-identifier checks:',len(checks),flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('dataset',choices=['MITBIH_PSG','UCDDB','all','privacy']);args=ap.parse_args()
    if args.dataset in ('MITBIH_PSG','all'):mit()
    if args.dataset in ('UCDDB','all'):ucd()
    privacy_review()
