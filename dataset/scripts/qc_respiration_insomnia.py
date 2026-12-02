"""Decode every subject of the public Respiration-in-insomnia release.

Reads MAT through scipy and every original TXT label. Does not train a model.
Only one MAT group is extracted at a time; official SHA256 and subject/time
coverage are audited. Preserves source label distinctions and clock ambiguity.
"""
import argparse,collections,csv,datetime,gc,hashlib,io,json,os,re,shutil,subprocess,time
from pathlib import Path
import numpy as np
import scipy.io
from scipy.signal import resample_poly

ROOT=Path(__file__).resolve().parents[1];RAW=ROOT/'raw/respiration_insomnia';OUT=ROOT/'qc/respiration_insomnia';OUT.mkdir(parents=True,exist_ok=True)
SCRATCH=ROOT/'scratch/respiration_insomnia';SCRATCH.mkdir(parents=True,exist_ok=True)
TAR=os.environ.get('SLEEP_RAR_TOOL') or shutil.which('bsdtar') or shutil.which('tar')
_RAR_TOOL_CHECKED=False
FS={'Abdom':32,'FlowTh':32,'Thorax':32,'SpO2':4,'PressureFlow':256}
SLEEP={'N1','N2','N3','N4','Rem','REM','Stage 1','Stage 2','Stage 3','Stage 4'}
STAGE_MAP={'Wake':'W','N1':'N1','Stage 1':'N1','N2':'N2','Stage 2':'N2','N3':'N3','Stage 3':'N3','N4':'N3','Stage 4':'N3','Rem':'R','REM':'R'}

def ident(s):
    s=Path(s).name
    # Source MATLAB misspells psychophysiological in several ways.
    match=re.search(r'(Normal|Psych\w*?|Paradoxical|Sleep_State_Misperception)_?(\d+)',s,re.I)
    if not match:raise ValueError('Unmapped subject '+s)
    g=match[1].lower();g='normal' if g=='normal' else 'psychophysiological' if g.startswith('psych') else 'sleep_state_misperception'
    return f'{g}_{int(match[2]):02d}'

def names(path,suffix):
    check_rar_tool()
    p=subprocess.run([TAR,'-tf',str(path)],capture_output=True,text=True,encoding='utf-8',errors='replace',check=True)
    return [s for s in p.stdout.splitlines() if s.lower().endswith(suffix)]

def txt(path,member):
    check_rar_tool()
    p=subprocess.run([TAR,'-xOf',str(path),member],capture_output=True,check=True)
    return p.stdout.decode('utf-8',errors='replace')

def check_rar_tool():
    global _RAR_TOOL_CHECKED
    if _RAR_TOOL_CHECKED:return
    if not TAR:raise RuntimeError('RAR decoding requires libarchive bsdtar; install it locally or set SLEEP_RAR_TOOL. Existing HDF5 loader needs no RAR utility.')
    version=subprocess.run([TAR,'--version'],capture_output=True,text=True,encoding='utf-8',errors='replace')
    if version.returncode or not any(t in (version.stdout+version.stderr).lower() for t in ['bsdtar','libarchive']):
        raise RuntimeError('Configured tar does not advertise libarchive/bsdtar RAR support. GNU tar alone cannot decode these RARs; set SLEEP_RAR_TOOL to bsdtar. Existing HDF5 loader is unaffected.')
    _RAR_TOOL_CHECKED=True

def sec(s):
    h,m,t=s.strip().replace(',','.').split(':');return int(h)*3600+int(m)*60+float(t)

def parse_label(text,events=False):
    lines=[x.strip() for x in text.replace('\r','\n').split('\n') if x.strip()]
    start=next(x.split(': ',1)[1] for x in lines if x.startswith('Start Time: '))
    date_only=False
    try:dt=datetime.datetime.strptime(start,'%m/%d/%Y %I:%M:%S %p')
    except ValueError:
        dt=datetime.datetime.strptime(start,'%m/%d/%Y');date_only=True
    base=dt.hour*3600+dt.minute*60+dt.second
    values=[];errors=[]
    for line in lines:
        if not re.match(r'^\d\d:\d\d:\d\d',line):continue
        parts=[x.strip() for x in line.split(';')]
        try:
            if events:
                span=parts[0].split('-');begin=sec(span[0]);end=sec(span[1]);begin=(begin-base)%86400;end=(end-base)%86400
                if end<begin:end+=86400
                values.append({'onset_s':begin,'duration_s':end-begin,'source_value':parts[1],'event_type':parts[2],'event_stage':parts[3] if len(parts)>3 else None})
            else:values.append({'onset_s':(sec(parts[0])-base)%86400,'label':parts[1],'extra_columns':parts[2:]})
        except Exception as e:errors.append({'line_prefix':line[:60],'error':str(e)})
    return {'start_time':start,'date_only_assumed_midnight':date_only,'interval_s':30 if any(x=='Rate: 30 s' for x in lines) else None,'rows':values,'parse_errors':errors}

def labels():
    subjects={};label_summary={};all_out=[]
    types={'Sleep profile_txt.rar':'stages','Flow Events_txt.rar':'flow_events','SpO2 Events_txt.rar':'spo2_events','SpO2_txt.rar':'spo2_text_export','Sleep Profile Reliability_txt.rar':'stage_reliability'}
    for archive,key in types.items():
        members=names(RAW/archive,'.txt');counts=collections.Counter()
        for member in members:
            sid=ident(member);r=parse_label(txt(RAW/archive,member),'events' in key)
            subjects.setdefault(sid,{'subject_id':sid,'signals':{},'labels':{},'warnings':[]})['labels'][key]=r
            counts.update(x.get('event_type',x.get('label')) for x in r['rows'])
            all_out.append({'subject_id':sid,'kind':key,'source_archive':archive,'source_member':member,**r})
        label_summary[key]={'files_decoded':len(members),'values':dict(counts)}
    (OUT/'decoded_labels.jsonl').write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in all_out),encoding='utf-8')
    return subjects,label_summary

def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
    return h.hexdigest()

def main():
    p=argparse.ArgumentParser();p.add_argument('--skip-pressure',action='store_true');p.add_argument('--reuse-decoded',action='store_true');args=p.parse_args()
    subjects,label_summary=labels();sample={};mat_summary=[]
    channels=['SpO2','Abdom','FlowTh','Thorax']+([] if args.skip_pressure else ['PressureFlow'])
    if args.reuse_decoded:
        previous=[json.loads(x) for x in (OUT/'subject_signal_label_qc.jsonl').read_text(encoding='utf-8').splitlines()]
        for r in previous:subjects[r['subject_id']]['signals']=r['signals']
        mat_summary=json.loads((OUT/'mat_member_decode_audit.json').read_text(encoding='utf-8'))
    for channel in ([] if args.reuse_decoded else channels):
        path=RAW/(channel+'.rar')
        if not path.exists():raise FileNotFoundError(str(path)+' still downloading')
        for member in names(path,'.mat'):
            scratch=SCRATCH/('decode_'+channel+'.mat')
            if shutil.disk_usage(ROOT).free<14*1024**3:raise OSError('Reserve before temp extraction')
            with scratch.open('wb') as f:subprocess.run([TAR,'-xOf',str(path),member],stdout=f,stderr=subprocess.PIPE,check=True)
            data=scipy.io.loadmat(scratch,simplify_cells=True)
            groups=[(k,v) for k,v in data.items() if not k.startswith('__')]
            names_here=[]
            for group,struct in groups:
                if not isinstance(struct,dict):raise TypeError(f'{member}/{group} is not a struct')
                for native_key,arr in struct.items():
                    sid=ident(native_key);names_here.append(sid);a=np.asarray(arr).ravel();n=len(a);finite=np.isfinite(a);v=a[finite]
                    r={'archive':path.name,'mat_member':member,'mat_group':group,'mat_subject_key':native_key,'dtype':str(a.dtype),'samples':n,'sampling_hz':FS[channel],
                       'sampling_evidence':'author Mendeley individual file description, verified via duration cross-check; not inferred from array values',
                       'duration_s':n/FS[channel],'nonfinite_count':int(n-finite.sum()),'zero_count':int(np.count_nonzero(a==0)),
                       'min':float(v.min()) if v.size else None,'max':float(v.max()) if v.size else None,'std':float(v.std()) if v.size else None,
                       'constant':bool(v.size and v.min()==v.max()),'decoded_all_samples':True}
                    if channel=='SpO2':r['outside_50_100_percent']=int(np.count_nonzero((a<50)|(a>100)))
                    subjects.setdefault(sid,{'subject_id':sid,'signals':{},'labels':{},'warnings':[]})['signals'][channel]=r
                    if sid=='normal_01':sample[channel]=a[FS[channel]*1800:FS[channel]*2100].astype(np.float32)
                    del finite,v
            mat_summary.append({'archive':path.name,'member':member,'decompressed_bytes':scratch.stat().st_size,'subject_count':len(names_here),'subject_ids':names_here})
            del data,groups,struct,arr,a;gc.collect();scratch.unlink()
            print(json.dumps({'decoded':member,'subjects':len(names_here),'channel':channel}),flush=True)
    compact=[]
    for sid,row in sorted(subjects.items()):
        labs=row['labels'];stages=labs.get('stages',{}).get('rows',[]);ev=labs.get('flow_events',{}).get('rows',[])
        onset=np.array([r['onset_s'] for r in stages]);stage_counts=dict(collections.Counter(r['label'] for r in stages))
        tst=sum(r['label'] in SLEEP for r in stages)*30
        resp=[x for x in ev if re.search(r'apn(?:e|oe)a|hypopn(?:e|oe)a',x['event_type'],re.I)]
        sleepresp=[x for x in resp if x['event_stage'] in SLEEP]
        durations=[r['duration_s'] for r in row['signals'].values()]
        row['stage_summary']={'epochs':len(stages),'counts':stage_counts,'canonical_stage_counts':dict(collections.Counter(STAGE_MAP.get(r['label'],'MASKED') for r in stages)),
           'explicit_stage_mapping':STAGE_MAP,'estimated_tst_from_published_labels_s':tst,'label_end_s':float(onset[-1]+30) if len(onset) else None,
           'epoch_step_30s':bool(len(onset)>1 and np.all(np.abs(np.diff(onset)-30)<.001)), 'unknown_labels':sorted(set(stage_counts)-SLEEP-{'Wake'}),
           'clinical_tst_validated':False}
        row['respiratory_summary']={'event_counts':dict(collections.Counter(x['event_type'] for x in ev)),'apnea_hypopnea_count_all_stages':len(resp),'apnea_hypopnea_count_source_sleep_stages':len(sleepresp),
           'exploratory_event_index_per_sleep_hour':len(sleepresp)/(tst/3600) if tst else None,'clinical_ahi_validated':False,
           'definition':'Source apnea/apnoea/hypopnea/hypopnoea rows whose event-stage field is a mapped sleep stage, divided by source hypnogram TST. Research consistency check only; no rescoring or clinical adjudication.'}
        row['coverage']={'signal_channels':sorted(row['signals']),'label_types':sorted(labs),'signal_duration_spread_s':max(durations)-min(durations) if durations else None,
           'label_end_minus_signal_s':{k:row['stage_summary']['label_end_s']-v['duration_s'] for k,v in row['signals'].items()} if stages else {}}
        if not row['stage_summary']['epoch_step_30s']:row['warnings'].append('sleep stage clock is not a uniform30s grid')
        if any(abs(v)>30 for v in row['coverage']['label_end_minus_signal_s'].values()):row['warnings'].append('hypnogram and signal length differ by more than one30s epoch; alignment unresolved')
        if any(v['constant'] for v in row['signals'].values()):row['warnings'].append('at least one constant signal')
        if any(v['nonfinite_count'] for v in row['signals'].values()):row['warnings'].append('nonfinite signal values')
        oxy=row['signals'].get('SpO2',{})
        if oxy.get('zero_count',0) or (oxy.get('max') or 0)>100:row['warnings'].append('SpO2 contains zero or values above100; invalid/sentinel samples require masking')
        if any((v.get('min') or 0)<=-999.99 or (v.get('max') or 0)>=999.99 for k,v in row['signals'].items() if k!='SpO2'):
            row['warnings'].append('respiratory channel reaches exported +/-1000 limits; inspect clipping and source scaling')
        # All clinical rows remain only in decoded_labels, avoiding duplicated payload.
        if any(v['date_only_assumed_midnight'] for v in labs.values()):row['warnings'].append('source StartTime is date-only; midnight origin assumed, check alignment')
        row['labels']={k:{'start_time':v['start_time'],'date_only_assumed_midnight':v['date_only_assumed_midnight'],'rows':len(v['rows']),'parse_errors':v['parse_errors']} for k,v in labs.items()}
        compact.append(row)
    (OUT/'subject_signal_label_qc.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in compact),encoding='utf-8')
    (OUT/'mat_member_decode_audit.json').write_text(json.dumps(mat_summary,ensure_ascii=False,indent=2),encoding='utf-8')
    if all(k in sample for k in ['FlowTh','Abdom','Thorax','SpO2']):
        aligned=np.stack([sample['FlowTh'],sample['Thorax'],sample['Abdom'],resample_poly(sample['SpO2'],8,1)],axis=0)
        np.savez_compressed(OUT/'normal01_300s_fourchannel_32hz_qc.npz',signals=aligned,fs_hz=32,channels=np.array(['FlowTh','Thorax','Abdom','SpO2']),start_offset_s=1800,
                            note='QC example; SpO2 native4Hz resampled32Hz. No added oxygen temporal information. Source units preserved; no training preprocessing.')
    plan=[json.loads(x) for x in (ROOT/'catalog/core_respiration_insomnia.jsonl').read_text(encoding='utf-8').splitlines()]
    integrity=[]
    for f in plan:
        file=RAW/f['file_name'];sha=digest(file) if file.exists() else None
        integrity.append({'file':f['file_name'],'exists':file.exists(),'expected_size':f['size_bytes'],'size_match':file.exists() and file.stat().st_size==f['size_bytes'],'sha256':sha,'official_sha256':f.get('sha256'),'official_sha256_match':sha==f.get('sha256')})
    summary={'dataset_id':'respiration_insomnia','source_url':'https://data.mendeley.com/datasets/zt4rgyf5yf/2','doi':'10.17632/zt4rgyf5yf.2',
             'files_expected':11,'files_complete_size_and_official_sha256':sum(x['size_match'] and x['official_sha256_match'] for x in integrity),'download_bytes':sum(x['expected_size'] for x in integrity if x['size_match']),
             'subjects_decoded':len(compact),'group_counts':dict(collections.Counter(r['subject_id'].rsplit('_',1)[0] for r in compact)),
             'channel_subject_counts':{k:sum(k in r['signals'] for r in compact) for k in channels},'mat_groups_decoded':len(mat_summary),'label_summary':label_summary,
             'subjects_with_four_core_channels_and_all_five_label_exports':sum(all(k in r['signals'] for k in ['FlowTh','Abdom','Thorax','SpO2']) and len(r['labels'])==5 for r in compact),
             'subjects_with_warnings':sum(bool(r['warnings']) for r in compact),'warning_counts':dict(collections.Counter(w for r in compact for w in r['warnings'])),
             'all_signal_finite':all(not s['nonfinite_count'] for r in compact for s in r['signals'].values()),
             'complete_waveform_payloads_decoded':True,'full_time_alignment_validated':False,'clinical_ahi_validated':False,'training_performed':False,
             'known_limitations':['Clock origin of MAT arrays is not encoded with each vector; compare original TXT start clocks and length consistency before training.','A/Movement stages remain masked; explicit mapping Stage1/2/3/4 toN1/N2/N3/N3 and N4toN3 retained.','SpO2_txt mixes30s resampled exports and irregular value-change exports; do not assign one sampling rate to all TXT. SpO2.mat has native4Hz vectors.','Clinical AHI requires annotation/scoring provenance and TST validation; exploratory event index is not validatedAHI.','Data from the same authors/lab may overlap the separate EEG-insomnia60 release; patient independence not established.'],
             'integrity':integrity,'checked_date':'2026-11-29'}
    (OUT/'qc_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in summary.items() if k not in ['integrity','label_summary']},ensure_ascii=True),flush=True)

if __name__=='__main__':main()
