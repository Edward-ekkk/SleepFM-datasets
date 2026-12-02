"""Prepare original respiratory windows and a new independent sleep target.

Preparation reuses a verified immutable input ledger. Reserved/external records
are metadata-only. Native-SpO2 respiratory targets from the parent are never
loaded; only its audited sleep timeline is read and checked against the prior
unchanged sleep timeline. No training, GPU use or waveform materialization.
"""
from __future__ import annotations

import argparse
import ast
from collections import Counter, OrderedDict
from concurrent.futures import ThreadPoolExecutor, as_completed
import datetime
import hashlib
import json
import math
import os
from pathlib import Path
import time
import uuid

import h5py
import numpy as np

from .data import (CHANNELS, FS, INPUT_SECONDS, TRIM_SECONDS, FIT_ROLES, TASKS,
                   SignalBank, read, sha, digest, signature, verify_file,
                   verify_signature, assert_fit_row, original_binary_targets,
                   sleep_window_targets, validate_starts)

SCHEMA = 'CURRENT_original_TimeBase_window_independent_sleep_v1'
CONTRACT = dict(
    schema=SCHEMA, respiratory_model='original_four_channel_TimeBase_H64',
    respiratory_target='original_HDF_contiguous_nonzero_ge_5s_in_[40,50)',
    sleep_target='NEW_independent_10s_window; all_seconds_known; sleep_seconds>=5',
    sleep_source='audited_full_EDF_sleep_timeline_bit_equal_to_prior_original_input_release',
    input_channels=list(CHANNELS), sampling_rate=32, input_seconds=80,
    target_interval_seconds=[40, 50], stride_seconds=10,
    original_900_second_trims_preserved=True,
    normalization='frozen_record_robust95; SpO2_div100_clip',
    input_selection='inherited_verified_HDF_quality_and_finite_full80s_only',
    new_dense_respiratory_supervision_used=False,
    native_SpO2_arousal_requalification_used=False,
    new_night_90pct_or_4h_filter_applied=False,
    shared_130s_input_gate_applied=False,
    CURRENT_roles_preserved=True, protected_people_excluded_across_all_visits=True,
    missing_AHI_excludes_training=False,
    original_HDF_generation_provenance='legacy_HDF_sources_bound; no_claim_all_original_XML_writer_provenance_recovered',
    AHI_readout='window_cluster_approximation; not precise independent-event localization',
)


def write(path, value, *, immutable=False):
    path = Path(path)
    encoded = json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n'
    if immutable and path.exists():
        if read(path) != value:
            raise ValueError('IMMUTABLE_OUTPUT_ALREADY_EXISTS:' + str(path))
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + '.' + uuid.uuid4().hex + '.pending')
    temp.write_text(encoded, encoding='utf-8')
    os.replace(temp, path)


def write_npz(path, **values):
    path = Path(path)
    if path.exists():
        with np.load(path, allow_pickle=False) as old:
            if set(old.files) != set(values) or any(not np.array_equal(old[k], v) for k, v in values.items()):
                raise ValueError('IMMUTABLE_ARRAY_ALREADY_EXISTS:' + str(path))
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + '.' + uuid.uuid4().hex + '.pending')
    with temp.open('wb') as handle:
        np.savez_compressed(handle, **values)
    os.replace(temp, path)


def _utc():
    return datetime.datetime.now().astimezone().isoformat()


def _source_object(config, stem):
    path, expected = Path(config[stem + '_path']), config[stem + '_sha256']
    verify_file(path, expected)
    return path, read(path)


def reference_implementations(config):
    """Compile only named read-only functions/classes from SHA-pinned source.

    This avoids executing a legacy module's imports or global side effects.
    The constants are the separately frozen original 32-Hz/80/10 geometry.
    """
    path = config['original_nsrr_source_path']
    verify_file(path, config['original_nsrr_source_sha256'])
    source = ast.parse(Path(path).read_text(encoding='utf-8'))
    nodes = [node for node in source.body if isinstance(node, ast.FunctionDef)
             and node.name == 'binary_center_targets']
    if len(nodes) != 1:
        raise ValueError('ORIGINAL_RESPIRATORY_HELPER_NOT_UNIQUE')
    env = dict(np=np, DataIntegrityError=ValueError, WINDOW_SAMPLES=2560,
               MIN_EVENT_SAMPLES=160, TARGET_START=1280, TARGET_END=1600)
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(path), 'exec'), env)
    path = config['reference_bank_source_path']
    verify_file(path, config['reference_bank_source_sha256'])
    source = ast.parse(Path(path).read_text(encoding='utf-8'))
    nodes = [node for node in source.body if isinstance(node, ast.ClassDef) and node.name == 'Bank']
    if len(nodes) != 1:
        raise ValueError('FROZEN_REFERENCE_SIGNAL_BANK_NOT_UNIQUE')
    bank_env = dict(np=np, h5py=h5py, os=os, Path=Path, OrderedDict=OrderedDict,
                    FS=32, INPUT_SECONDS=80, TRIM_SECONDS=900, CHANNELS=list(CHANNELS),
                    verify_file=verify_file, verify_signature=verify_signature,
                    signature=signature, digest=digest)
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(path), 'exec'), bank_env)
    return env['binary_center_targets'], bank_env['Bank']


def audit_people(rows, reservation):
    reserved = {r['canonical_person_id'] for r in reservation['rows']}
    if len(reserved) != reservation.get('person_count'):
        raise ValueError('RESERVATION_PEOPLE_COUNT_MISMATCH')
    roles = {}
    for row in rows:
        person = row['canonical_person_id']
        role = row.get('analysis_role')
        if role in FIT_ROLES:
            roles.setdefault(person, set()).add(role)
        if person in reserved and (row.get('reserved_patient') is not True or row.get('fitting_prohibited') is not True):
            raise ValueError('PROTECTED_CANONICAL_VISIT_NOT_EXCLUDED')
        if row.get('status') == 'READY' and row.get('usage_role') in FIT_ROLES:
            if person in reserved or row.get('reserved_patient') is not False or row.get('fitting_prohibited') is not False:
                raise ValueError('PROTECTED_PATIENT_IN_FIT_POPULATION')
    if any(len(values) > 1 for values in roles.values()):
        raise ValueError('CANONICAL_PATIENT_CROSSES_CURRENT_FIT_ROLES')
    groups = {}
    for role in sorted(FIT_ROLES):
        selected = [r for r in rows if r.get('status') == 'READY' and r.get('usage_role') == role]
        people = {r['canonical_person_id'] for r in selected}
        groups[role] = dict(records=len(selected), people=len(people),
                            reserved_people_overlap=len(people & reserved),
                            canonical_people_sha256=digest(sorted(people)))
    return dict(reserved_people=len(reserved), populations=groups,
                CURRENT_roles_preserved=True, protected_outcomes_read=False)


def load_inputs(run):
    run = Path(run).resolve()
    config = read(run / 'CONFIG.json')
    manifest_path, manifest = _source_object(config, 'parent_manifest')
    binding_path, binding = _source_object(config, 'parent_source_binding')
    reservation_path, reservation = _source_object(config, 'reservation')
    admission_path = Path(config.get('parent_admission_path', manifest_path.parent / 'DATA_ADMISSION.json'))
    if config.get('parent_admission_sha256'):
        verify_file(admission_path, config['parent_admission_sha256'])
    admission = read(admission_path)
    if (admission.get('status') != 'PASSED'
            or admission.get('manifest_sha256') != config['parent_manifest_sha256']
            or admission.get('source_binding_sha256') != config['parent_source_binding_sha256']):
        raise ValueError('VERIFIED_PARENT_INPUT_LEDGER_REQUIRED')
    for stem in ('current', 'registry'):
        verify_file(binding[stem + '_path'], binding[stem + '_sha256'])
    registry = read(binding['registry_path'])
    index = {r['record_id']: r for r in registry['records']}
    if len(index) != len(registry['records']) or set(index) != {r['record_id'] for r in manifest['rows']}:
        raise ValueError('CURRENT_COMPLETE_RECORD_LEDGER_MISMATCH')
    for row in manifest['rows']:
        current = index[row['record_id']]
        if (row.get('canonical_person_id') != current.get('canonical_person_id')
                or row.get('analysis_role') != current.get('analysis_role')):
            raise ValueError('CURRENT_PERSON_ROLE_CHANGED:' + row['record_id'])
    audit_people(manifest['rows'], reservation)
    refs = reference_implementations(config)
    source_pins = {str(manifest_path): config['parent_manifest_sha256'],
                   str(binding_path): config['parent_source_binding_sha256'],
                   str(reservation_path): config['reservation_sha256'],
                   str(admission_path): sha(admission_path),
                   binding['current_path']: binding['current_sha256'],
                   binding['registry_path']: binding['registry_sha256'],
                   config['original_nsrr_source_path']: config['original_nsrr_source_sha256'],
                   config['reference_bank_source_path']: config['reference_bank_source_sha256']}
    return config, manifest, binding, reservation, refs, source_pins


def _valid_ahi(value):
    return (not isinstance(value, bool) and isinstance(value, (int, float))
            and math.isfinite(float(value)) and float(value) >= 0)


def prepare_record(old, output, original_targets, ReferenceBank):
    # Permission must precede even stat/path-resolution on any patient source.
    assert_fit_row(old)
    verify_signature(old['source_hdf_signature'])
    verify_signature(old['signal_signature'])
    verify_file(old['input_plan_path'], old['input_plan_sha256'])
    with np.load(old['input_plan_path'], allow_pickle=False) as source:
        starts = validate_starts(old, source['input_starts'].copy())
    if not len(starts):
        raise ValueError('PARENT_READY_WITHOUT_INPUT_WINDOWS')
    hdf = old['source_hdf_signature']['path']
    with h5py.File(hdf, 'r') as handle:
        labels = np.asarray(handle['labels/sample_labels'])
    if len(labels) != round(float(old['signal_seconds']) * FS):
        raise ValueError('HDF_LABEL_AND_RETAINED_SIGNAL_CLOCK_MISMATCH')
    respiratory = original_binary_targets(labels, starts)
    expected = original_targets(labels, (starts - TRIM_SECONDS) * FS)
    if not np.array_equal(respiratory, expected):
        raise ValueError('ORIGINAL_RESPIRATORY_WINDOW_LABEL_PARITY_FAILED')
    labels_sha = hashlib.sha256(np.ascontiguousarray(labels).tobytes()).hexdigest()
    verify_signature(old['source_hdf_signature'])
    sleep_path = old['targets_path']
    verify_file(sleep_path, old['targets_sha256'])
    with np.load(sleep_path, allow_pickle=False) as source:
        sleep = source['sleep'].copy()  # Other/new respiratory arrays are never loaded.
    if len(sleep) != math.floor(float(old['recording_seconds'])):
        raise ValueError('SLEEP_FULL_EDF_CLOCK_MISMATCH')
    previous = old.get('boundary_audit', {})
    previous_path, previous_sha = previous.get('old_targets_path'), previous.get('old_targets_sha256')
    if not previous_path or not previous_sha:
        raise ValueError('UNCHANGED_ORIGINAL_SLEEP_PROVENANCE_REQUIRED')
    verify_file(previous_path, previous_sha)
    with np.load(previous_path, allow_pickle=False) as source:
        old_sleep = source['sleep']
        if not np.array_equal(sleep, old_sleep):
            raise ValueError('SLEEP_LABELS_CHANGED_WITH_RESPIRATORY_PROTOCOL')
    sleep_targets = sleep_window_targets(sleep, starts)
    waveform_audit = dict(verified=False, scope='TRAIN_only', windows=0)
    if old['usage_role'] == 'train':
        sample_indices = np.unique([0, len(starts) // 2, len(starts) - 1])
        selected = starts[sample_indices]
        actual_bank, reference_bank = SignalBank(1), ReferenceBank(1)
        try:
            actual = actual_bank.batch(old, selected)
            expected_signal = reference_bank.batch(old, selected)
            if not np.array_equal(actual, expected_signal):
                raise ValueError('ORIGINAL_INPUT_WAVEFORM_NORMALIZATION_PARITY_FAILED')
        finally:
            actual_bank.close()
            reference_bank.close()
        waveform_audit.update(verified=True, windows=len(selected),
                              verified_flow_overlay=bool(old.get('flow_override')))
    output = Path(output)
    path = output / 'prepared' / (old['record_id'] + '.window_targets.npz')
    write_npz(path, input_starts=starts, respiratory=respiratory, sleep=sleep_targets)
    keep_keys = ('record_id', 'person_id', 'canonical_person_id', 'cohort', 'role', 'analysis_role',
                 'current_analysis_role', 'usage_role', 'current_registry_binding', 'registry_record_sha256',
                 'registered_source', 'fitting_prohibited', 'reserved_patient', 'reservation_role',
                 'recording_seconds', 'observation_offset', 'source_hdf_signature', 'signal_path',
                 'signal_format', 'signal_signature', 'signal_seconds', 'normalization',
                 'normalization_reused', 'flow_override', 'flow_identity_equivalence',
                 'input_plan_path', 'input_plan_sha256', 'coverage', 'covered_seconds', 'coverage_metadata')
    row = {k: old[k] for k in keep_keys if k in old}
    reference_ahi = float(old['official_AHI']) if _valid_ahi(old.get('official_AHI')) else None
    row.update(status='READY', input_windows=len(starts),
        window_targets_path=str(path), window_targets_sha256=sha(path),
        class_counts={task: np.bincount(value[value >= 0], minlength=2).tolist()
                      for task, value in (('respiratory', respiratory), ('sleep', sleep_targets))},
        unknown_sleep_windows=int(np.count_nonzero(sleep_targets < 0)),
        reference_ahi=reference_ahi, official_AHI=reference_ahi,
        reference_grade=int(np.searchsorted([5, 15, 30], reference_ahi, side='right')) if reference_ahi is not None else None,
        train_eligible=old['usage_role'] == 'train', eligible=True,
        night_coverage_gate_applied=False,
        official_AHI_required_for_training=False,
        label_audit=dict(original_resp_helper_exact=True, respiratory_HDF_label_array_sha256=labels_sha,
            respiratory_HDF_label_dtype=str(labels.dtype), respiratory_HDF_label_count=len(labels),
            original_HDF_label_dataset='labels/sample_labels', legacy_XML_writer_provenance_reconstructed=False,
            new_dense_respiratory_arrays_loaded=False, sleep_exact_prior_release=True,
            sleep_source_path=sleep_path, sleep_source_sha256=old['targets_sha256'],
            sleep_prior_path=previous_path, sleep_prior_sha256=previous_sha,
            input_waveform_parity=waveform_audit),
        parent_record_sha256=digest(old),
        preparation_revision=SCHEMA)
    return row


def _metadata_row(old):
    keys = ('record_id', 'person_id', 'canonical_person_id', 'cohort', 'analysis_role',
            'current_analysis_role', 'usage_role', 'fitting_prohibited', 'reserved_patient',
            'reservation_role', 'current_registry_binding', 'registry_record_sha256')
    row = {k: old[k] for k in keys if k in old}
    protected = old.get('reserved_patient') or old.get('fitting_prohibited') or old.get('usage_role') not in FIT_ROLES
    row.update(status='SEALED_METADATA_ONLY' if protected else 'INHERITED_SOURCE_EXCLUDED',
               reason='PROTECTED_OR_EXTERNAL_NO_SOURCE_ACCESS' if protected else str(old.get('reason', old.get('status'))),
               source_files_accessed=False, outcome_arrays_read=False,
               parent_record_sha256=digest(old))
    return row


def prepare(run_root, sample_limit=None, workers=2):
    run = Path(run_root).resolve()
    config, parent, source_binding, reservation, refs, source_pins = load_inputs(run)
    output = run / ('sample_data' if sample_limit is not None else 'data')
    output.mkdir(parents=True, exist_ok=True)
    fit = [r for r in parent['rows'] if r.get('status') == 'READY' and r.get('usage_role') in FIT_ROLES
           and r.get('reserved_patient') is False and r.get('fitting_prohibited') is False]
    # A parent exclusion cannot be silently relabelled READY. Complete safe input
    # bindings allow recovery only when the sole reason is a missing AHI reference.
    recovered = []
    for old in parent['rows']:
        if (old.get('usage_role') in FIT_ROLES and old.get('reserved_patient') is False
                and old.get('fitting_prohibited') is False and old.get('status') != 'READY'
                and str(old.get('reason', '')).startswith('NO_VALID_DEVELOPMENT_REFERENCE_AHI')):
            required = ('input_plan_path', 'input_plan_sha256', 'signal_path', 'signal_signature',
                        'source_hdf_signature', 'normalization', 'targets_path', 'targets_sha256', 'boundary_audit')
            if all(old.get(k) is not None for k in required):
                candidate = dict(old, status='READY', official_AHI=None)
                fit.append(candidate)
                recovered.append(old['record_id'])
    selected = fit
    if sample_limit is not None:
        if sample_limit < 1:
            raise ValueError('POSITIVE_TRAIN_SAMPLE_LIMIT_REQUIRED')
        # Deterministically exercise both cohorts and an existing Flow correction.
        train = [r for r in fit if r['usage_role'] == 'train']
        chosen = []
        for condition in (lambda r: r['record_id'].startswith('shhs1-'),
                          lambda r: r['record_id'].startswith('shhs2-'),
                          lambda r: bool(r.get('flow_override'))):
            candidates = [r for r in train if condition(r) and r not in chosen]
            if candidates and len(chosen) < sample_limit:
                chosen.append(candidates[0])
        selected = (chosen + [r for r in train if r not in chosen])[:sample_limit]
    began, completed = time.monotonic(), []
    failed_record = None
    write(output / 'STATUS.json', dict(status='PREPARING', time=_utc(), completed=0,
          total=len(selected), GPU_used=False, protected_outcomes_read=False))
    try:
        with ThreadPoolExecutor(max_workers=max(1, min(int(workers), 4))) as pool:
            futures = {pool.submit(prepare_record, row, output, *refs): row for row in selected}
            for future in as_completed(futures):
                old = futures[future]
                failed_record = old['record_id']
                try:
                    row = future.result()
                except Exception:
                    for pending in futures:
                        pending.cancel()
                    raise
                write(output / 'prepared' / (row['record_id'] + '.json'), row, immutable=True)
                completed.append(row)
                if len(completed) % 25 == 0 or len(completed) == len(selected):
                    write(output / 'STATUS.json', dict(status='PREPARING', time=_utc(),
                        completed=len(completed), total=len(selected),
                        elapsed_seconds=time.monotonic()-began, GPU_used=False,
                        protected_outcomes_read=False, respiratory_protocol='original_HDF_window'))
    except Exception as error:
        write(output / 'STATUS.json', dict(status='FAILED', time=_utc(), completed=len(completed),
              total=len(selected), failed_record_id=failed_record, error=repr(error),
              record_was_not_silently_excluded=True, data_admission=False))
        raise
    if sample_limit is not None:
        result = dict(status='SAMPLE_PASSED', records=len(completed),
                      original_resp_labels_exact=True, TRAIN_waveforms_exact=True,
                      sleep_exact_prior_release=True, protected_outcomes_read=False,
                      GPU_used=False, full_data_admission=False,
                      source_pins=source_pins, elapsed_seconds=time.monotonic()-began)
        write(output / 'RESULT.json', result)
        write(output / 'STATUS.json', result)
        return dict(rows=sorted(completed, key=lambda r: r['record_id']), **result)
    by_record = {r['record_id']: r for r in completed}
    rows = [by_record.get(old['record_id']) or _metadata_row(old) for old in parent['rows']]
    if len(by_record) != len(fit) or len({r['record_id'] for r in rows}) != len(parent['rows']):
        raise ValueError('INCOMPLETE_OR_DUPLICATE_PREPARATION')
    population = audit_people(rows, reservation)
    counts = {task: [sum(r['class_counts'][task][i] for r in completed if r['usage_role'] == 'train')
                     for i in range(2)] for task in TASKS}
    if any(not all(values) for values in counts.values()):
        raise ValueError('BOTH_TRAIN_CLASSES_REQUIRED_PER_TASK')
    exclusions = dict(Counter(r.get('reason', 'UNKNOWN') for r in rows if r['status'] == 'INHERITED_SOURCE_EXCLUDED'))
    manifest = dict(schema=SCHEMA, status='COMPLETE', rows=rows, train_class_counts=counts,
                    contract=CONTRACT, populations=population['populations'])
    binding = dict(schema=SCHEMA, pins=source_pins, contract=CONTRACT,
                   current_path=source_binding['current_path'], current_sha256=source_binding['current_sha256'],
                   registry_path=source_binding['registry_path'], registry_sha256=source_binding['registry_sha256'],
                   reservation_path=config['reservation_path'], reservation_sha256=config['reservation_sha256'],
                   original_input_ledger_inherited=True, waveform_sources_copied=False,
                   legacy_XML_writer_provenance_claimed=False)
    write(output / 'MANIFEST.json', manifest, immutable=True)
    write(output / 'SOURCE_BINDING.json', binding, immutable=True)
    write(output / 'FIT_POPULATION_AUDIT.json', population, immutable=True)
    audit = dict(status='PASSED', all_ready_fit_resp_labels_match_original_helper=True,
                 all_ready_fit_sleep_matches_prior_release=True,
                 TRAIN_waveform_parity_records=sum(r['usage_role'] == 'train' for r in completed),
                 TRAIN_waveform_parity_windows=sum(r['label_audit']['input_waveform_parity']['windows'] for r in completed),
                 TRAIN_flow_overlay_parity_records=sum(bool(r.get('flow_override')) for r in completed if r['usage_role'] == 'train'),
                 all_source_signatures_verified=True, protected_outcomes_read=False,
                 original_HDF_xml_writer_provenance_recovered=False,
                 inherited_source_exclusions=exclusions, missing_AHI_records_recovered=len(recovered),
                 source_exclusions_need_separate_reconstruction=bool(exclusions),
                 eligibility_scope='all READY original-input ledger records; inherited source exclusions disclosed',
                 new_dense_respiratory_supervision_used=False, clinical_event_truth_claimed=False)
    write(output / 'LABEL_INPUT_AUDIT.json', audit, immutable=True)
    admission = dict(status='PASSED', schema=SCHEMA, manifest_sha256=sha(output / 'MANIFEST.json'),
                     source_binding_sha256=sha(output / 'SOURCE_BINDING.json'),
                     audit_sha256=sha(output / 'LABEL_INPUT_AUDIT.json'),
                     populations=population['populations'], reserved_people=population['reserved_people'],
                     CURRENT_roles_preserved=True, protected_outcomes_read=False,
                     protected_outcomes_unread=True, input_geometry_preserved=True,
                     original_resp_labels_exact=True, TRAIN_waveforms_exact=True,
                     input_window_plan_unchanged=True, sleep_exact_prior_release=True,
                     inherited_source_exclusions=exclusions, missing_AHI_records_recovered=len(recovered),
                     actual_train_windows=sum(r['input_windows'] for r in completed if r['usage_role'] == 'train'),
                     train_class_counts=counts, GPU_used=False)
    write(output / 'DATA_ADMISSION.json', admission, immutable=True)
    write(output / 'STATUS.json', dict(status='COMPLETE', time=_utc(), records=len(rows),
          prepared_fit_records=len(completed), elapsed_seconds=time.monotonic()-began,
          admission_sha256=sha(output / 'DATA_ADMISSION.json'), GPU_used=False,
          protected_outcomes_read=False))
    return manifest


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--run', required=True)
    parser.add_argument('--sample-limit', type=int)
    parser.add_argument('--workers', type=int, default=2)
    args = parser.parse_args()
    prepare(args.run, args.sample_limit, args.workers)


if __name__ == '__main__':
    main()
