"""Complete native arrays independently decoded; quality labels mapped to original sheet cells."""
import collections,hashlib,json,re,struct,zlib
from pathlib import Path,PurePosixPath
import numpy as np
import openpyxl
from stage_two_tier_payloads import REPO,dump,sha
from guardian_native_reader import read_guardian_bytes,read_guardian_ecg_peaks,SIGNALS

def element(data,offset):
    raw=struct.unpack_from('<I',data,offset)[0];small=raw>>16
    if small:
        if small>4:raise ValueError('Invalid small MAT element')
        return raw&65535,data[offset+4:offset+4+small],offset+8
    kind,size=struct.unpack_from('<II',data,offset)
    end=offset+8+size
    if end>len(data):raise ValueError('Truncated MAT element')
    return kind,data[offset+8:end],end+(0 if kind==15 else (-size)%8)

def independent_numeric_mat5(body):
    if body[126:128]!=b'IM':raise ValueError('Unsupported MAT endianness')
    result={}
    def matrix(data):
        kind,flags,p=element(data,0);assert kind==6
        code=struct.unpack_from('<I',flags)[0]
        kind,dims,p=element(data,p);assert kind==5
        shape=struct.unpack('<'+'i'*(len(dims)//4),dims)
        kind,name,p=element(data,p);assert kind==1
        name=name.decode('ascii')
        if code&255!=6:return # Only real-double top-level numeric variables, not metadata cells.
        if code&0x800:raise ValueError('Complex double not supported in audit')
        kind,values,p=element(data,p)
        # MATLAB may store an mxDOUBLE scalar with a compact integer mi-type (Fs=500).
        types={1:'i1',2:'u1',3:'<i2',4:'<u2',5:'<i4',6:'<u4',7:'<f4',9:'<f8',12:'<i8',13:'<u8'}
        if kind not in types:raise ValueError('Unsupported numeric MAT storage type')
        dtype=np.dtype(types[kind]);assert len(values)==int(np.prod(shape))*dtype.itemsize
        assert p==len(data)
        result[name]=np.frombuffer(values,dtype=dtype).astype(np.float64).reshape(shape,order='F').squeeze()
    p=128
    while p<len(body):
        kind,payload,p=element(body,p)
        if kind==15:
            raw=zlib.decompress(payload);kind,inner,end=element(raw,0);assert kind==14 and end==len(raw);matrix(inner)
        elif kind==14:matrix(payload)
        else:raise ValueError('Unexpected top-level MAT element')
    return result

def read_quality(path,inventory):
    workbook=openpyxl.load_workbook(path,read_only=True,data_only=False);rows=[];seen=set()
    members=[m['name'] for m in inventory['members'] if m['name'].endswith('.mat')]
    for sheet in workbook:
        assert sheet['A1'].value=='Time' and sheet['H1'].value=='Breathing'
        person=int(re.fullmatch(r'Person (\d+)',sheet.title).group(1))
        for rownum,values in enumerate(sheet.iter_rows(min_row=2,values_only=True),start=2):
            stamp=values[0]
            if stamp is None:continue
            if not isinstance(stamp,str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2}',stamp):raise ValueError('Unmapped nonempty quality-table row')
            grade=values[7];assert grade in ['A','B','C'] and sheet.cell(rownum,8).data_type=='s'
            matches=[m for m in members if PurePosixPath(m).name==f'DATASET_{stamp}_Person {person}.mat'];assert len(matches)==1
            key=(person,stamp);assert key not in seen;seen.add(key)
            rows.append({'person':person,'timestamp_text':stamp,'member':matches[0],'breathing_quality':grade,
                'source_sheet':sheet.title,'source_time_cell':f'A{rownum}','source_grade_cell':f'H{rownum}',
                'scenario_literal':values[13] if len(values)>13 else None,'scenario_detail_literal':values[14] if len(values)>14 else None,
                'not_inferred_from_overall_quality_formulas':True})
    assert len(rows)==len(members)
    return {'rows':rows,'matched_record_count':len(rows),'breathing_quality_counts':dict(collections.Counter(r['breathing_quality'] for r in rows)),
            'source_sha256':sha(path),'workbook_modified':False,'all_ratings_are_literal_cells':True}

def main():
    out=REPO/'dataset/catalog/two_tier/round022';m=json.loads((out/'GUARDIAN_download_manifest.json').read_text('utf8'));inv=json.loads((out/'GUARDIAN_archive_inventory.json').read_text('utf8'))
    lookup={f['member']:f for f in m['files']};q=read_quality(REPO/lookup['overview_and_rating.xlsx']['cache_path'],inv);dump(out/'GUARDIAN_quality_table_audit.json',q)
    rows=[];hashes=collections.defaultdict(list)
    for f in m['files']:
        if not f['member'].endswith('.mat'):continue
        p=REPO/f['cache_path'];assert sha(p)==f['sha256'];body=p.read_bytes();r=read_guardian_bytes(body,p.name);ind=independent_numeric_mat5(body)
        assert set(ind)==set(SIGNALS)|{'Fs'} and float(ind['Fs'])==r['sampling_hz']
        signals=[]
        for name,v in r['signals'].items():
            assert np.array_equal(v,ind[name],equal_nan=True);finite=np.isfinite(v);h=hashlib.sha256(v.astype('<f8').tobytes()).hexdigest();hashes[(name,h)].append(p.name)
            edges=np.r_[0,np.flatnonzero(v[1:]!=v[:-1])+1,len(v)]
            signals.append({'name':name,'samples':len(v),'finite_fraction':float(finite.mean()),'min_source_units':float(v[finite].min()) if finite.any() else None,
                'max_source_units':float(v[finite].max()) if finite.any() else None,'longest_equal_value_run_samples':int(np.max(np.diff(edges))),'full_values_sha256':h})
        quality=next(x for x in q['rows'] if x['member']==f['member']);stamp=r['measurement_info'][0]
        peakmember=str(PurePosixPath(f['member']).parent/('Peak_'+stamp+'.csv'));pf=lookup[peakmember];pp=REPO/pf['cache_path'];assert sha(pp)==pf['sha256']
        peaks=read_guardian_ecg_peaks(pp.read_bytes())['source_sample_positions'];finite=np.isfinite(peaks)
        row={'member':f['member'],'source_sha256':f['sha256'],'person':quality['person'],'sampling_hz':r['sampling_hz'],'samples':r['samples'],
            'nominal_duration_seconds':r['nominal_duration_seconds'],'independent_complete_MAT_numeric_decode_equal':True,'signals':signals,'quality':quality,
            'ECG_annotation_rows':len(peaks),'ECG_missing_values':int(np.sum(~finite)),'ECG_noninteger_finite_positions':int(np.sum(peaks[finite]!=np.rint(peaks[finite]))),
            'ECG_positions_outside1_to_N':int(np.sum(finite&((peaks<1)|(peaks>r['samples'])))),
            'ECG_index_base_independently_verified':False,'respiratory_event_windows':0,'TimeBase_training_ready':False}
        rows.append(row);print(json.dumps({'person':row['person'],'Fs':row['sampling_hz'],'seconds':row['nominal_duration_seconds'],'breathing_quality':quality['breathing_quality']}),flush=True)
    result={'status':'COMPLETE_FIXED3_NATIVE_PILOT_PARTIAL_ONLY','records':rows,'native_records_acquired':len(rows),'participants_acquired':len(set(r['person'] for r in rows)),
        'released_quality_rows_reviewed':len(q['rows']),'release_quality_counts':q['breathing_quality_counts'],
        'same_channel_full_value_duplicate_groups':[{'channel':key[0],'records':value} for key,value in hashes.items() if len(value)>1],
        'all_six_native_arrays_independently_decoded':True,'physical_voltage_or_flow_calibration_verified':False,
        'source_sampling_rate_must_override_general_paper_2000Hz':True,'full_training_dedup_completed':False,
        'strict_training_nights_added':0,'clinical_supervision_windows_added':0,'new_TimeBase_inference':0}
    dump(out/'GUARDIAN_native_audit.json',result)

if __name__=='__main__':main()
