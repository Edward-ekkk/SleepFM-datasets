"""Full local APNIWAVE and Apnea-ECG audit. Run with scripts/wfdb_env/Scripts/python.exe.
No downloaded code is executed. No source files are edited or uploaded.
"""
from pathlib import Path
from collections import Counter, defaultdict
import csv, hashlib, json, re
import numpy as np
import wfdb
B=Path(__file__).resolve().parents[1]
PLAN=B/'catalog/additional_task_plan.jsonl'

def write(p,x):p.write_text(json.dumps(x,ensure_ascii=True,indent=2,allow_nan=False),encoding='utf-8')
def jl(p,rows):p.write_text(''.join(json.dumps(x,ensure_ascii=True,allow_nan=False)+'\n' for x in rows),encoding='utf-8')
def digest(p,alg='sha256'):
    h=hashlib.new(alg)
    with p.open('rb') as f:
        for b in iter(lambda:f.read(2**20),b''):h.update(b)
    return h.hexdigest()
def integrity(dataset):
    plan=[json.loads(s) for s in PLAN.read_text(encoding='utf-8').splitlines()];out=[]
    root=B/'raw'/dataset;expected={}
    if (root/'SHA256SUMS.txt').exists():
        for line in (root/'SHA256SUMS.txt').read_text().splitlines():
            bits=line.split(maxsplit=1)
            if len(bits)==2:expected[bits[1].lstrip('*')]=bits[0]
    for r in plan:
        if r['dataset_id']!=dataset:continue
        p=root/r['file_name'];assert p.is_file(),r['file_name'];h=digest(p)
        out.append({'file_name':r['file_name'],'size_bytes':p.stat().st_size,'expected_size_bytes':r['size_bytes'],'size_match':p.stat().st_size==r['size_bytes'],
                    'sha256':h,'official_sha256_listed':r['file_name'] in expected,'official_sha256_match':h==expected[r['file_name']] if r['file_name'] in expected else None})
    assert all(x['size_match'] for x in out)
    assert all(x['official_sha256_match'] is not False for x in out)
    jl(B/'qc'/f'{dataset}_file_integrity.jsonl',out);return out

def numeric_stats(a,fs):
    finite=np.isfinite(a);v=a[finite];diff=np.diff(a);cuts=np.flatnonzero(diff!=0)+1;runs=np.diff(np.r_[0,cuts,len(a)])
    return {'samples':len(a),'sampling_hz':float(fs),'duration_seconds':len(a)/float(fs),'nonfinite_samples':int((~finite).sum()),
            'min':float(v.min()) if len(v) else None,'max':float(v.max()) if len(v) else None,'mean':float(v.mean()) if len(v) else None,
            'std':float(v.std()) if len(v) else None,'zero_samples':int((a==0).sum()),'constant_channel':bool(len(v) and v.min()==v.max()),
            'longest_exact_constant_seconds':float(runs.max()/fs),'constant_runs_are_diagnostic_only':True}

def apniwave():
    did='APNIWAVE';root=B/'raw'/did;checks=integrity(did)
    hashes={'Labels Three Events.csv':'9c0df5dc7eb8c198be989e254bed17c3','Multiple Distances Three Events.csv':'75b14ba4b1eefcdc3347ee26937ff402'}
    assert all(digest(root/k,'md5')==v for k,v in hashes.items())
    signal=np.loadtxt(root/'Multiple Distances Three Events.csv',delimiter=',',skiprows=1,dtype=np.float64)
    labels=np.loadtxt(root/'Labels Three Events.csv',delimiter=',',skiprows=1,dtype=np.int16)
    assert signal.shape==(171870,5);assert labels.shape==(1011,);assert np.isfinite(signal).all();assert set(labels)<=set([0,1,2])
    epochs=signal.reshape(1011,170,5);seen=defaultdict(list);records=[];labelmap={0:'normal_breathing',1:'apnea_or_hypopnea',2:'other_posture_or_absence'}
    for i,(x,y) in enumerate(zip(epochs,labels)):
        h=hashlib.sha256(np.ascontiguousarray(x,dtype='<f8').tobytes()).hexdigest();seen[h].append(i)
        records.append({'dataset_id':did,'record_id':f'segment_{i:04d}','unit':'selected 10-second radar signal segment; not a person/night',
                        'subject_id':None,'night_id':None,'sample_rows_zero_based':[i*170,(i+1)*170-1],'sampling_hz':17,'samples_per_channel':170,
                        'channel_names':['Dist1','Dist2','Dist3','Dist4','Dist5'],'channel_semantics':'five adjacent radar range bins, not EEG/ECG/airflow channels',
                        'duration_seconds':10,'label_code':int(y),'label_name':labelmap[int(y)],'all_signal_samples_finite':True,
                        'constant_channels':[int(c) for c in range(5) if np.ptp(x[:,c])==0],'decoded_signal_sha256':h,
                        'source_url':'https://zenodo.org/records/7703322','license':'CC-BY-NC-SA-4.0','full_signal_decoded':True,
                        'pairing':'official 170 consecutive rows per label; dimensions verified; independent subject ordering unavailable',
                        'current_joint_ahi_training_ready':False,'auxiliary_protocol':'17-Hz five-bin radar 10-second three-class classification',
                        'patient_independent_split_ready':False,'restriction':'Subject/night IDs are absent; random segment split cannot establish unseen-patient generalization.'})
    jl(B/'catalog/records_APNIWAVE.jsonl',records)
    dups=[v for v in seen.values() if len(v)>1]
    for group_index,group in enumerate(dups):
        for i in group:
            records[i]['exact_duplicate_group_id']=f'duplicate_{group_index+1}'
            records[i]['recommended_keep_for_deduplicated_analysis']=i==group[0]
    jl(B/'catalog/records_APNIWAVE.jsonl',records)
    summary={'dataset_id':did,'source_url':'https://zenodo.org/records/7703322','downloaded_files':2,'downloaded_bytes':sum(x['size_bytes'] for x in checks),
             'official_md5_verified_files':2,'source_reported_people':11,'person_ids_available':False,'participant_count_independently_verified':False,
             'selected_segments':1011,'segment_seconds':10,'total_selected_signal_hours':10110/3600,'sampling_hz':17,'range_bins':5,
             'signal_shape':list(signal.shape),'full_signal_decoded':True,'label_counts':dict(Counter(int(x) for x in labels)),
             'label_mapping':labelmap,'exact_duplicate_segment_groups':dups,'raw_or_derived':'selected radar range-bin signal windows; not full raw radar frames nor continuous overnight recordings',
             'unique_decoded_signal_segments':len(seen),'duplicate_groups_with_conflicting_labels':sum(len({int(labels[i]) for i in g})>1 for g in dups),
             'current_joint_ahi_training_ready':False,'auxiliary_signal_label_parser_pass':True,'patient_independent_split_ready':False,
             'license':'CC-BY-NC-SA-4.0','release_status':'usable research candidate subject to attribution/noncommercial/share-alike conditions; subject-independent evaluation blocked by absent group IDs',
             'limitations':['No continuous sleep-time denominator or stage labels: do not derive AHI','One label mixes apnea and hypopnea','No participant mapping: 1,011 segments do not mean 1,011 datasets or patients'],
             'channels':[{'name':f'Dist{i+1}',**numeric_stats(signal[:,i],17)} for i in range(5)]}
    write(B/'qc/APNIWAVE_summary.json',summary);print(json.dumps({'dataset':did,'segments':len(records),'all_decoded':True}),flush=True)

def apnea():
    did='APNEA_ECG';root=B/'raw'/did;checks=integrity(did);lookup={x['file_name']:x for x in checks}
    names=(root/'RECORDS').read_text().split();primary=[x for x in names if re.fullmatch('[abcx]\\d{2}',x)];assert len(primary)==70
    info={};demog=defaultdict(list)
    for line in (root/'additional-information.txt').read_text().splitlines():
        v=line.split()
        if v and re.fullmatch('[abcx]\\d{2}',v[0]) and len(v)>=12:
            info[v[0]]={'label_minutes':int(v[1]),'nonapnea_minutes':int(v[2]),'apnea_minutes':int(v[3]),'AI':float(v[5]),'HI':float(v[6]),'AHI':float(v[7])}
            demog[tuple(v[8:12])].append(v[0])
    # Demographic matches are conservative potential-leakage groups, never confirmed identities.
    potential=[v for v in demog.values() if len(v)>1]
    parent={x:x for x in primary}
    def find(x):
        while parent[x]!=x:x=parent[x]
        return x
    for group in potential+[['c05','c06']]:
        for x in group[1:]:parent[find(x)]=find(group[0])
    components=defaultdict(list)
    for x in primary:components[find(x)].append(x)
    person_group={x:'conservative_leakage_group_'+str(i+1).zfill(2) for i,v in enumerate(components.values()) for x in v}
    testtext={};current=None
    for line in (root/'test-dataset-annos.txt').read_text().splitlines():
        if re.fullmatch('x\\d{2}',line.strip()):current=line.strip();testtext[current]=''
        elif current:
            s=''.join(re.findall('[AN]+',line));testtext[current]+=s
    annchecks=[];annmap={};qrschecks=[]
    for p in sorted(root.glob('*.apn')):
        a=wfdb.rdann(str(p.with_suffix('')),'apn');h=wfdb.rdheader(str(p.with_suffix('')));base=re.sub('(er|r)$','',p.stem)
        annmap[p.stem]=a
        annchecks.append({'record_view':p.stem,'base_record_id':base,'symbols':dict(Counter(a.symbol)),'annotations':len(a.sample),
                          'all_symbols_valid':set(a.symbol)<=set(['A','N']),'onsets_monotone':bool(np.all(np.diff(a.sample)>0)),
                          'one_minute_spacing':bool(np.all(np.diff(a.sample)==60*h.fs)),
                          'onsets_outside_signal':int(((a.sample<0)|(a.sample>=h.sig_len)).sum()),
                          'copied_label_view_matches_base':lookup[p.name]['sha256']==lookup[base+'.apn']['sha256'],
                          'full_annotations_decoded':True})
    for p in sorted(root.glob('*.qrs')):
        a=wfdb.rdann(str(p.with_suffix('')),'qrs');h=wfdb.rdheader(str(p.with_suffix('')))
        qrschecks.append({'record_view':p.stem,'annotations':len(a.sample),'onsets_monotone':bool(np.all(np.diff(a.sample)>0)),
                          'onsets_outside_signal':int(((a.sample<0)|(a.sample>=h.sig_len)).sum()),'symbols':dict(Counter(a.symbol)),
                          'full_annotations_decoded':True,'reference_truth':False,'provenance':'machine-generated unaudited beat detection; all beat types marked normal'})
    jl(B/'qc/APNEA_ECG_annotation_checks.jsonl',annchecks+qrschecks)
    records=[];annotations=[];arrayhash=defaultdict(list);c05=None;c06=None;respviews=[]
    for rid in primary:
        h=wfdb.rdheader(str(root/rid));r=wfdb.rdrecord(str(root/rid),physical=False);a=r.d_signal;assert a.shape==(h.sig_len,h.n_sig)
        channels=[]
        for i,name in enumerate(h.sig_name):
            x=(a[:,i].astype(float)-h.baseline[i])/h.adc_gain[i];x[a[:,i]==-32768]=np.nan
            c={'label':name,'unit':h.units[i],**numeric_stats(x,h.fs),'header_checksum_matches':(int(a[:,i].sum())&65535)==(h.checksum[i]&65535)};channels.append(c)
        payloadhash=hashlib.sha256(a.astype('<i2').tobytes()).hexdigest();arrayhash[payloadhash].append(rid)
        if rid=='c05':c05=a[:,0].copy()
        if rid=='c06':c06=a[:,0].copy()
        labels=annmap[rid];dur=h.sig_len/h.fs;maxend=max(min(float(t)/h.fs+60,dur) for t in labels.sample)
        for sample,symbol in zip(labels.sample,labels.symbol):
            annotations.append({'dataset_id':did,'record_id':rid,'onset_seconds':float(sample)/h.fs,'duration_seconds':min(60,max(0,dur-float(sample)/h.fs)),'label':int(symbol=='A'),'source_symbol':symbol,'resolution_seconds':60})
        paired=None
        if (root/(rid+'r.hea')).exists():
            hr=wfdb.rdheader(str(root/(rid+'r')));ar=wfdb.rdrecord(str(root/(rid+'r')),physical=False).d_signal;ch=[]
            for i,name in enumerate(hr.sig_name):
                x=(ar[:,i].astype(float)-hr.baseline[i])/hr.adc_gain[i];x[ar[:,i]==-32768]=np.nan
                cc={'label':name,'unit':hr.units[i],**numeric_stats(x,hr.fs),'header_checksum_matches':(int(ar[:,i].sum())&65535)==(hr.checksum[i]&65535)}
                if name=='SpO2':cc['zero_or_above_100_samples']=int(((x<=0)|(x>100)).sum())
                ch.append(cc)
            her=wfdb.rdheader(str(root/(rid+'er')))
            paired={'four_signal_view':rid+'r','combined_virtual_view':rid+'er','full_signal_decoded':True,'channels':ch,
                    'duration_seconds':hr.sig_len/hr.fs,'duration_difference_from_ecg_seconds':hr.sig_len/hr.fs-dur,
                    'combined_view_declared_duration_seconds':her.sig_len/her.fs,'combined_view_extends_beyond_respiratory_payload':her.sig_len>hr.sig_len,
                    'alignment':'shared native start convention; retain common available duration, do not zero-pad tail as observed signal',
                    'flow_channel':'Resp N','thorax_channel':'Resp C','abdomen_channel':'Resp A','spo2_channel':'SpO2'}
            respviews.append({'record_id':rid,**paired})
        ac=next(x for x in annchecks if x['record_view']==rid)
        count=Counter(labels.symbol);pub=info.get(rid,{});count_match=(pub.get('apnea_minutes')==count['A'] and pub.get('nonapnea_minutes')==count['N'])
        row={'dataset_id':did,'record_id':rid,'unit':'one ECG recording; multiple recordings per patient possible','source_url':'https://physionet.org/content/apnea-ecg/1.0.0/',
             'original_challenge_split':'test' if rid.startswith('x') else 'learning','subject_id':None,'conservative_leakage_group_id':person_group[rid],
             'group_identity_verified':False,'known_same_original_recording_group':'c05_c06' if rid in ['c05','c06'] else None,
             'full_signal_decoded':True,'decoder':'wfdb '+wfdb.__version__,'duration_seconds':dur,'sampling_hz':h.fs,'channels':channels,
             'digital_signal_sha256':payloadhash,'paired_respiration':paired,'apnea_annotations':ac,'minute_label_count':len(labels.sample),
             'label_minutes_by_class':dict(count),'provided_table_label_counts_match':count_match,
             'provided_table_label_counts':{k:pub.get(k) for k in ['label_minutes','nonapnea_minutes','apnea_minutes']},
             'table_minus_native_annotation_counts':{'total':pub.get('label_minutes',0)-len(labels.sample),'N':pub.get('nonapnea_minutes',0)-count['N'],'A':pub.get('apnea_minutes',0)-count['A']},
             'label_count_discrepancy_policy':'Use native annotation onsets/symbols only; do not fabricate additional N/A labels to match the older summary table.',
             'first_scored_second':float(labels.sample[0])/h.fs,'last_scored_end_second':maxend,'trailing_unscored_seconds':dur-maxend,
             'provided_record_level_indices':{k:pub.get(k) for k in ['AI','HI','AHI']},'provided_ahi_is_recomputed_from_minute_labels':False,
             'record_ahi_definition':'legacy source-provided index; event durations/TST unavailable for independent recalculation',
             'test_text_labels_match_binary':(''.join(labels.symbol)==testtext.get(rid)) if rid.startswith('x') else None,
             'test_labels_now_public':True if rid.startswith('x') else None,
             'label_scope_correction':'Source prose saying test annotations unavailable is stale; x01..x35.apn are listed with 2020-05-31 date and decoded locally.',
             'current_joint_ahi_training_ready':False,'minute_ecg_auxiliary_parser_pass':bool(ac['all_symbols_valid'] and ac['one_minute_spacing'] and ac['onsets_outside_signal']==0),
             'auxiliary_protocol':'100-Hz ECG minute-level apnea/hypopnea presence; retain original challenge split, explicitly audit cross-split subject/duplicate risk',
             'exact_event_detection_truth_available':False,'sleep_stage_truth_available':False,'license':'ODC-By-1.0',
             'release_status':'open source data with attribution; not yet adapted to current four-channel/AHI training pipeline'}
        records.append(row);print('APNEA_ECG',rid,'fully decoded',flush=True)
    # Physical samples verify the published 80-second offset without deducing identities from demographics.
    n=min(len(c05),len(c06)-8000);overlap={'records':['c05','c06'],'c05_start_seconds_relative_to_c06':80,
                'samples_compared':n,'fraction_identical_digital_samples':float(np.mean(c05[:n]==c06[8000:8000+n])),
                'entire_overlap_identical':bool(np.array_equal(c05[:n],c06[8000:8000+n])),'source_reported_same_original_recording':True}
    jl(B/'catalog/records_APNEA_ECG.jsonl',records);jl(B/'catalog/annotations_APNEA_ECG.jsonl',annotations);jl(B/'qc/APNEA_ECG_respiration_views.jsonl',respviews)
    # Decode every remaining text/document file, without executing .c, .xws, or HTML.
    text_count=0
    for c in checks:
        p=root/c['file_name']
        if p.suffix not in ['.dat','.apn','.qrs']:
            p.read_text(encoding='utf-8',errors='strict');text_count+=1
    summary={'dataset_id':did,'source_url':'https://physionet.org/content/apnea-ecg/1.0.0/','downloaded_files':len(checks),'downloaded_bytes':sum(x['size_bytes'] for x in checks),
             'all_expected_files_size_verified':True,'official_sha256_checked_files':sum(x['official_sha256_listed'] for x in checks),
             'files_absent_from_older_official_checksum_list':[x['file_name'] for x in checks if not x['official_sha256_listed']],
             'official_sha256_failures':[],'unique_ecg_recordings':70,'learning_recordings':35,'test_recordings':35,
             'respiration_companion_records':8,'wfdb_header_views':86,'unique_dat_payloads':78,'all_78_signal_payloads_fully_decoded':True,
             'decoded_apnea_annotation_files':len(annchecks),'decoded_qrs_annotation_files':len(qrschecks),'decoded_text_files':text_count,
             'minute_labels_public_recordings':len(records),'all_35_test_binary_labels_match_public_text':all(r['test_text_labels_match_binary'] for r in records if r['record_id'].startswith('x')),
             'minute_annotations_total':len(annotations),'label_counts':dict(Counter(x['source_symbol'] for x in annotations)),
             'records_with_summary_table_count_mismatch':sum(not r['provided_table_label_counts_match'] for r in records),
             'table_count_differences':[{'record_id':r['record_id'],**r['table_minus_native_annotation_counts']} for r in records],
             'total_ecg_hours':sum(r['duration_seconds'] for r in records)/3600,'all_native_signal_checksums_match':all(c['header_checksum_matches'] for r in records for c in r['channels']) and all(c['header_checksum_matches'] for r in respviews for c in r['channels']),
             'source_provided_ahi_records':sum(r['provided_record_level_indices']['AHI'] is not None for r in records),
             'person_count_verified':False,'exact_full_ecg_duplicates':[v for v in arrayhash.values() if len(v)>1],
             'known_overlapping_duplicate':overlap,'potential_same_person_groups_from_matching_demographics':potential,
             'potential_groups_are_not_verified_identity':True,'conservative_split_components':[v for v in components.values() if len(v)>1],
             'cross_challenge_split_components':[v for v in components.values() if any(x.startswith('x') for x in v) and any(not x.startswith('x') for x in v)],
             'current_joint_ahi_training_ready':False,'minute_ecg_auxiliary_parser_pass_records':sum(r['minute_ecg_auxiliary_parser_pass'] for r in records),
             'license':'ODC-By-1.0','limitations':['Minute labels mark presence, not number/duration of events; apnea-positive minutes/hour is not AHI','Machine QRS labels are unaudited','Eight respiration payloads are companion signals, not eight new patients','Subject IDs absent; c05/c06 overlap is verified and demographic-match clusters flag potential leakage','ECG and companion respiratory lengths differ slightly; trim/mask rather than silently pad'],
             'downloaded_code_executed':False,'raw_files_modified':False}
    write(B/'qc/APNEA_ECG_summary.json',summary);print(json.dumps({'dataset':did,'records':70,'all_signals_decoded':True,'public_test_labels_verified':summary['all_35_test_binary_labels_match_public_text'],'known_duplicate':overlap}),flush=True)

if __name__=='__main__':apniwave();apnea()
