"""Checkpoint compact array descriptors, then export every OSASUD subject.
Handles mixed original integer/float dtypes without discarding source rows.
"""
import collections,hashlib,json,math,mmap,re,shutil,time
from pathlib import Path
import h5py,numpy as np,pandas as pd
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'qc/OSASUD';DEST=ROOT/'processed/OSASUD_native';DEST.mkdir(parents=True,exist_ok=True)
INDEX=ROOT/'scratch/OSASUD/compact_index.h5';PAYLOAD=ROOT/'scratch/OSASUD/numeric_payloads.bin'
def key(s):return re.sub(r'[^a-zA-Z0-9_-]+','_',str(s))

def checkpoint(df,state):
    state['stream'].flush();schema=[]
    with h5py.File(INDEX,'w') as h:
        h.attrs['columns_json']=json.dumps(df.columns.tolist());h.attrs['rows']=len(df)
        for col in df.columns:
            vals=df[col].to_numpy();g=h.create_group(key(col));g.attrs['source_column']=col
            if type(vals[0]).__name__=='ArrayProxy':
                off=np.fromiter((x.offset for x in vals),dtype=np.int64,count=len(vals));cnt=np.fromiter((math.prod(x.shape) for x in vals),dtype=np.int32,count=len(vals))
                types=sorted({x.dtype.str for x in vals});lookup={d:i for i,d in enumerate(types)};codes=np.fromiter((lookup[x.dtype.str] for x in vals),dtype=np.uint8,count=len(vals))
                g.attrs['kind']='array';g.attrs['dtype_codes_json']=json.dumps(types)
                for n,a in [('offset',off),('count',cnt),('dtypecode',codes)]:g.create_dataset(n,data=a,compression='gzip',compression_opts=1)
                schema.append({'column':col,'kind':'array','row_sample_count_distribution':dict(collections.Counter(map(int,cnt))),'dtype_distribution':dict(collections.Counter(x.dtype.str for x in vals)),
                               'shape_distribution':{str(k):v for k,v in collections.Counter(x.shape for x in vals).items()}})
            elif pd.api.types.is_datetime64_any_dtype(df[col].dtype):
                g.attrs['kind']='datetime';g.create_dataset('value',data=vals.astype('datetime64[ns]').astype(np.int64),compression='gzip',compression_opts=1);schema.append({'column':col,'kind':'datetime'})
            elif pd.api.types.is_numeric_dtype(df[col].dtype) or pd.api.types.is_bool_dtype(df[col].dtype):
                g.attrs['kind']='scalar';g.create_dataset('value',data=df[col].to_numpy(dtype=np.float64,na_value=np.nan),compression='gzip',compression_opts=1);schema.append({'column':col,'kind':'scalar','source_dtype':str(df[col].dtype)})
            else:
                g.attrs['kind']='text';g.create_dataset('value',data=np.asarray(['' if pd.isna(x) else str(x) for x in vals],dtype=object),dtype=h5py.string_dtype('utf-8'),compression='gzip',compression_opts=1);schema.append({'column':col,'kind':'text'})
    (OUT/'decoded_schema.json').write_text(json.dumps({'shape':list(df.shape),'schema':schema,'numeric_payload_bytes':PAYLOAD.stat().st_size,'checkpoint':str(INDEX)},indent=2),encoding='utf-8')
    print(json.dumps({'compact_checkpoint_complete':True,'schema':schema}),flush=True)

def run():
    started=time.monotonic();schema=json.loads((OUT/'decoded_schema.json').read_text())['schema'];arrays={};scalars={};records=[]
    with h5py.File(INDEX,'r') as idx:
        for item in schema:
            g=idx[key(item['column'])]
            if item['kind']=='array':arrays[item['column']]={'offset':g['offset'][:],'count':g['count'][:],'dtypecode':g['dtypecode'][:],'dtypes':[np.dtype(d) for d in json.loads(g.attrs['dtype_codes_json'])]}
            elif item['kind']=='text':scalars[item['column']]=g['value'].asstr()[:]
            else:scalars[item['column']]=g['value'][:]
    patients=scalars['patient'];allrows=len(patients)
    with PAYLOAD.open('rb') as pf,mmap.mmap(pf.fileno(),0,access=mmap.ACCESS_READ) as mm:
        for patient in sorted(set(patients),key=lambda s:(not s.isdigit(),int(s) if s.isdigit() else s)):
            positions=np.flatnonzero(patients==patient);ts=scalars['timestamp_datetime'][positions];dt=np.diff(ts)/1e9;n=len(positions)
            path=DEST/('patient_'+key(patient)+'.h5')
            if shutil.disk_usage(ROOT).free<12*1024**3:raise OSError('Preserve12GiB free')
            rec={'patient':patient,'rows_one_second':n,'recording_hours':n/3600,'source_rows_contiguous':bool(np.all(np.diff(positions)==1)),
                 'timestamp_non_1s_steps':int(np.count_nonzero(dt!=1)),'timestamp_duplicate_steps':int(np.count_nonzero(dt==0)),'timestamp_backward_steps':int(np.count_nonzero(dt<0)),
                 'arrays':{},'source_event_counts':dict(collections.Counter(scalars['event'][positions])),'path':str(path),'clinical_ahi_validated':False}
            with h5py.File(path,'w') as h:
                h.attrs['patient']=patient;h.attrs['source_license']='CC0';h.attrs['source_doi']='10.6084/m9.figshare.19214289.v1';h.attrs['source_paper_doi']='10.1038/s41597-022-01272-y'
                h.attrs['row_duration_seconds']=1;h.attrs['clinical_ahi_validated']=False;h.attrs['sleep_stage_or_TST_available']=False
                h.attrs['column_name_map_json']=json.dumps({key(i['column']):i['column'] for i in schema})
                h.attrs['import_method']='Restricted15-global data constructor whitelist; sparse memo; numeric byte payload spooling; no notebook executed'
                h.attrs['numeric_representation']='Native one-second arrays promoted to float64; source small sensor integers are exact. Source NaNs and row lengths retained. All decoded source arrays have fixed channel-specific lengths; no padding was needed. No normalization.'
                h.create_dataset('source_row_index',data=positions,compression='gzip',compression_opts=1);h.create_dataset('timestamp_ns',data=ts,compression='gzip',compression_opts=1)
                for col,desc in arrays.items():
                    counts=desc['count'][positions];width=int(max(desc['count']));modal=int(collections.Counter(map(int,desc['count'])).most_common(1)[0][0])
                    if width<1 or width>10000:raise ValueError('Unexpected samples-per-second width '+col)
                    values=np.full((n,width),np.nan,dtype=np.float64);source_bad=0;partial_finite=0;source_samples=int(counts.sum())
                    for j,rownum in enumerate(positions):
                        count=int(desc['count'][rownum]);dtype=desc['dtypes'][desc['dtypecode'][rownum]]
                        v=np.frombuffer(mm,dtype=dtype,count=count,offset=int(desc['offset'][rownum]));values[j,:count]=v
                        source_bad+=int(count-np.isfinite(v).sum())
                        if count!=modal and np.isfinite(v).any():partial_finite+=1
                    finite=np.isfinite(values);v=values[finite]
                    rec['arrays'][col]={'native_row_sample_count_distribution':dict(collections.Counter(map(int,counts))),'modal_samples_per_second':modal,'padded_width':width,
                        'source_values_checked':source_samples,'source_nonfinite_count':source_bad,'added_padding_samples':int(values.size-source_samples),'nonmodal_rows_with_any_finite_values':partial_finite,
                        'all_nonfinite_rows':int(np.count_nonzero(~finite.any(axis=1))),'min':float(v.min()) if v.size else None,'max':float(v.max()) if v.size else None,'std':float(v.std()) if v.size else None,
                        'zero_count':int(np.count_nonzero(values==0)),'constant_finite':bool(v.size and v.min()==v.max())}
                    g=h.create_group('waveforms/'+key(col));g.attrs['source_column']=col;g.attrs['modal_samples_per_one_second_row']=modal
                    g.create_dataset('values',data=values,compression='gzip',compression_opts=3,shuffle=True,chunks=(min(n,512),width))
                    g.create_dataset('valid',data=finite,compression='gzip',compression_opts=1);g.create_dataset('source_row_length',data=counts,compression='gzip',compression_opts=1)
                    del values,finite,v
                for col,values in scalars.items():
                    if col in ['patient','timestamp_datetime']:continue
                    a=values[positions]
                    if a.dtype==object:h.create_dataset('labels/'+key(col),data=a,dtype=h5py.string_dtype('utf-8'),compression='gzip',compression_opts=1)
                    else:
                        h.create_dataset('scalar/'+key(col),data=a,compression='gzip',compression_opts=1)
                        ok=np.isfinite(a)
                        if col=='SpO2(%)':
                            ok&=(a>0)&(a<=100);rec['source_SpO2_nonfinite_or_outside_0_100_count']=int((~ok).sum())
                        h.create_dataset('scalar_valid/'+key(col),data=ok,compression='gzip',compression_opts=1)
                anomaly=scalars['anomaly'][positions];a=np.isfinite(anomaly)&(anomaly>0);begins=a&(~np.r_[False,a[:-1]]|np.r_[True,dt!=1])
                rec['anomaly_positive_seconds']=int(a.sum());rec['anomaly_event_runs_gap_aware']=int(begins.sum());rec['event_runs_per_recording_hour']=float(begins.sum()/(n/3600));rec['rate_is_not_sleep_AHI']=True
                typed=np.asarray([bool(re.search(r'apn(?:e|oe)a|hypopn(?:e|oe)a',str(e),re.I)) for e in scalars['event'][positions]])
                rec['anomaly_event_label_disagreement_rows']=int(np.count_nonzero(a!=typed));rec['scalar_nonfinite_counts']={c:int((~np.isfinite(vv[positions])).sum()) for c,vv in scalars.items() if vv.dtype!=object and c not in ['timestamp_datetime']}
            sha=hashlib.sha256()
            with path.open('rb') as f:
                for b in iter(lambda:f.read(4*1024*1024),b''):sha.update(b)
            rec['sha256']=sha.hexdigest();rec['bytes']=path.stat().st_size;records.append(rec)
            (OUT/'patient_signal_label_qc.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in records),encoding='utf-8')
            print(json.dumps({'patient':patient,'rows':n,'files_done':len(records),'timestamp_non1s':rec['timestamp_non_1s_steps'],'bytes':rec['bytes']}),flush=True)
    summary={'patients_decoded':len(records),'rows_decoded':allrows,'array_columns':9,'source_numeric_values_checked':sum(v['source_values_checked'] for r in records for v in r['arrays'].values()),
             'source_nonfinite_samples':sum(v['source_nonfinite_count'] for r in records for v in r['arrays'].values()),'nonmodal_finite_rows':sum(v['nonmodal_rows_with_any_finite_values'] for r in records for v in r['arrays'].values()),
             'output_hdf5_files':len(records),'output_hdf5_bytes':sum(r['bytes'] for r in records),'timestamp_non_1s_steps':sum(r['timestamp_non_1s_steps'] for r in records),
             'full_payload_decoded':True,'raw_source_preserved':True,'output_is_numeric_hdf5_not_pickle':True,'source_code_executed':False,'plain_pickle_load_used':False,
             'sleep_stage_or_TST_available':False,'clinical_ahi_validated':False,'training_performed':False,'elapsed_s':round(time.monotonic()-started,2),
             'limitations':['Original integer/float cells are promoted to float64, preserving NaNs and explicit validity masks. All decoded arrays have fixed channel-specific lengths; no padding was added.','No sleep-stage/TST ground truth: event runs per recording hour are not clinical AHI.','Retain source event types; do not assume current AASM label equivalence.']}
    (OUT/'qc_summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8');print(json.dumps(summary),flush=True)
if __name__=='__main__':run()
