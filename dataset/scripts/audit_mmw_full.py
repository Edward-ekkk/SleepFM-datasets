"""Full waveform and monitor-numeric audit with independent MAT numeric decoding."""
import hashlib
import json
from pathlib import Path
import numpy as np
from scipy.io import loadmat
from stage_two_tier_payloads import REPO,dump,sha
from audit_guardian_native import independent_numeric_mat5
from mmw_reference_native_reader import read_mmw_reference_pair


def mask_runs(mask):
    edge=np.diff(np.r_[False,mask,False].astype(np.int8))
    return list(zip(np.flatnonzero(edge==1),np.flatnonzero(edge==-1)))


def main():
    out=REPO/'dataset/catalog/two_tier/round030';cache=REPO/'private_cache/two_tier_round030/MMW_REFERENCE'
    manifest=json.loads((out/'MMW_full_download_manifest.json').read_text('utf8'))
    assert len(manifest['files'])==96 and not manifest['holds']
    for f in manifest['files']:assert sha(REPO/f['cache_path'])==f['sha256']
    rows=[];numeric_fields=0
    for radar_path in sorted(cache.glob('VS*/*.mat')):
        if radar_path.stem.endswith('_Mindray'):continue
        reference_path=radar_path.with_name(radar_path.stem+'_Mindray.mat')
        r=read_mmw_reference_pair(radar_path,reference_path)
        independent_radar=independent_numeric_mat5(radar_path.read_bytes())
        independent_ref=independent_numeric_mat5(reference_path.read_bytes())
        direct_ref=loadmat(reference_path,simplify_cells=True)
        for name,values in independent_ref.items():
            assert np.array_equal(values,np.asarray(direct_ref[name]).squeeze(),equal_nan=True)
            numeric_fields+=1
        channels={};combined=hashlib.sha256()
        for name,data in r['signals'].items():
            y=np.asarray(data['values']);t=np.asarray(data['time_seconds']);fs=data['sampling_hz']
            expected=independent_radar['VitalSig'] if name=='radar_chest_displacement' else independent_ref[name]
            assert np.array_equal(y,expected,equal_nan=True)
            if name=='radar_chest_displacement':
                assert np.isclose(fs*float(independent_radar['T_frame']),1)
                numeric_fields+=2
            else:
                rate_key='Fs_ecg' if name.startswith('ecg_') else 'Fs_resp' if name=='respiration' else 'Fs_pleth'
                assert fs==float(independent_ref[rate_key])
            ok=np.isfinite(y);missing=mask_runs(~ok)
            identical=np.r_[False,(y[1:]==y[:-1])&np.isfinite(y[1:])&np.isfinite(y[:-1])]
            longest=max((b-a+1 for a,b in mask_runs(identical)),default=1)
            values_bytes=np.asarray(y,dtype='<f8').tobytes();combined.update(name.encode());combined.update(values_bytes)
            channels[name]={'samples':len(y),'sampling_hz':fs,'first_time_seconds':float(t[0]),'last_time_seconds':float(t[-1]),
              'finite_samples':int(ok.sum()),'missing_samples':int((~ok).sum()),
              'nominal_sample_support_seconds':len(y)/fs,'finite_sample_support_seconds':float(ok.sum()/fs),
              'time_nonpositive_steps':int((np.diff(t)<=0).sum()),'time_nonfinite_samples':int((~np.isfinite(t)).sum()),
              'min':float(y[ok].min()) if ok.any() else None,'max':float(y[ok].max()) if ok.any() else None,
              'negative_values':int((y<0).sum()),'longest_exact_constant_run_samples':int(longest),
              'missing_runs':[{'first_index':int(i),'stop_exclusive':int(j),'first_seconds':float(t[i]),
                               'nominal_support_seconds':float((j-i)/fs),'edge':bool(i==0 or j==len(y))} for i,j in missing],
              'whole_value_sha256':hashlib.sha256(values_bytes).hexdigest(),
              'independent_complete_numeric_decode_equal':True,'physical_calibration_verified':False,
              'declared_unit':data['declared_unit'],'time_basis':data['time_basis']}
        info=r['measurement_info'];old=info[0] in ['VS01','VS13','VS24']
        numerics={name:{'samples':int(np.asarray(v).size),'nonfinite_values':int((~np.isfinite(np.asarray(v))).sum()),
                        'independent_complete_numeric_decode_equal':True,'source_time_axis_present':False}
                  for name,v in r['monitor_numerics'].items()}
        rows.append({'record':radar_path.stem,'measurement_info':info,'reused_existing_pilot_record':old,
                     'channels':channels,'monitor_numerics':numerics,
                     'combined_signal_values_sha256':combined.hexdigest(),
                     'reference_channels_equal_nominal_lengths':len({round(x['nominal_sample_support_seconds'],9) for name,x in channels.items() if name!='radar_chest_displacement'})==1,
                     'clinical_sleep_events_available':False,'cross_device_time_alignment_independently_verified':False})
    assert len(rows)==48
    groups=[]
    for i,a in enumerate(rows):
        for b in rows[i+1:]:
            if a['combined_signal_values_sha256']==b['combined_signal_values_sha256']:groups.append([a['record'],b['record']])
    channel_dups=[]
    for name in rows[0]['channels']:
        seen={}
        for row in rows:
            h=row['channels'][name]['whole_value_sha256']
            if h in seen:channel_dups.append({'channel':name,'records':[seen[h],row['record']]})
            else:seen[h]=row['record']
    report={'status':'COMPLETE_FULL48_PARTIAL_NATIVE_AUDIT','participants':24,'paired_condition_records':48,
        'new_participants_acquired':21,'new_paired_conditions_acquired':42,'existing_pilot_records_reused':6,
        'MAT_original_files':96,'whole_waveform_arrays_independently_decoded':48*6,
        'top_level_numeric_fields_independently_decoded':numeric_fields,'records':rows,
        'whole_combined_value_duplicate_pairs':groups,'same_channel_whole_value_duplicate_pairs':channel_dups,
        'MAT_numeric_decode_scope':'All top-level real-double waveform, scalar sampling and monitor variables; nested Radar struct and cell MeasurementInfo read by SciPy, not independently decoded.',
        'PPG_is_not_SpO2':True,'apnea_condition_is_not_manual_event_boundaries':True,
        'full_training_dedup_completed':False,'clinical_supervised_windows':None,
        'strict_training_nights_added':0,'existing_1475_repairs':0,'new_TimeBase_evaluations':0}
    dump(out/'MMW_full_native_audit.json',report)
    print(json.dumps({'status':report['status'],'paired_records':len(rows),'new_records':42,'reused':6,
                      'whole_duplicate_pairs':groups,'same_channel_duplicate_pairs':len(channel_dups),
                      'records_with_any_missing_values':sum(any(c['missing_samples'] for c in row['channels'].values()) for row in rows),
                      'records_with_unequal_reference_duration':sum(not row['reference_channels_equal_nominal_lengths'] for row in rows)}),flush=True)


if __name__=='__main__':main()
