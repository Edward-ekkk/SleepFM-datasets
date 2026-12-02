"""Read iSLEEPS EDF/XLSX pairs, preserve annotation clocks, and build 32-Hz NPZ.

Local files only. No source waveform/workbook is changed. No global package install.
The output is a separate native-label experiment, never an admission to the frozen
SHHS/MESA/MrOS experiment or a claim that legacy events meet current AHI3A rules.
"""
import argparse, collections, datetime, hashlib, json, math, pathlib, re, time, zipfile
import xml.etree.ElementTree as ET
from fractions import Fraction
import numpy as np
from scipy.signal import resample_poly
from signal_qc import edf_qc_with_fallback

ROOT=pathlib.Path(__file__).resolve().parent.parent
RAW=ROOT/'raw/isleeps_combined';DETAIL=ROOT/'qc/isleeps_details';DERIVED=ROOT/'derived/isleeps_combined'
NS={'x':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
RID='{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id'
STAGE={'Wake':0,'N1':1,'N2':2,'N3':3,'N4':3,'REM':4,'A':-1,'Artefact':-1,'Artifact':-1,'Movement':-1}
APNEA={'Hypopnea','Obstructive Apnea','Central Apnea','Mixed Apnea'}
ADAPTER_VERSION=2

def sha(p):
    h=hashlib.sha256()
    with pathlib.Path(p).open('rb') as f:
        for b in iter(lambda:f.read(8*1024**2),b''):h.update(b)
    return h.hexdigest()

def write_json(p,x):
    p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_suffix(p.suffix+'.tmp')
    tmp.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8');tmp.replace(p)

def edf_layout(p):
    with p.open('rb') as f:
        fixed=f.read(256);header=int(fixed[184:192]);data=f.read(header-256)
    if fixed[:8].strip()!=b'0':raise ValueError('not standard 16-bit EDF')
    if b'EDF+D' in fixed[192:236]:raise ValueError('discontinuous EDF requires explicit TAL clock adapter')
    n=int(fixed[252:256]);records=int(fixed[236:244]);record_duration=float(fixed[244:252]);cursor=0
    def field(width,kind=str):
        nonlocal cursor
        result=[kind(data[cursor+i*width:cursor+(i+1)*width].decode('latin1').strip()) for i in range(n)];cursor+=n*width;return result
    names=field(16);transducers=field(80);units=field(8);lo=field(8,float);hi=field(8,float);dlo=field(8,int);dhi=field(8,int);filters=field(80);counts=field(8,int);field(32)
    block=sum(counts);payload=p.stat().st_size-header
    if payload%(block*2):raise ValueError('truncated EDF record')
    actual_records=payload//(block*2)
    if records not in (-1,actual_records):raise ValueError('EDF declared payload length differs')
    hh,mm,ss=[int(x) for x in fixed[176:184].decode().split('.')]
    patient=fixed[8:88].decode('latin1').strip().split();rec=fixed[88:168].decode('latin1').strip().split()
    recognized=all(t in {'X','x','M','F','0','-'} or re.fullmatch(r'SN\d+',t,re.I) for t in patient)
    anonymous_codes=[t for t in patient if re.fullmatch(r'SN\d+',t,re.I)]
    privacy={'patient_identity_tokens_only_placeholders_sex_or_SN_codes':recognized,
      'anonymous_header_codes':anonymous_codes,'header_code_matches_release_filename':all(c.lower()==p.stem.lower() for c in anonymous_codes),
      'name_or_birthdate_detected':False if recognized and len(patient)==4 and patient[2] in {'X','x'} and patient[3] in {'X','x'} else None,
      'recording_identity_only_placeholders_or_startdate':all(t in {'Startdate','X','x'} or re.fullmatch(r'\d{2}-[A-Z]{3}-\d{4}',t) for t in rec),
      'source_identity_values_not_exported':True}
    channels=[dict(index=i,name=names[i],unit=units[i],fs=counts[i]/record_duration,count=counts[i],
                   physical_min=lo[i],physical_max=hi[i],digital_min=dlo[i],digital_max=dhi[i],
                   transducer=transducers[i],prefilter=filters[i]) for i in range(n)]
    return {'header_bytes':header,'records':actual_records,'record_duration':record_duration,'block_samples':block,
      'duration':actual_records*record_duration,'clock_seconds':hh*3600+mm*60+ss,'clock_text':f'{hh:02}:{mm:02}:{ss:02}',
      'date_bytes':fixed[168:176].decode(),'channels':channels,'privacy_review':privacy}

def workbook_sheets(p):
    with zipfile.ZipFile(p) as z:
        if any(i.file_size>250*1024**2 for i in z.infolist()):raise ValueError('unexpected huge worksheet')
        strings=[]
        if 'xl/sharedStrings.xml' in z.namelist():
            strings=[''.join(t.text or '' for t in e.findall('.//x:t',NS)) for e in ET.fromstring(z.read('xl/sharedStrings.xml'))]
        rels={x.attrib['Id']:x.attrib['Target'] for x in ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))}
        wb=ET.fromstring(z.read('xl/workbook.xml'));pr=wb.find('x:workbookPr',NS)
        date1904=pr is not None and pr.attrib.get('date1904') in ('1','true')
        result={}
        for sheet in wb.find('x:sheets',NS):
            name=sheet.attrib['name']
            if name not in ('Sleep profile','Flow Events'):continue
            target=rels[sheet.attrib[RID]];target=target.lstrip('/') if target.startswith('/') else 'xl/'+target
            rows={}
            for row in ET.fromstring(z.read(target)).findall('x:sheetData/x:row',NS):
                cells={}
                for cell in row:
                    coordinate=cell.attrib['r'];column=re.match('[A-Z]+',coordinate).group();v=cell.find('x:v',NS)
                    text=v.text if v is not None else ''
                    if cell.attrib.get('t')=='s' and text:text=strings[int(text)]
                    elif cell.attrib.get('t')=='inlineStr':text=''.join(cell.itertext())
                    cells[column]=text
                rows[int(row.attrib['r'])]=cells
            result[name]={'rows':rows,'sheet_path':target,'date1904':date1904}
        return result

def clean_seconds(x):
    near=round(x)
    return float(near) if abs(x-near)<.002 else float(x)

def parse_labels(xlsx,layout):
    sheets=workbook_sheets(xlsx);profile=sheets['Sleep profile'];rows=profile['rows'];anchor=float(rows[2]['B']);rate=float(rows[6]['B'])
    if rate!=30:raise ValueError('sleep label period is not30s')
    offset=clean_seconds(((anchor%1)*86400-layout['clock_seconds']+43200)%86400-43200)
    stages=[];unknown=[]
    for number,c in rows.items():
        if number<9 or not c.get('A') or not c.get('B'):continue
        t=float(c['A']);value=c['B'].strip();onset=clean_seconds((t-anchor)*86400+offset)
        if value not in STAGE:unknown.append(value)
        stages.append({'source_row':number,'onset_seconds':onset,'duration_seconds':rate,'source_stage':value,'stage5':STAGE.get(value,-1)})
    events=[];flow=sheets.get('Flow Events');flow_anchor_delta=None
    if flow:
        flow_anchor_delta=clean_seconds((float(flow['rows'][2]['B'])-anchor)*86400)
        for number,c in flow['rows'].items():
            if number<9 or not c.get('A') or not c.get('D'):continue
            a=clean_seconds((float(c['A'])-anchor)*86400+offset);b=clean_seconds((float(c['B'])-anchor)*86400+offset)
            value=float(c['C']) if c.get('C') else None;kind=c['D'].strip()
            events.append({'source_row':number,'event_id':f'{xlsx.stem}:FlowEvents:r{number}',
                           'onset_seconds':a,'end_seconds':b,'duration_seconds':b-a,'source_duration_value':value,
                           'event_name':kind,'source_sleep_stage':c.get('E',''),'apnea_hypopnea_positive':kind in APNEA})
    gaps=[round(stages[i]['onset_seconds']-stages[i-1]['onset_seconds']-rate,6) for i in range(1,len(stages))]
    stages_end=max(s['onset_seconds']+rate for s in stages)
    dd,mo,yy=[int(v) for v in layout['date_bytes'].split('.')]
    edf_date=datetime.date(1900+yy if yy>=85 else 2000+yy,mo,dd)
    excel_epoch=datetime.date(1904,1,1) if profile['date1904'] else datetime.date(1899,12,30)
    excel_date=excel_epoch+datetime.timedelta(days=math.floor(anchor))
    return {'stage_rows':stages,'event_rows':events,'unknown_stage_values':sorted(set(unknown)),
      'stage_sheet_path':profile['sheet_path'],'flow_sheet_path':flow['sheet_path'] if flow else None,
      'sleep_profile_to_edf_start_offset_seconds':offset,'flow_anchor_minus_sleep_anchor_seconds':flow_anchor_delta,
      'clock_alignment_method':'Retain Excel day rollover relative to workbook Sleep-profile StartTime, then apply time-of-day offset to deidentified EDF; never subtract original XLSX date from anonymized EDF date.',
      'actual_original_calendar_dates_not_exported':True,
      'original_xlsx_calendar_date_matches_anonymized_edf_date':excel_date==edf_date,
      'stage_grid_max_error_seconds':max([abs(g) for g in gaps],default=0),'stage_period_seconds':rate,
      'stage_first_onset_seconds':stages[0]['onset_seconds'],'stage_last_end_seconds':stages_end,
      'unscored_leading_seconds':max(0,stages[0]['onset_seconds']),
      'unscored_trailing_seconds':max(0,layout['duration']-stages_end),
      'stage_end_beyond_signal_seconds':max(0,stages_end-layout['duration']),
      'event_rows_outside_record':sum(e['onset_seconds']<0 or e['end_seconds']>layout['duration'] for e in events),
      'event_nonpositive_durations':sum(e['duration_seconds']<=0 for e in events)}

def raster_labels(labels,n):
    stage=np.full(n,-1,dtype=np.int8);conflicts=0
    for s in labels['stage_rows']:
        # A second receives a stage only when the full [t,t+1) bin is inside it.
        a=max(0,int(math.ceil(s['onset_seconds']-1e-6)));b=min(n,int(math.floor(s['onset_seconds']+s['duration_seconds']+1e-6)))
        if b<=a:continue
        conflicts+=int(np.sum((stage[a:b]>=0)&(stage[a:b]!=s['stage5'])))
        stage[a:b]=s['stage5']
    sleep=np.where(stage<0,-1,np.where(stage==0,0,1)).astype(np.int8)
    event=np.where(sleep==1,0,-1).astype(np.int8);onset=event.copy();offset=event.copy()
    event_stage_match=event_stage_disagree=0
    for e in labels['event_rows']:
        if e['duration_seconds']<=0:continue
        a=max(0,int(math.floor(e['onset_seconds'])));b=min(n,int(math.ceil(e['end_seconds'])))
        if b<=a:continue
        source_stage=STAGE.get(e['source_sleep_stage'],-1)
        if 0<=a<n and source_stage>=0 and stage[a]>=0:
            if source_stage==stage[a]:event_stage_match+=1
            else:event_stage_disagree+=1
        if e['apnea_hypopnea_positive']:
            ix=np.arange(a,b);event[ix[sleep[ix]==1]]=1
            for arr,at in [(onset,e['onset_seconds']),(offset,e['end_seconds'])]:
                i=int(math.floor(at))
                if 0<=i<n and sleep[i]==1:arr[i]=1
        elif e['event_name']=='Body event':
            event[a:b]=-1;onset[a:b]=-1;offset[a:b]=-1
    return {'stage5':stage,'sleep':sleep,'event':event,'onset':onset,'offset':offset},dict(stage_overlap_conflict_seconds=conflicts,
      event_sheet_sleep_stage_agreement=event_stage_match,event_sheet_sleep_stage_disagreement=event_stage_disagree)

def selected_channel_map(layout):
    names=[x['name'] for x in layout['channels']]
    def one(choices):
        for c in choices:
            hits=[i for i,x in enumerate(names) if x.lower()==c.lower()]
            if len(hits)>1:raise ValueError('duplicate channel names require exact waveform equality: '+c)
            if hits:return hits[0]
        return None
    return {'Flow':one(['Flow Th']),'SpO2':one(['SPO2','SpO2']),
            'Thor':one(['RIP Thorax','Thorax']),'Abdo':one(['RIP Abdomen','Abdomen'])}

def extract32(p,layout,mapping,n,qc):
    mm=np.memmap(p,dtype='<i2',mode='r',offset=layout['header_bytes'],shape=(layout['records'],layout['block_samples']))
    offsets=np.cumsum([0]+[c['count'] for c in layout['channels']]);x=[];audit=[]
    qlookup={q['name']:q for q in qc['channels']}
    for name,index in mapping.items():
        h=layout['channels'][index];d=np.asarray(mm[:,offsets[index]:offsets[index+1]]).reshape(-1)
        dig=hashlib.sha256(d.astype('<i4').tobytes()).hexdigest()
        if dig!=qlookup[h['name']]['digital_samples_sha256']:raise ValueError('adapter digital payload disagrees with full QC decoder')
        signal=(d.astype(np.float64)-h['digital_min'])*(h['physical_max']-h['physical_min'])/(h['digital_max']-h['digital_min'])+h['physical_min']
        if name=='SpO2':
            # Retain source sampling rate; some exports already upsampled all leads.
            inds=np.minimum((np.arange(n*32,dtype=np.float64)*h['fs']/32).astype(np.int64),len(signal)-1)
            out=signal[inds];method='zero_order_hold_from_actual_EDF_stored_rate'
        else:
            ratio=Fraction(32/h['fs']).limit_denominator(10000)
            out=resample_poly(signal,ratio.numerator,ratio.denominator)[:n*32];method='scipy_resample_poly_antialias'
        if len(out)!=n*32:raise ValueError('32Hz output length mismatch')
        x.append(out.astype(np.float32));audit.append({'canonical_channel':name,'source_name':h['name'],'source_index':index,
          'source_stored_hz':h['fs'],'source_unit':h['unit'],'method':method,'source_original_sensor_hz_not_inferred':True,
          'full_digital_payload_matches_qc_decoder':True})
    return np.stack(x),audit

def signal_mask(x):
    n=x.shape[1]//32;invalid=np.any(~np.isfinite(x),axis=0)|(x[1]<=0)|(x[1]>100)
    # All four leads held identical for10s is acquisition failure evidence; a flat
    # respiratory channel alone can be apnea and is deliberately retained.
    cuts=np.flatnonzero(np.any(x[:,1:]!=x[:,:-1],axis=0))+1;starts=np.r_[0,cuts];ends=np.r_[cuts,x.shape[1]]
    sync=[]
    for a,b in zip(starts,ends):
        if b-a>=320:invalid[a:b]=True;sync.append({'onset_seconds':int(a)/32,'duration_seconds':int(b-a)/32})
    return ~invalid[:n*32].reshape(n,32).any(axis=1),sync

def normalize(x,valid):
    n=len(valid);mask=valid.copy();mask[:900]=False;mask[max(0,n-900):]=False;sample_mask=np.repeat(mask,32)
    means=[];stds=[]
    for i in range(4):
        if i==1:means.append(0.);stds.append(1.);x[i]=np.clip(x[i]*.01,0,1);continue
        z=x[i,sample_mask].astype(np.float64)
        if len(z)<2:raise ValueError('insufficient finite valid samples for normalization')
        center=float(z.mean());take=max(2,int(math.floor(.95*len(z))))
        idx=np.argsort(np.abs(z-center),kind='stable')[:take];z=z[idx]
        mean=float(z.mean());std=max(float(z.std(ddof=1)),1e-6);means.append(mean);stds.append(std)
        x[i]=(x[i]-mean)/std
    x[:,~np.repeat(valid,32)]=0
    return x,{'method':'record_robust95_v1','fraction':.95,'ddof':1,'epsilon':1e-6,'mean':means,'std':stds,
              'statistics_scope':'QC-valid seconds within [900,duration-900); source waveform remains untrimmed','spo2':'divide100_clip0_1',
              'invalid_signal_values_zeroed_with_explicit_mask':True}

def process(rid,expected,force=False):
    edf=RAW/(rid+'.edf');xlsx=RAW/(rid+'.xlsx');out=DETAIL/(rid+'.json')
    previous=json.loads(out.read_text(encoding='utf-8')) if out.exists() else None
    if not force and previous and previous.get('adapter_version')==ADAPTER_VERSION and previous.get('processing_complete') and previous.get('source_sizes')==[edf.stat().st_size,xlsx.stat().st_size]:return previous
    for p in (edf,xlsx):
        if p.stat().st_size!=expected[p.name]['size_bytes']:raise ValueError('download incomplete/size differs: '+p.name)
    layout=edf_layout(edf);labels=parse_labels(xlsx,layout);n=int(math.floor(layout['duration']))
    qc_path=DETAIL/(rid+'_signal_qc.json')
    if qc_path.exists():qc=json.loads(qc_path.read_text(encoding='utf-8'))
    elif previous and previous.get('full_signal_payload_decoded'):qc=previous['full_signal_qc']
    else:
        qc=edf_qc_with_fallback(edf)
        # Strip dates and free-text embedded annotation contents from exported QC.
        qc.pop('start_datetime',None);embedded=qc.pop('edf_annotations',[]);qc['embedded_annotation_count']=len(embedded)
    write_json(qc_path,qc)
    mapping=selected_channel_map(layout);targets,target_audit=raster_labels(labels,n)
    stagecounts=collections.Counter(s['source_stage'] for s in labels['stage_rows']);eventcounts=collections.Counter(e['event_name'] for e in labels['event_rows'])
    # Sleep epochs may be rounded to a30s grid while Flow StartTime equals the
    # actual EDF clock (e.g. SN28 differs by11s). Absolute Excel event timestamps
    # share a calendar, so their different metadata anchors are not a forced shift.
    flow_clock_start=labels['sleep_profile_to_edf_start_offset_seconds']+(labels['flow_anchor_minus_sleep_anchor_seconds'] or 0)
    timings_ok=abs(labels['sleep_profile_to_edf_start_offset_seconds'])<=600 and labels['stage_grid_max_error_seconds']<.002 and abs(flow_clock_start)<=600 and labels['event_nonpositive_durations']==0
    if labels['stage_first_onset_seconds']<-30.01 or labels['stage_end_beyond_signal_seconds']>60:timings_ok=False
    # More than5% conflicting source event-stage labels suggests a pairing/timing issue.
    agree=target_audit['event_sheet_sleep_stage_agreement'];disagree=target_audit['event_sheet_sleep_stage_disagreement']
    if agree+disagree>=20 and disagree/(agree+disagree)>.05:timings_ok=False
    issues=[]
    if not timings_ok:issues.append('clock_or_annotation_consistency_requires_review')
    if labels['unknown_stage_values']:issues.append('unrecognized_stage_values_kept_unknown')
    if not layout['privacy_review']['patient_identity_tokens_only_placeholders_sex_or_SN_codes']:issues.append('identity_header_requires_review_before_publication')
    missing=[k for k,v in mapping.items() if v is None]
    if missing:issues.append('missing_required_channels:'+','.join(missing))
    if not qc['all_samples_finite']:issues.append('nonfinite_source_signal')
    qnames={c['name']:c for c in qc['channels']}
    constants=[k for k,v in mapping.items() if v is not None and qnames[layout['channels'][v]['name']]['all_constant']]
    if constants:issues.append('entire_required_channel_constant:'+','.join(constants))
    spo2_unit=layout['channels'][mapping['SpO2']]['unit'] if mapping['SpO2'] is not None else None
    if spo2_unit is not None and spo2_unit.strip() not in ('%','percent','Percent'):issues.append('SpO2_physical_unit_not_percentage_requires_calibration_review')
    derived_path=None;adapter={};window_count=0
    if not missing and not constants and spo2_unit.strip() in ('%','percent','Percent'):
        physical,audit=extract32(edf,layout,mapping,n,qc);valid,sync=signal_mask(physical)
        for k in ('stage5','sleep','event','onset','offset'):targets[k][~valid]=-1
        normalized,norm=normalize(physical,valid)
        starts=np.arange(900,max(900,n-900-80+1),10,dtype=np.int64)
        prefix=np.r_[0,np.cumsum(~valid,dtype=np.int64)]
        eligible=starts[(prefix[starts+80]-prefix[starts])==0]
        super_starts=np.array([s for s in eligible if np.any(targets['event'][s+40:s+50]>=0) or np.any(targets['sleep'][s+40:s+50]>=0)],dtype=np.int64)
        window_count=len(super_starts)
        if not window_count:issues.append('no_supervised_valid_80s_windows')
        derived_path=DERIVED/(rid+'.npz');derived_path.parent.mkdir(parents=True,exist_ok=True)
        metadata={'dataset_id':'isleeps_combined','record_id':rid,'person_group_id':rid,'channels':list(mapping),'fs':32,
          'input_seconds':80,'target_interval_seconds':[40,50],'stride_seconds':10,'signal_time_origin_seconds':0,
          'source_signal_already_trimmed':False,'window_excludes_first_last_seconds':900,
          'normalization':norm,'source_channel_adaptation':audit,
          'event_definition':'native sparse expert apnea/hypopnea list, only known-sleep bins supervised; not asserted AHI3A',
          'event_rasterization':'floor(onset) to ceil(end) overlap bins; onset/offset floor; retained source event identities outside NPZ',
          'stage_rasterization':'full1s containment in original30s epoch; unknown stages/coverage/QC stay-1',
          'pipeline_scope':'new native-label experiment; does not modify frozen SHHS/MESA/MrOS campaign'}
        np.savez_compressed(derived_path,x=normalized,signal_valid_1s=valid,**targets,
          inference_window_starts_seconds=eligible,supervised_window_starts_seconds=super_starts,
          metadata_json=np.array(json.dumps(metadata,ensure_ascii=False)))
        # Actual roundtrip and dimensional/range checks for every generated artifact.
        with np.load(derived_path,allow_pickle=False) as z:
            assert z['x'].shape==(4,n*32) and z['x'].dtype==np.float32 and np.isfinite(z['x']).all()
            assert all(z[k].shape==(n,) and set(np.unique(z[k])).issubset({-1,0,1}) for k in ['event','sleep','onset','offset'])
            assert not np.any((z['sleep']>=0)&~z['signal_valid_1s'])
            assert np.array_equal(z['supervised_window_starts_seconds'],super_starts)
        adapter={'derived_npz':str(derived_path),'derived_sha256':sha(derived_path),'derived_bytes':derived_path.stat().st_size,
          'x_shape':[4,n*32],'label_seconds':n,'valid_signal_seconds':int(valid.sum()),'invalid_signal_seconds':int((~valid).sum()),
          'simultaneous_four_channel_constant_ge10s':sync,'supervised_window_count':window_count,
          'inference_window_count':len(eligible),'normalization':norm,'channel_adaptation':audit,
          'roundtrip_all_arrays_validated':True,'label_known_seconds':{k:int(np.sum(v>=0)) for k,v in targets.items()}}
    else:
        # Keep valid original labels available even when this record needs a different input protocol.
        label_path=DERIVED/(rid+'.labels_only.npz');label_path.parent.mkdir(parents=True,exist_ok=True)
        label_meta={'dataset_id':'isleeps_combined','record_id':rid,'time_origin':'source EDF start; all arrays relative seconds',
                    'no_signal_input_in_this_file':True,'signal_qc_mask_applied':False,'current_four_channel_experiment_ready':False,
                    'unknown_value':-1,'sampling_hz_labels':1,'admission_issues':issues}
        np.savez_compressed(label_path,**targets,metadata_json=np.array(json.dumps(label_meta,ensure_ascii=False)))
        adapter={'labels_only_npz':str(label_path),'labels_only_sha256':sha(label_path)}
    ready=not issues and derived_path is not None
    sanitized_labels={k:v for k,v in labels.items() if k not in ['stage_rows','event_rows']}
    row={'dataset_id':'isleeps_combined','record_id':rid,'person_group_id':rid,'person_group_basis':'release SN filename; anonymous EDF codes may reset across batches; whole-waveform hashes checked in aggregate',
      'source_edf':str(edf),'source_xlsx':str(xlsx),'source_edf_sha256':sha(edf),'source_xlsx_sha256':sha(xlsx),
      'source_urls':[expected[edf.name]['url'],expected[xlsx.name]['url']],'source_record_ids':[expected[edf.name]['record_id'],expected[xlsx.name]['record_id']],
      'source_sizes':[edf.stat().st_size,xlsx.stat().st_size],'license':'CC BY4.0','source_size_matches_manifest':True,
      'full_signal_payload_decoded':True,'full_signal_qc':qc,'duration_seconds':layout['duration'],'edf_start_clock':layout['clock_text'],
      'privacy_review':layout['privacy_review'],'four_channel_mapping':{k:layout['channels'][v]['name'] if v is not None else None for k,v in mapping.items()},
      'native_stored_channel_rates_hz':{k:layout['channels'][v]['fs'] if v is not None else None for k,v in mapping.items()},
      'sleep_stage_counts':dict(stagecounts),'flow_event_counts':dict(eventcounts),'apnea_hypopnea_event_count':sum(e['apnea_hypopnea_positive'] for e in labels['event_rows']),
      'annotation_timing':sanitized_labels,'annotation_consistency':target_audit,'adapter':adapter,
      'experiment_ready':ready,'experiment_ready_scope':'new four-channel native-label joint event/sleep experiment under declared clock/mask/protocol; not a claim of current AHI3A compatibility',
      'frozen_existing_campaign_ready':False,'ahi3a_definition_confirmed':False,
      'admission_issues':issues,'independent_participant_identity_verified':False,'raw_sources_modified':False,'processing_complete':True,'adapter_version':ADAPTER_VERSION}
    write_json(DETAIL/(rid+'_labels.json'),{'dataset_id':'isleeps_combined','record_id':rid,**labels})
    write_json(out,row)
    print(rid,'full decode + labels', 'ready' if ready else 'HOLD:'+','.join(issues),'windows',window_count,flush=True)
    return row

def aggregate(expected):
    rows=[]
    publisher_path=ROOT/'qc/isleeps_publisher_checksums.json'
    publisher=json.loads(publisher_path.read_text(encoding='utf-8')) if publisher_path.exists() else {}
    checksums={x['file_name']:x for x in publisher.get('files',[])}
    for i in range(1,101):
        p=DETAIL/f'SN{i}.json'
        if p.exists():rows.append(json.loads(p.read_text(encoding='utf-8')))
    byhash=collections.defaultdict(list)
    for r in rows:
        relevant=[checksums.get(r['record_id']+ext) for ext in ('.edf','.xlsx')]
        r['publisher_checksums_verified']=bool(all(c and c.get('matches') for c in relevant))
        if r['publisher_checksums_verified']:
            assert relevant[0]['sha256']==r['source_edf_sha256'] and relevant[1]['sha256']==r['source_xlsx_sha256'],'publisher and decoder saw different source file versions'
        r['publisher_checksum_manifest']='qc/isleeps_publisher_checksums.json'
        if r.get('adapter',{}).get('derived_npz'):
            r['adapter']['derived_relative_path']='derived/isleeps_combined/'+r['record_id']+'.npz'
        elif r.get('adapter',{}).get('labels_only_npz'):
            r['adapter']['labels_only_relative_path']='derived/isleeps_combined/'+r['record_id']+'.labels_only.npz'
        if r.get('full_signal_payload_decoded'):byhash[r['full_signal_qc']['canonical_signal_sha256']].append(r['record_id'])
    duplicate_groups=[v for v in byhash.values() if len(v)>1]
    members={x for v in duplicate_groups for x in v}
    resolution_path=ROOT/'qc/isleeps_duplicate_resolution.json'
    resolution=json.loads(resolution_path.read_text(encoding='utf-8')) if resolution_path.exists() else {'groups':[]}
    approved={item:proof for proof in resolution['groups'] if proof.get('normalized_model_input_and_targets_identical') for item in [proof['canonical']]+proof['aliases']}
    for r in rows:
        if r['record_id'] in members:
            r['duplicate_signal_group']=next(v for v in duplicate_groups if r['record_id'] in v)
            proof=approved.get(r['record_id'])
            if proof:
                assert proof['canonical_signal_sha256']==r['full_signal_qc']['canonical_signal_sha256']
                assert proof['source_edf_sha256'][r['record_id']]==r['source_edf_sha256']
                r['person_group_id']=proof['canonical'];r['duplicate_resolution_evidence']='qc/isleeps_duplicate_resolution.json'
                if r['record_id']==proof['canonical']:
                    r['duplicate_status']='canonical_retained_after_full_signal_and_target_equality'
                else:
                    r['experiment_ready']=False;r['duplicate_status']='excluded_alias';r['duplicate_of']=proof['canonical']
                    r['admission_issues'].append('excluded_duplicate_of:'+proof['canonical'])
                    for key in ['derived_npz','derived_sha256','derived_bytes','derived_relative_path']:r['adapter'].pop(key,None)
                    r['adapter']['canonical_derived_relative_path']='derived/isleeps_combined/'+proof['canonical']+'.npz'
            else:
                r['experiment_ready']=False
                if 'duplicate_signal_requires_label_conflict_review' not in r['admission_issues']:r['admission_issues'].append('duplicate_signal_requires_label_conflict_review')
        qc_channels=r.get('full_signal_qc',{}).get('channels',[])
        eeg_nonconstant=any((re.match(r'^[FCO][1-4]:',c['name']) or c['name'].startswith('E1:')) and not c['all_constant'] for c in qc_channels)
        r['staging_signal_and_labels_available']=bool(eeg_nonconstant and r.get('sleep_stage_counts'))
        r['apnea_hypopnea_labels_available']=bool(r.get('annotation_timing',{}).get('flow_sheet_path'))
        r['apnea_hypopnea_positive_events_present']=r.get('apnea_hypopnea_event_count',0)>0
        r['four_channel_native_label_experiment_ready']=r['experiment_ready']
        reasons=r.get('admission_issues',[])
        if r['experiment_ready']:primary='ready_native_label_joint'
        elif any('excluded_duplicate_of' in x for x in reasons):primary='excluded_duplicate_alias'
        elif any('duplicate_signal' in x for x in reasons):primary='hold_duplicate_signal'
        elif any('identity_header' in x for x in reasons):primary='hold_identity_review'
        elif any('clock_' in x for x in reasons):primary='hold_clock_or_annotation'
        elif any('entire_required_channel_constant' in x for x in reasons):primary='hold_entire_required_signal_constant'
        elif any('missing_required_channels' in x for x in reasons):primary='hold_missing_required_channel'
        elif any('physical_unit' in x for x in reasons):primary='hold_SpO2_calibration'
        else:primary='hold_other'
        r['mutually_exclusive_primary_status']=primary
    dest=ROOT/'catalog/records_isleeps_combined.jsonl';dest.write_text(''.join(json.dumps(r,ensure_ascii=False,allow_nan=False)+'\n' for r in rows),encoding='utf-8')
    events=[]
    for r in rows:
        p=DETAIL/(r['record_id']+'_labels.json')
        if p.exists():events.extend({'dataset_id':'isleeps_combined','record_id':r['record_id'],'person_group_id':r['person_group_id'],
                                    'canonical_record_id':r.get('duplicate_of',r['record_id']),'excluded_duplicate_alias':bool(r.get('duplicate_of')),
                                    'record_experiment_ready':r['experiment_ready'],**e} for e in json.loads(p.read_text(encoding='utf-8'))['event_rows'])
    (ROOT/'catalog/events_isleeps_combined.jsonl').write_text(''.join(json.dumps(e,ensure_ascii=False)+'\n' for e in events),encoding='utf-8')
    summary={'dataset_id':'isleeps_combined','expected_record_count':100,'processed_records':len(rows),
      'full_signal_decoded_records':sum(r.get('full_signal_payload_decoded',False) for r in rows),
      'native_label_experiment_ready_records':sum(r.get('experiment_ready',False) for r in rows),
      'four_channel_npz_records':sum(bool(r.get('adapter',{}).get('derived_npz')) for r in rows),
      'unique_full_signal_fingerprints':len(byhash),
      'canonical_ready_supervised_windows':sum(r.get('adapter',{}).get('supervised_window_count',0) for r in rows if r.get('experiment_ready')),
      'missing_or_pending_records':[f'SN{i}' for i in range(1,101) if not any(r['record_id']==f'SN{i}' for r in rows)],
      'issues':dict(collections.Counter(x for r in rows for x in r.get('admission_issues',[]))),
      'mutually_exclusive_primary_status_counts':dict(collections.Counter(r['mutually_exclusive_primary_status'] for r in rows)),
      'task_evidence_counts_not_additive':{'staging_signal_and_labels_available':sum(r['staging_signal_and_labels_available'] for r in rows),'apnea_hypopnea_labels_available':sum(r['apnea_hypopnea_labels_available'] for r in rows),'four_channel_native_label_experiment_ready':sum(r['experiment_ready'] for r in rows)},
      'duplicate_signal_groups':duplicate_groups,'anonymous_header_code_filename_mismatch':[r['record_id'] for r in rows if not r.get('privacy_review',{}).get('header_code_matches_release_filename',True)],
      'total_signal_hours':sum(r.get('duration_seconds',0) for r in rows)/3600,
      'apnea_hypopnea_events':sum(r.get('apnea_hypopnea_event_count',0) for r in rows),
      'canonical_apnea_hypopnea_events_excluding_duplicate_aliases':sum(r.get('apnea_hypopnea_event_count',0) for r in rows if not r.get('duplicate_of')),
      'canonical_signal_hours_excluding_duplicate_aliases':sum(r.get('duration_seconds',0) for r in rows if not r.get('duplicate_of'))/3600,
      'derived_bytes':sum(r.get('adapter',{}).get('derived_bytes',0) for r in rows),
      'source_records':'Figshare97EDF + Zenodo3 missing EDF; 100 matched SN workbooks; same cohort, not140people',
      'dataset_subject_independence_not_verified':True,'ahi3a_definition_confirmed':False,'frozen_existing_campaign_modified':False,
      'publisher_checksums_verified_files':publisher.get('checked_files',0),'all_source_publisher_md5_match':publisher.get('all_publisher_md5_match',False),
      'record_pairs_bound_to_publisher_verified_source_sha256':sum(r['publisher_checksums_verified'] for r in rows),
      'admission_scope':'new native-label experiment, explicit source clocks and masks; may need protocol changes before combining cohorts',
      'no_source_identity_values_exported':True}
    write_json(ROOT/'qc/isleeps_combined_summary.json',summary);print(json.dumps(summary,ensure_ascii=False),flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--limit',type=int);ap.add_argument('--start',type=int,default=1);ap.add_argument('--end',type=int,default=100);ap.add_argument('--aggregate-only',action='store_true');ap.add_argument('--no-aggregate',action='store_true');ap.add_argument('--force',action='store_true');args=ap.parse_args()
    DETAIL.mkdir(parents=True,exist_ok=True)
    plan=[json.loads(s) for s in (ROOT/'catalog/core_isleeps_100_paired.jsonl').read_text(encoding='utf-8').splitlines()]
    expected={r['file_name']:r for r in plan};processed=0
    if not args.aggregate_only:
        for i in range(args.start,args.end+1):
            rid=f'SN{i}';edf=RAW/(rid+'.edf');xlsx=RAW/(rid+'.xlsx')
            if not edf.exists() or not xlsx.exists() or any(p.stat().st_size!=expected[p.name]['size_bytes'] for p in [edf,xlsx]):continue
            try:process(rid,expected,force=args.force)
            except Exception as e:
                print(rid,'ERROR',repr(e),flush=True)
                write_json(DETAIL/(rid+'.error.json'),{'record_id':rid,'error':repr(e),'experiment_ready':False})
            processed+=1
            if args.limit and processed>=args.limit:break
    if not args.no_aggregate:aggregate(expected)
