"""Stream the complete GUARDIAN ZIP; preserve every record's rate, quality and caveats."""
import collections,hashlib,json,re,zipfile
from pathlib import PurePosixPath
import numpy as np
from stage_two_tier_payloads import REPO,dump,sha
from guardian_native_reader import read_guardian_bytes,read_guardian_ecg_peaks,SIGNALS
from audit_guardian_native import independent_numeric_mat5

def main():
    out=REPO/'dataset/catalog/two_tier/round022';m=json.loads((out/'GUARDIAN_full_download_manifest.json').read_text('utf8'))
    assert m['status']=='COMPLETE_OFFICIAL_FULL_ARCHIVE_MD5_VERIFIED';f=m['files'][0];path=REPO/f['cache_path'];assert sha(path)==f['sha256']
    q=json.loads((out/'GUARDIAN_quality_table_audit.json').read_text('utf8'));quality={r['member']:r for r in q['rows']}
    pilot=json.loads((out/'GUARDIAN_download_manifest.json').read_text('utf8'));pilot_hash={f['member']:f['sha256'] for f in pilot['files']}
    rows=[];errors=[];member_hashes=[];channels=collections.defaultdict(list);joint=collections.defaultdict(list)
    with zipfile.ZipFile(path) as z:
        names=sorted(x.filename for x in z.infolist() if not x.is_dir())
        for i,name in enumerate(names):
            body=z.read(name);digest=hashlib.sha256(body).hexdigest();info=z.getinfo(name)
            if name in pilot_hash:assert digest==pilot_hash[name]
            member_hashes.append({'member':name,'bytes':len(body),'sha256':digest,'member_crc32':info.CRC,'complete_member_crc_verified':True})
            if not name.endswith('.mat'):continue
            try:
                r=read_guardian_bytes(body,PurePosixPath(name).name);ind=independent_numeric_mat5(body)
                assert set(ind)==set(SIGNALS)|{'Fs'} and float(ind['Fs'])==r['sampling_hz']
                signals=[];full=hashlib.sha256()
                for signal,v in r['signals'].items():
                    assert np.array_equal(v,ind[signal],equal_nan=True);finite=np.isfinite(v);vbytes=v.astype('<f8').tobytes();h=hashlib.sha256(vbytes).hexdigest();full.update(vbytes)
                    channels[(signal,r['sampling_hz'],h)].append(name)
                    boundaries=np.r_[0,np.flatnonzero(v[1:]!=v[:-1])+1,len(v)];longest=int(np.max(np.diff(boundaries)))
                    signals.append({'name':signal,'samples':len(v),'finite_fraction':float(finite.mean()),'minimum_source_units':float(v[finite].min()) if finite.any() else None,
                        'maximum_source_units':float(v[finite].max()) if finite.any() else None,'longest_equal_value_run_samples':longest,'full_values_sha256':h})
                peakname=str(PurePosixPath(name).parent/('Peak_'+r['measurement_info'][0]+'.csv'))
                annotation=read_guardian_ecg_peaks(z.read(peakname));v=annotation['source_sample_positions'];finite=np.isfinite(v)
                row={'member':name,'source_member_sha256':digest,'person':quality[name]['person'],'measurement_info':r['measurement_info'],
                    'sampling_hz':r['sampling_hz'],'samples':r['samples'],'nominal_duration_seconds':r['nominal_duration_seconds'],
                    'pcg_samples':r['channel_sample_counts']['pcg_audio'],'pcg_alignment_requires_review':r['pcg_alignment_requires_review'],
                    'pcg_shorter_than_core_samples':r['samples']-r['channel_sample_counts']['pcg_audio'],
                    'original_ECG_annotation_headers':annotation['source_column_headers'],
                    'signals':signals,'author_breathing_quality':quality[name]['breathing_quality'],'quality_cell':quality[name]['source_sheet']+'!'+quality[name]['source_grade_cell'],
                    'scenario_literal':quality[name]['scenario_literal'],'independent_complete_numeric_MAT_decode_equal':True,
                    'ECG_annotation_rows':len(v),'ECG_missing_values':int(np.sum(~finite)),
                    'ECG_noninteger_positions':int(np.sum(v[finite]!=np.rint(v[finite]))),'ECG_positions_outside1_to_N':int(np.sum(finite&((v<1)|(v>r['samples'])))),
                    'ECG_index_base_independently_verified':False,'full_six_signal_values_sha256':full.hexdigest()}
                rows.append(row);joint[(r['sampling_hz'],full.hexdigest())].append(name)
            except Exception as exc:errors.append({'member':name,'status':'HOLD','exception':type(exc).__name__,'message':str(exc)})
            if len(rows)%30==0:print('GUARDIAN_AUDITED',len(rows),'HOLD',len(errors),flush=True)
    dump(out/'GUARDIAN_complete_member_hashes.json',{'members':member_hashes,'parent_publisher_MD5_verified':True,
         'pilot_members_identical_in_full_archive':True,'all_complete_member_CRCs_verified':True})
    result={'status':'COMPLETE_FULL_RELEASE_NUMERIC_AUDIT' if not errors else 'PARTIAL_NUMERIC_AUDIT_WITH_EXPLICIT_HOLDS',
        'records_acquired':len(quality),'records_numerically_audited':len(rows),'participants_in_release':len(set(r['person'] for r in quality.values())),
        'records':rows,'errors':errors,'sampling_rate_record_counts':dict(collections.Counter(r['sampling_hz'] for r in rows)),
        'author_breathing_quality_counts':dict(collections.Counter(r['author_breathing_quality'] for r in rows)),
        'whole_six_signal_duplicate_groups':[v for v in joint.values() if len(v)>1],
        'same_channel_value_duplicates':[{'channel':k[0],'sampling_hz':k[1],'members':v} for k,v in channels.items() if len(v)>1],
        'nominal_record_hours_with_any_duplicates':sum(r['nominal_duration_seconds'] for r in rows)/3600,
        'all_original_files_retained_unchanged':True,'physical_voltage_or_flow_calibration_verified':False,
        'full_training_or_person_cross_cohort_dedup_completed':False,'strict_training_nights_added':0,'new_TimeBase_inference':0}
    dump(out/'GUARDIAN_full_release_audit.json',result)
    print(json.dumps({k:v for k,v in result.items() if k not in ['records','errors','same_channel_value_duplicates','whole_six_signal_duplicate_groups']}))
    print('ERROR_COUNTS',dict(collections.Counter((e['exception']+': '+e['message']) for e in errors)))

if __name__=='__main__':main()
