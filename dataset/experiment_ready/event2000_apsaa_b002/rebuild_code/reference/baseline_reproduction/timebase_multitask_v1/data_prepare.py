"""Materialize small multitask indices/labels; reuse all existing signal arrays.

No external-cohort outcomes and no SHHS2 event/sleep/XML labels are decoded.
Run with ``python -m timebase_multitask_v1.data_prepare --run CAMPAIGN``.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
import math
import os
from pathlib import Path
import shutil
import time

import h5py
import numpy as np

from .data import (CHANNELS, FS, INPUT_SECONDS, TARGET_START, TARGET_SECONDS, TRIM_SECONDS,
                   FIT_ROLES, CP_ROLES, TASKS, read, sha, digest, verify_file, signature,
                   verify_signature, canonical_person, assign_roles, check_duplicate_sources,
                   make_plan, make_targets, binary_anchor)

B = Path('/mnt/data1/workspaces/yimiao/sleep/Baseline/baseline_reproduction')
T = Path('/mnt/data1/workspaces/yimiao/sleep/sah')
DEFAULTS = dict(
    timebase_manifest=str(T/'results_timebase_shhs1_cleanlab_v1/shhs1_cleanlab_s42_retry/freeze/manifest.json'),
    baseline_input_binding=str(B/'runs/baseline_smallcnn_eventcount_cp_v1_20261113/INPUT_BINDING.json'),
    prior_probability_run=str(B/'runs/patient_confidence_smallcnn_snapshot4_v1_20261114'),
    timebase_cache_dir=str(T/'data/timebase_nsrr_driven_cache_v1'),
    calibration_salt='timebase_multitask_v1_cal_seed42')

CONTRACT = dict(
    schema='timebase_multitask_data_v1', input_channels=list(CHANNELS), sampling_rate=32,
    signal_adapter_version=2,
    input_seconds=80, central_target_interval=[40,50], stride_seconds=10,
    observation_offset_seconds=900, end_trim_seconds=900, source_signal_already_trimmed=True,
    signal_source='existing_TimeBase_HDF_or_exact_existing_memmap_no_rewrite',
    flow_correction='diagnosed_AUX_NEWAIR_new_air_preempting_verified_thermal_AIRFLOW_only; zero_copy_overlay_and_recompute_all_moments; same_named_duplicate_AIRFLOW_requires_exact_array_equivalence',
    spo2_resampling='TimeBase_HDF_zero_order_hold; baseline_polyphase_QC_is_conservative_input_filter',
    input_qc='entire_80s_input_in_shared_signal_only_QC_and_existing_HDF_validity',
    target_clock='original_EDF_seconds; shared_labels_not_shifted; signal_index=absolute_second-900',
    supervised_event='audited_3pct_or_arousal_dense_known_sleep_only; unknown=-1',
    anchor='any_five_contiguous_positive_seconds_in_central_ten; decisive_unknown=-1',
    anchor_is_old_HDF_label=False, old_single_task_preserved=True,
    boundary='floor_original_XML_event_start_or_end_into_1s_bin; original_source_index_preserved_for_audit',
    boundary_scope='auxiliary_supervision_only; no_change_to_point_decoder',
    prediction_point='independent_connected_event_count_min10_gap0_predicted_sleep_at_onset / predicted_TST_hours',
    night_scope='only_predicted_central_QC_valid_seconds; no_imputed_trimmed_sleep',
    split='original_SHHS1_train_hash_10pct_VAL_CAL; original_val_to_VAL_SELECT; all_raw_SHHS2_people_excluded',
    SHHS2_policy='125_existing_confidence_patients_signals_and_QC_only_no_outcomes_or_target_arrays',
    external_policy='other_cohorts_remain_sealed; do_not_open_signals_or_annotations',
    normalization='unchanged_TimeBase_record_robust95_v1_on_retained_HDF; SpO2_div100_clip',
    duplicate_policy='reject_any_READY_EDF_or_original_physical_array_SHA_duplicate_across_all_roles',
    minimum_free_bytes=80*1024**3)


class Excluded(Exception):
    """Prespecified missing/unusable source; retain its assigned role in manifest."""


def write(path, value, immutable=False):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if immutable and path.exists():
        if read(path) != value:
            raise ValueError('IMMUTABLE_DATA_ARTIFACT_CHANGED:' + str(path))
        return
    temporary = path.with_name(path.name+f'.{os.getpid()}.pending')
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    temporary.replace(path)


def write_npz(path, **arrays):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        with np.load(path, allow_pickle=False) as old:
            if set(old.files) != set(arrays) or any(not np.array_equal(old[k],v) for k,v in arrays.items()):
                raise ValueError('IMMUTABLE_LABEL_OR_INDEX_CHANGED:' + str(path))
        return
    temporary = path.with_name(path.name+f'.{os.getpid()}.pending.npz')
    np.savez_compressed(temporary, **arrays)
    temporary.replace(path)


def normalization_spec():
    # Exact frozen nsrr_dataset.py metadata, so existing tiny sidecars are reused.
    return {
        'method':'driven_record_robust95_v1','version':1,
        'source_url':'https://github.com/LCSB-SCG/DRIVEN/blob/dce8bfadd05d249ca7b55fa5d2d1974b52ba35ec/create_hdf5_from_psg/gen_img_complete.m',
        'source_commit':'dce8bfadd05d249ca7b55fa5d2d1974b52ba35ec',
        'record_scope':'existing_retained_resampled_hdf5_record', 'channels':list(CHANNELS),
        'quality_mask':'strict_optional_shared_mask_missing_allowed_only_if_not_required',
        'statistics_mask':'quality_valid_and_all_channels_finite_after_float32_conversion',
        'robust_fraction':.95,'ddof':1,'epsilon':1e-6,
        'selection':'stable_smallest_absolute_deviation_from_initial_record_mean',
        'small_sample_policy':'retain_at_least_two_if_available; empty_mean0_std1; singleton_meanvalue_std1',
        'spo2':{'scale':.01,'clip':[0.,1.]}, 'application':'dataset_before_augmentation',
        'global_transform':'identity_already_normalized_in_dataset',
        'mean':[0.,0.,0.,0.], 'std':[1.,1.,1.,1.]}


def moments(values):
    values = np.asarray(values, np.float64)
    if not np.isfinite(values).all():
        raise ValueError('NORMALIZATION_INPUT_NOT_FINITE')
    if not len(values):
        return 0.,1.
    if len(values)==1:
        return float(values[0]),1.
    keep = max(2,int(math.floor(.95*len(values))))
    order = np.argsort(np.abs(values-values.mean()),kind='stable')
    selected = values[order[:keep]]
    return float(selected.mean()),max(float(selected.std(ddof=1)),1e-6)


def _source_stamps(meta):
    """Verify the previously content-hashed raw/XML sources as opaque files only."""
    for item in meta['source_files_provenance'].values():
        p=Path(item['path'])
        if not p.is_file():
            raise Excluded('RAW_PROVENANCE_SOURCE_UNAVAILABLE')
        stat=p.stat()
        if stat.st_size != item['stamp']['bytes'] or stat.st_mtime_ns != item['stamp']['mtime_ns']:
            raise ValueError('ORIGINAL_PROVENANCE_FILE_CHANGED:' + str(p))
        if not isinstance(item.get('sha256'),str) or len(item['sha256'])!=64:
            raise ValueError('ORIGINAL_PROVENANCE_CONTENT_HASH_MISSING')
    raw=Path(meta['raw_path'])
    if not raw.is_file():
        raise Excluded('SHARED_PHYSICAL_SIGNAL_UNAVAILABLE')
    stat=raw.stat()
    if stat.st_size != meta['raw_stamp']['bytes'] or stat.st_mtime_ns != meta['raw_stamp']['mtime_ns']:
        raise ValueError('SHARED_PHYSICAL_SIGNAL_CHANGED')


def inspect_signal(hdf_signature, meta, cache_dir, record_id):
    """Reuse exact cache and assert source identity, trim, channel and scale contract."""
    verify_signature(hdf_signature)
    cache_dir=Path(cache_dir)
    cache_key=digest(['nsrr-binary-window-record-driven-v1',hdf_signature,list(CHANNELS)])
    cache_path=cache_dir/('signal_'+cache_key+'.npy')
    norm_key=digest([hdf_signature,normalization_spec()])
    norm_path=cache_dir/('normalization_'+norm_key+'.json')
    normalization=None
    if norm_path.is_file():
        value=read(norm_path)
        if value.get('cache_key')!=norm_key:
            raise ValueError('TIMEBASE_NORMALIZATION_CACHE_KEY_MISMATCH')
        normalization=dict(mean=value['mean'],std=value['std'])
    raw=np.load(meta['raw_path'],mmap_mode='r',allow_pickle=False)
    seconds=float(meta['recording_seconds'])
    if raw.dtype!=np.float32 or raw.shape!=(4,round(seconds*FS)):
        raise ValueError('SHARED_PHYSICAL_SIGNAL_SCHEMA_MISMATCH')
    with h5py.File(hdf_signature['path'],'r') as f:
        info=f['info'].attrs
        if (str(info['subject_id'])!=record_id or float(info['target_fs'])!=FS or
                float(info.get('trim_seconds',-1))!=TRIM_SECONDS or
                json.loads(info['canonical_channels_json'])!=list(CHANNELS)):
            raise ValueError('TIMEBASE_HDF_IDENTITY_CHANNEL_OR_TRIM_MISMATCH')
        n=len(f[CHANNELS[0]+'/signal_samples'])
        if n%FS or abs(n/FS-(seconds-2*TRIM_SECONDS))>1/FS:
            raise ValueError('TIMEBASE_HDF_TO_EDF_TIMELINE_MISMATCH')
        quality=f.get('quality/valid_samples')
        required=any(bool(a.get('requires_valid_samples',False)) for a in (f.attrs,info))
        if quality is None:
            if required:
                raise ValueError('DECLARED_TIMEBASE_QUALITY_MASK_MISSING')
            valid=np.ones(n,bool)
        else:
            if quality.shape!=(n,) or quality.dtype.kind!='b':
                raise ValueError('TIMEBASE_QUALITY_MASK_SCHEMA')
            valid=quality[:]
        # No label dataset is opened, including when record_id is SHHS2.
        signals=[]
        stored_signals=[]
        flow_override=None
        flow_identity_equivalence=None
        for k,name in enumerate(CHANNELS):
            group=f[name]
            if float(group.attrs['target_fs'])!=FS or group['signal_samples'].shape!=(n,):
                raise ValueError('TIMEBASE_CHANNEL_GRID_MISMATCH')
            x=np.asarray(group['signal_samples'][:],np.float32)
            stored_signals.append(x)
            raw_channel=(1,0,2,3)[k]
            expected=meta['channels'][raw_channel]
            source_name=str(group.attrs['source_channel_name'])
            source_index=int(group.attrs['source_channel_index'])
            identity_matches=source_index==expected['index'] and source_name==expected['name']
            if not identity_matches:
                old_alias=source_name.strip().upper()
                if (name!='Flow' or old_alias not in {'AUX','NEWAIR','NEW AIR','AIRFLOW'} or
                        expected['name'].strip().upper()!='AIRFLOW' or
                        expected.get('sensor_type')!='thermal_oronasal' or
                        expected.get('role')!='airflow' or meta.get('thermal_path') is not None):
                    raise ValueError('TIMEBASE_CHANNEL_SOURCE_IDENTITY_MISMATCH')
                verify_file(meta['raw_path'],meta['raw_sha256'])
                proof=dict(raw_path=meta['raw_path'],raw_sha256=meta['raw_sha256'],
                    raw_signature=signature(meta['raw_path']),raw_channel=1,
                    original_name=source_name,original_index=source_index,
                    approved_name=expected['name'],approved_index=expected['index'],
                    sensor_type=expected['sensor_type'],source_fs=expected['source_fs'],
                    original_EDF_sha256=meta['source_files_provenance']['edf']['sha256'],
                    raw_time_origin_seconds=0,observation_offset_seconds=TRIM_SECONDS,
                    waveform_copied=False)
                approved=np.asarray(raw[1,TRIM_SECONDS*FS:-TRIM_SECONDS*FS],np.float32)
                if old_alias=='AIRFLOW':
                    if not np.array_equal(x,approved):
                        raise ValueError('UNEXPLAINED_SAME_NAMED_FLOW_DIFFERENCE')
                    flow_identity_equivalence=dict(**proof,
                        reason='same_named_AIRFLOW_duplicate_index_exact_retained_array',
                        retained_arrays_exactly_equal=True,normalization_changed=False)
                else:
                    # The three diagnosed alias classes are repaired using the
                    # verified physical channel, not an approximate comparison.
                    flow_override=dict(**proof,reason='legacy_flow_alias_preempted_verified_thermal_AIRFLOW')
                    x=approved
                    normalization=None
            valid &= np.isfinite(x)
            signals.append(x)
            if name!='SpO2' and not np.array_equal(x,raw[raw_channel,TRIM_SECONDS*FS:-TRIM_SECONDS*FS]):
                raise ValueError('TIMEBASE_RESPIRATORY_SIGNAL_DIFFERS_FROM_VERIFIED_EDF:' + record_id)
            if name=='SpO2' and str(group.attrs.get('resampling_method',''))!='zero_order_hold':
                raise ValueError('TIMEBASE_SPO2_ZERO_ORDER_HOLD_REQUIRED')
        if normalization is None:
            pairs=[moments(signals[k][valid]) if k!=1 else (0.,1.) for k in range(4)]
            normalization=dict(mean=[p[0] for p in pairs],std=[p[1] for p in pairs])
        mean,std=np.asarray(normalization['mean']),np.asarray(normalization['std'])
        if (mean.shape!=(4,) or std.shape!=(4,) or not np.isfinite(mean).all() or
                not np.isfinite(std).all() or np.any(std<=0) or mean[1]!=0 or std[1]!=1):
            raise ValueError('INVALID_FROZEN_TIMEBASE_NORMALIZATION')
        if cache_path.is_file():
            cached=np.load(cache_path,mmap_mode='r',allow_pickle=False)
            if cached.shape!=(4,n) or cached.dtype!=np.float32:
                raise ValueError('TIMEBASE_SIGNAL_CACHE_SCHEMA_CHANGED')
            # Compare whole arrays, not just filenames: cache corruption must fail admission.
            if any(not np.array_equal(cached[k],stored_signals[k],equal_nan=True) for k in range(4)):
                raise ValueError('TIMEBASE_SIGNAL_CACHE_CONTENT_MISMATCH')
            signal_path,signal_format=cache_path,'memmap'
        else:
            signal_path,signal_format=Path(hdf_signature['path']),'hdf5'
    verify_signature(hdf_signature)
    return dict(signal_path=str(signal_path),signal_format=signal_format,
                signal_signature=signature(signal_path),signal_seconds=n//FS,
                normalization=normalization,normalization_reused=norm_path.is_file() and flow_override is None,
                flow_override=flow_override,
                flow_identity_equivalence=flow_identity_equivalence,
                signal_valid_seconds=valid.reshape(-1,FS).all(1))


def prepare_record(base_row, hdf_signature, role, output, cache_dir):
    record=base_row['record_id']
    person=canonical_person(record)
    if base_row.get('person_id')!=person:
        raise ValueError('SOURCE_PERSON_IDENTITY_MISMATCH')
    verify_file(base_row['prepared_path'],base_row['prepared_sha256'])
    meta=read(base_row['prepared_path'])
    if meta['record_id']!=record or meta['person_id']!=person or meta.get('status')!='READY':
        raise ValueError('PREPARED_IDENTITY_OR_STATUS_MISMATCH')
    cp=role in CP_ROLES
    if cp and (meta.get('event_arrays_read') is not False or meta.get('sleep_arrays_read') is not False or
               meta.get('events_json_read') is not False or meta.get('dense_labels_path') is not None):
        raise ValueError('CP_SIGNAL_ONLY_METADATA_REQUIRED')
    _source_stamps(meta)
    verify_file(meta['starts_path'],meta['starts_sha256'])
    with np.load(meta['starts_path'],allow_pickle=False) as z:
        starts=z['starts'].copy()
    inspected=inspect_signal(hdf_signature,meta,cache_dir,record)
    local_valid=inspected.pop('signal_valid_seconds')
    input_starts,valid=make_plan(meta['recording_seconds'],inspected['signal_seconds'],starts,
                                signal_valid_seconds=local_valid)
    if not len(input_starts):
        raise Excluded('NO_COMPLETE_QC_VALID_80_SECOND_INPUTS')
    target_path=None
    class_counts={task:[0,0] for task in TASKS}
    boundary_audit=None
    supervised_starts=np.empty(0,np.int64)
    source_pins={base_row['prepared_path']:base_row['prepared_sha256'],meta['starts_path']:meta['starts_sha256']}
    if inspected.get('flow_override') is not None or inspected.get('flow_identity_equivalence') is not None:
        source_pins[meta['raw_path']]=meta['raw_sha256']
    if not cp:
        verify_file(meta['dense_labels_path'],meta['dense_labels_sha256'])
        verify_file(meta['decisions_path'],meta['decisions_sha256'])
        with np.load(meta['dense_labels_path'],allow_pickle=False) as z:
            if not np.array_equal(z['starts'],starts):
                raise ValueError('DENSE_LABELS_AND_SIGNAL_ONLY_STARTS_DISAGREE')
            targets,boundary_audit=make_targets(starts,z['event'],z['sleep'],read(meta['decisions_path']),meta['recording_seconds'])
        centers=input_starts[:,None]+TARGET_START+np.arange(TARGET_SECONDS)
        windows={key:values[centers] for key,values in targets.items()}
        windows['anchor']=binary_anchor(windows['event'])
        # Common pool for the single-task pair and multitask variant. Auxiliary
        # boundaries cannot admit a window lacking all common-head supervision.
        supervised=((windows['event']>=0).any(1) | (windows['sleep']>=0).any(1) |
                    (windows['anchor']>=0))
        for key,values in windows.items():
            known=(values>=0) & (supervised if key=='anchor' else supervised[:,None])
            class_counts[key]=np.bincount(values[known],minlength=2).tolist()
        supervised_starts=input_starts[supervised]
        target_path=output/'prepared'/(record+'.targets.npz')
        write_npz(target_path,**targets)
        source_pins.update({meta['dense_labels_path']:meta['dense_labels_sha256'],meta['decisions_path']:meta['decisions_sha256']})
    plan_path=output/'prepared'/(record+'.plan.npz')
    write_npz(plan_path,input_starts=input_starts,valid=valid,supervised_starts=supervised_starts)
    covered=int(valid.sum())
    row=dict(record_id=record,person_id=person,canonical_person_id=person,cohort=record.split('-')[0],
             analysis_role=role,status='READY',fitting_prohibited=cp,
             recording_seconds=float(meta['recording_seconds']),observation_offset=TRIM_SECONDS,
             source_hdf_signature=hdf_signature,**inspected,
             input_windows=len(input_starts),supervised_windows=len(supervised_starts),
             all_common_targets_unknown_windows=len(input_starts)-len(supervised_starts) if not cp else None,
             input_plan_path=str(plan_path),input_plan_sha256=sha(plan_path),
             targets_path=str(target_path) if target_path else None,targets_sha256=sha(target_path) if target_path else None,
             eligible=not cp and covered>=14400 and covered/meta['recording_seconds']>=.90,
             night_coverage_eligible=covered>=14400 and covered/meta['recording_seconds']>=.90,
             cp_eligible=cp,
             train_eligible=role=='train' and len(supervised_starts)>0,
             coverage=covered/meta['recording_seconds'],covered_seconds=covered,
             class_counts=class_counts,boundary_audit=boundary_audit,
             source_edf_sha256=meta['source_files_provenance']['edf']['sha256'],source_raw_sha256=meta['raw_sha256'],
             source_pins=source_pins,SHHS2_labels_decoded=False,signal_arrays_copied=False)
    if not cp:
        ahi=base_row.get('official_AHI')
        if ahi is None or not math.isfinite(float(ahi)) or float(ahi)<0:
            raise Excluded('NO_VALID_DEVELOPMENT_REFERENCE_AHI')
        row.update(official_AHI=float(ahi),label=sum(float(ahi)>=x for x in (5,15,30)))
    return row


def verify_prepared(output, require_admission=True):
    output=Path(output)
    binding=read(output/'SOURCE_BINDING.json')
    for path,value in binding['pins'].items():
        verify_file(path,value)
    manifest=read(output/'MANIFEST.json')
    if require_admission:
        admission=read(output/'PREPARATION_ADMISSION.json')
        if admission.get('status')!='PASSED' or admission['manifest_sha256']!=sha(output/'MANIFEST.json'):
            raise ValueError('CURRENT_COMPLETE_DATA_ADMISSION_REQUIRED')
    checked=dict(binding['pins'])
    for row in manifest['rows']:
        if row['status']!='READY':
            continue
        verify_signature(row['source_hdf_signature'])
        verify_signature(row['signal_signature'])
        if row.get('flow_override') is not None:
            overlay=row['flow_override']
            verify_signature(overlay['raw_signature'])
        row_pins=dict(row['source_pins'])
        row_pins[row['input_plan_path']]=row['input_plan_sha256']
        if row['targets_path'] is not None:
            row_pins[row['targets_path']]=row['targets_sha256']
        for path,value in row_pins.items():
            if path in checked and checked[path]!=value:
                raise ValueError('CONFLICTING_DATA_SOURCE_PINS')
            if path not in checked:
                verify_file(path,value)
                checked[path]=value
    check_duplicate_sources(manifest['rows'])
    return manifest


def prepare(run):
    run=Path(run).resolve()
    config=read(run/'CONFIG.json')
    settings={**DEFAULTS,**config.get('data',{})}
    if set(settings)!=set(DEFAULTS):
        raise ValueError('UNREGISTERED_DATA_CONFIGURATION_KEY')
    output=run/'data'
    output.mkdir(parents=True,exist_ok=True)
    # Independent destination only; fcntl is imported here to keep unit helpers portable.
    import fcntl
    lock=(output/'.prepare.lock').open('a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    if (output/'PREPARATION_ADMISSION.json').exists():
        verify_prepared(output)
        return read(output/'PREPARATION_ADMISSION.json')
    if shutil.disk_usage(output).free<CONTRACT['minimum_free_bytes']:
        raise ValueError('AT_LEAST_80_GIB_FREE_REQUIRED')
    source=read(settings['timebase_manifest'])
    original=read(settings['baseline_input_binding'])
    verify_file(original['manifest_path'],original['manifest_sha256'])
    verify_file(original['admission_path'],original['admission_sha256'])
    if read(original['admission_path']).get('status')!='PASSED':
        raise ValueError('SHARED_INPUT_ADMISSION_REQUIRED')
    baseline=read(original['manifest_path'])
    index={r['record_id']:r for r in baseline['rows']}
    if len(index)!=len(baseline['rows']):
        raise ValueError('DUPLICATE_BASELINE_RECORD_ID')
    prior=Path(settings['prior_probability_run'])
    prior_release=read(prior/'SOURCE_RELEASE.json')
    cp_path=prior/'INPUT_ROWS.json'
    cp_expected=prior_release['files'].get('INPUT_ROWS.json') or prior_release['external_sources'].get(str(cp_path))
    verify_file(cp_path,cp_expected)
    cp_rows=read(cp_path)['rows']
    if (len(cp_rows)!=125 or len({r['person_id'] for r in cp_rows})!=125 or
            Counter(r['analysis_role'] for r in cp_rows)!=Counter(cp_calibration=100,cp_evaluation=25)):
        raise ValueError('ORIGINAL_125_SHHS2_CONFIDENCE_PATIENTS_REQUIRED')
    def rid(record):
        return Path(record['path']).name.removesuffix('_processed.hdf5')
    source_rows=[(r,oldrole) for oldrole in ('train','val') for r in source['records'][oldrole]]
    train=[canonical_person(rid(r)) for r in source['records']['train']]
    val=[canonical_person(rid(r)) for r in source['records']['val']]
    if len(train)!=2370 or len(val)!=593:
        raise ValueError('FROZEN_CLEANLAB_2963_PATIENT_SOURCE_CHANGED')
    shhs2_people={'shhs:'+str(p) for p in source['reference']['shhs2_edf']}
    roles=assign_roles(train,val,shhs2_people,settings['calibration_salt'])
    if not {r['person_id'] for r in cp_rows}<=shhs2_people:
        raise ValueError('CONFIDENCE_PATIENT_OUTSIDE_RAW_SHHS2_REGISTRY')
    hdf_index={rid(r):r for r in source['records']['shhs2']}
    pins={str(Path(p).resolve()):sha(p) for p in
          [run/'CONFIG.json',settings['timebase_manifest'],settings['baseline_input_binding'],
           original['manifest_path'],original['admission_path'],cp_path,prior/'SOURCE_RELEASE.json']}
    binding=dict(schema='timebase_multitask_source_binding_v1',settings=settings,pins=pins,
                 contract=CONTRACT,raw_SHHS2_people=len(shhs2_people),development_patients=2963,
                 cp_patients=125,original_roles=dict(Counter(roles.values())),source_manifest_decoded_outcomes=False)
    write(output/'SOURCE_BINDING.json',binding,immutable=True)
    write(output/'PREPARATION_CONTRACT.json',CONTRACT,immutable=True)
    rows=[]
    jobs=[(rid(h),h,roles[canonical_person(rid(h))],index.get(rid(h)),oldrole) for h,oldrole in source_rows]
    jobs.extend((r['record_id'],hdf_index.get(r['record_id']),r['analysis_role'],r,'probability_reserved') for r in cp_rows)
    begin=time.monotonic()
    for i,(record,hdf,role,base,oldrole) in enumerate(jobs):
        person=canonical_person(record)
        rowfile=output/'prepared'/(record+'.json')
        if rowfile.exists():
            row=read(rowfile)
            if row['analysis_role']!=role or row['person_id']!=person:
                raise ValueError('CACHED_PREPARATION_PATIENT_ASSIGNMENT_CHANGED')
        else:
            try:
                if base is None:
                    raise Excluded('ABSENT_FROM_REGISTERED_SHARED_INPUTS')
                if hdf is None:
                    raise Excluded('ABSENT_FROM_TIMEBASE_SIGNAL_INVENTORY')
                if role in FIT_ROLES and base.get('new_input_status')!='READY':
                    raise Excluded('SHARED_INPUT_'+str(base.get('new_input_status')))
                row=prepare_record(base,hdf,role,output,settings['timebase_cache_dir'])
                row['original_timebase_role']=oldrole
            except Excluded as error:
                row=dict(record_id=record,person_id=person,canonical_person_id=person,cohort=record.split('-')[0],
                         analysis_role=role,original_timebase_role=oldrole,status='EXCLUDED',reason=str(error),
                         eligible=False,train_eligible=False,fitting_prohibited=role in CP_ROLES,
                         SHHS2_labels_decoded=False,signal_arrays_copied=False)
            write(rowfile,row,immutable=True)
        rows.append(row)
        if (i+1)%10==0 or i+1==len(jobs):
            write(output/'STATUS.json',dict(status='PREPARING',completed=i+1,total=len(jobs),
                  elapsed_seconds=time.monotonic()-begin,ready=sum(r['status']=='READY' for r in rows),
                  excluded=sum(r['status']=='EXCLUDED' for r in rows),GPU_used=False,signal_arrays_copied=False))
    for path,value in pins.items():
        verify_file(path,value)
    check_duplicate_sources(rows)
    for role in FIT_ROLES:
        if not any(r['analysis_role']==role and r['status']=='READY' for r in rows):
            raise ValueError('NONEMPTY_READY_DEVELOPMENT_ROLES_REQUIRED')
    if any(r['status']!='READY' for r in rows if r['analysis_role'] in CP_ROLES):
        raise ValueError('ALL_125_SHHS2_SIGNAL_RECORDS_MUST_PASS_NO_POSTHOC_DROPPING')
    totals={task:[sum(r.get('class_counts',{}).get(task,[0,0])[j] for r in rows if r.get('train_eligible'))
                  for j in (0,1)] for task in TASKS}
    if any(not all(value) for value in totals.values()):
        raise ValueError('ALL_TASKS_NEED_BOTH_CLASSES_IN_TRAIN')
    manifest=dict(schema='timebase_multitask_data_v1',status='READY',rows=rows,
                  role_counts=dict(Counter(r['analysis_role'] for r in rows)),
                  status_counts=dict(Counter(r['status'] for r in rows)),train_class_counts=totals,
                  source_binding_sha256=sha(output/'SOURCE_BINDING.json'),contract_sha256=sha(output/'PREPARATION_CONTRACT.json'))
    write(output/'MANIFEST.json',manifest,immutable=True)
    verify_prepared(output,require_admission=False)
    excluded=[]
    for row in rows:
        if row['analysis_role'] not in FIT_ROLES:
            continue
        reasons=[]
        if row['status']!='READY':
            reasons.append(row['reason'])
        else:
            if row['analysis_role']=='train' and not row['train_eligible']:
                reasons.append('NO_KNOWN_TRAIN_SUPERVISION')
            if not row['eligible']:
                reasons.append('NIGHT_COVERAGE_BELOW_0.90_OR_14400_SECONDS')
        if reasons:
            excluded.append(dict(record_id=row['record_id'],analysis_role=row['analysis_role'],
                                 reason=';'.join(reasons),reasons=reasons,
                                 excluded_from_training=not row.get('train_eligible',False),
                                 excluded_from_night_metrics=not row.get('eligible',False),
                                 signal_prediction_available=row['status']=='READY'))
    receipt=dict(status='PASSED',manifest_sha256=sha(output/'MANIFEST.json'),
                 source_binding_sha256=sha(output/'SOURCE_BINDING.json'),contract_sha256=sha(output/'PREPARATION_CONTRACT.json'),
                 registered_records=len(rows),ready_records=sum(r['status']=='READY' for r in rows),
                 excluded_records=excluded,excluded_record_ids=[r['record_id'] for r in excluded],
                 source_role_counts=binding['original_roles'],train_class_counts=totals,
                 estimated_resident_train_targets_bytes_per_worker=sum(int(r['recording_seconds'])*4 for r in rows if r.get('train_eligible')),
                 signal_mapping_LRU_records=64,label_cache_policy='first_verified_read_then_resident_int8_per_worker',
                 corrected_flow_alias_records=[dict(record_id=r['record_id'],analysis_role=r['analysis_role'],
                      **r['flow_override']) for r in rows if r.get('flow_override') is not None],
                 corrected_flow_alias_count=sum(r.get('flow_override') is not None for r in rows),
                 exact_duplicate_flow_identity_records=[dict(record_id=r['record_id'],**r['flow_identity_equivalence'])
                      for r in rows if r.get('flow_identity_equivalence') is not None],
                 all_raw_SHHS2_excluded_from_development=True,patient_overlap=0,duplicate_EDF_groups=0,
                 duplicate_physical_array_groups=0,SHHS2_target_or_XML_labels_decoded=False,
                 external_cohorts_accessed=False,signal_arrays_copied=False,GPU_used=False,
                 respiratory_signal_alignment='all_READY_three_channels_exactly_equal_verified_EDF_cache_at_900s_offset',
                 spo2_source='existing_TimeBase_zero_order_hold_channel_identity_checked',
                 role_assignment_uses_outcomes=False)
    write(output/'PREPARATION_ADMISSION.json',receipt,immutable=True)
    write(output/'STATUS.json',dict(status='COMPLETE',completed=len(rows),total=len(rows),GPU_used=False))
    return receipt


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--run',type=Path,required=True)
    args=parser.parse_args()
    try:
        receipt=prepare(args.run)
        print(json.dumps({k:v for k,v in receipt.items() if k!='excluded_records'}))
    except BaseException as error:
        write(args.run/'data/ERROR.json',dict(error=repr(error),GPU_used=False))
        raise


if __name__=='__main__':
    main()
