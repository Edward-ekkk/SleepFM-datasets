"""Create fresh publication HDF5 containers containing only relative time.

Do not copy/delete a dataset in place: old HDF5 free space can retain its bytes.
Write a fresh container, copy the required data objects, and validate every
object against its frozen source. The original files are opened read-only.
"""
import hashlib,json,re,shutil
from pathlib import Path
import h5py,numpy as np
from osasud_loader import ROOT,load_context,load_native

SOURCE=ROOT/'processed/OSASUD_native';DEST=ROOT/'publication/OSASUD_native'
MAP=ROOT/'catalog/OSASUD_publication_map.jsonl';OUT=ROOT/'qc/OSASUD/publication_privacy_validation.json'

def sha256(path):
    d=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(4*1024*1024),b''):d.update(b)
    return d.hexdigest()

def same_values(a,b):
    if a.dtype.kind in ['O','S','U']:return np.array_equal(a,b)
    return np.array_equal(a,b,equal_nan=True)

def main():
    DEST.mkdir(parents=True,exist_ok=True);rows=[];checked_values=0;checked_contexts=0
    source_records={r['patient']:r for r in map(json.loads,(ROOT/'qc/OSASUD/patient_signal_label_qc.jsonl').read_text().splitlines())}
    date_pattern=re.compile(r'(?<![0-9])(?:19|20)[0-9]{2}[-/][0-9]{1,2}[-/][0-9]{1,2}')
    identifier_pattern=re.compile(r'(?i)(?:patient.?name|date.?of.?birth|birth.?date|\bdob\b|first.?name|last.?name)')
    for src in sorted(SOURCE.glob('patient_*.h5'),key=lambda p:int(p.stem.split('_')[-1])):
        if shutil.disk_usage(ROOT).free<12*1024**3:raise OSError('Preserve 12GiB free')
        pid=src.stem.split('_')[-1];source_hash=sha256(src)
        assert source_hash==source_records[pid]['sha256'],'Frozen source differs from original registry'
        dst=DEST/src.name
        with h5py.File(src,'r') as a,h5py.File(dst,'w') as b:
            # Start a new file; no removed absolute timestamp bytes can remain.
            for k,v in a.attrs.items():
                if k=='column_name_map_json':
                    names=json.loads(v);names.pop('timestamp_datetime',None);names['time_since_record_start_ns']='elapsed nanoseconds from record start'
                    b.attrs[k]=json.dumps(names)
                else:b.attrs[k]=v
            for name in a:
                if name!='timestamp_ns':a.copy(name,b)
            original=a['timestamp_ns'][:];relative=original-original[0]
            assert relative[0]==0 and np.all(np.diff(relative)==np.diff(original))
            b.create_dataset('time_since_record_start_ns',data=relative,compression='gzip',compression_opts=1)
            b.attrs['time_reference']='record-relative elapsed nanoseconds; origin is record start, not Unix epoch'
            b.attrs['privacy_transform']='Removed absolute acquisition timestamps. Fresh HDF5 container; all signal, label, mask and window values preserved.'
            b.attrs['absolute_calendar_time_included']=False
        compared=0;dataset_names=[];metadata_fields=[]
        with h5py.File(src,'r') as a,h5py.File(dst,'r') as b:
            assert 'timestamp_ns' not in b and 'time_since_record_start_ns' in b
            assert np.array_equal(b['time_since_record_start_ns'][:],a['timestamp_ns'][:]-a['timestamp_ns'][0])
            def visit(name,obj):
                nonlocal compared
                for k,v in obj.attrs.items():
                    text=k+' '+str(v);assert not date_pattern.search(text) and not identifier_pattern.search(text)
                    metadata_fields.append(name+'@'+k)
                if isinstance(obj,h5py.Dataset):
                    dataset_names.append(name)
                    if name!='time_since_record_start_ns':
                        expected=a[name][()];actual=obj[()]
                        assert same_values(expected,actual),'Data changed: '+name
                        compared+=obj.size
                        if obj.dtype.kind in ['O','S','U']:
                            # Original event values are the only textual dataset.
                            for value in np.unique(obj.asstr()[:]):assert value in ['NONE','HYPOPNEA','APNEA-CENTRAL','APNEA-OBSTRUCTIVE','APNEA-MIXED']
            visit('',b);b.visititems(visit)
            assert not any(re.search(r'(?i)(calendar|birth|dob|first.?name|last.?name)',name) for name in dataset_names)
            for profile,key in [('strict_inference','strict_inference_start_seconds'),('masked_event_auxiliary','masked_event_auxiliary_start_seconds')]:
                length=len(b['project_event_auxiliary/'+key])
                for pos in sorted({0,length//2,length-1}):
                    orig=load_context(pid,pos,root=ROOT,profile=profile)
                    public=load_context(pid,pos,root=ROOT/'publication',profile=profile)
                    for field in ['signals','valid_mask','target_event_binary','target_event_subtype','target_event_binary_mask','target_sleepwake','target_sleepwake_mask','target_joint_mask']:
                        assert same_values(orig[field],public[field]),'Loader output changed: '+field
                    checked_contexts+=1
            native=load_native(pid,0,80,root=ROOT/'publication')
            assert 'timestamp_ns' not in native and native['time_since_record_start_ns'][0]==0
            assert np.array_equal(native['time_since_record_start_ns'],np.arange(80)*10**9)
        assert sha256(src)==source_hash,'Source file changed during publication'
        record={'dataset_id':'OSASUD','patient':pid,'source_path':str(src.relative_to(ROOT)).replace('\\','/'),'source_frozen_sha256':source_hash,
                'publication_path':str(dst.relative_to(ROOT)).replace('\\','/'),'publication_sha256':sha256(dst),'publication_bytes':dst.stat().st_size,
                'relative_time_field':'time_since_record_start_ns','absolute_calendar_time_included':False,
                'time_gaps_preserved':True,'signal_label_mask_and_window_values_unchanged':True,'all_non_time_dataset_values_compared':compared,
                'dataset_count':len(dataset_names),'attribute_count_scanned':len(metadata_fields),'privacy_checks_passed':True}
        checked_values+=compared;rows.append(record)
        MAP.write_text(''.join(json.dumps(r)+'\n' for r in rows),encoding='utf-8')
        print(json.dumps({'patient':pid,'publication_bytes':record['publication_bytes'],'all_checks':'passed'}),flush=True)
    result={'files':len(rows),'publication_bytes':sum(r['publication_bytes'] for r in rows),
            'non_time_dataset_values_compared':checked_values,'project_context_loader_comparisons':checked_contexts,
            'all_frozen_source_sha256_unchanged':True,'all_absolute_time_axes_removed':True,'new_containers_without_deleted_timestamp_payloads':True,
            'relative_time_gaps_exactly_preserved':True,'all_signal_label_mask_and_window_values_unchanged':True,
            'no_name_DOB_or_calendar_fields_found_in_publication_metadata':True,'all_checks_passed':True,
            'map':str(MAP.relative_to(ROOT)).replace('\\','/'),'source_HDF_unchanged':True,'training_performed':False}
    OUT.write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps(result),flush=True)

if __name__=='__main__':main()
