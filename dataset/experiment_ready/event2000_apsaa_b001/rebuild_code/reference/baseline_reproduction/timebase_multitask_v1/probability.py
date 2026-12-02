"""Final TimeBase multitask -> unchanged patient-probability experiment.

Prepare only after original main-model convergence. Then the TimeBase inference
runner writes inference/RESULT.json with the unchanged 1 Hz event/sleep schema,
plus onset_probability/offset_probability for multitask. ``fit`` validates that evidence and runs the frozen
70 TRAIN / 30 temperature CAL / 25 exploratory EVAL probability procedure.

Boundary heads are auxiliary supervision in v1: their predictions are archived,
not used to split episodes or expand the 42 probability features. Existing
boundary reliability features are event-probability endpoint proxies. No old
SmallCNN prepared arrays, weights, outputs, or probability coefficients are used.
"""
import argparse
import copy
import importlib
import json
import math
import shutil
from pathlib import Path

import numpy as np

from patient_confidence import pipeline
from patient_confidence.features import FEATURE_NAMES
from patient_confidence.governance import (
    ROLE_SIZES, canonical_hash, file_hash, freeze_final_snapshot_metadata,
    patient_id, verify_pins,
)


UNCHANGED_METHOD_FILES = (
    'patient_confidence/features.py', 'patient_confidence/modeling.py',
    'patient_confidence/evaluation.py', 'patient_confidence/plots.py',
    'patient_confidence/__main__.py', 'event_count_smallcnn/counting.py',
    'event_count_smallcnn/__init__.py',
)
DEVELOPMENT_ROLES = {'train', 'val_cal', 'val_select'}
BOUNDARY_NAMES = ('onset_probability', 'offset_probability')


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def _release(run):
    run = Path(run)
    release = read(run / 'SOURCE_RELEASE.json')
    verify_pins({str(run / key): digest for key, digest in release['files'].items()})
    if release.get('external_sources'):
        verify_pins(release['external_sources'])
    return release


def _copy(source, destination):
    source, destination = Path(source), Path(destination)
    expected = file_hash(source)
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        if file_hash(destination) != expected:
            raise ValueError('IMMUTABLE_TIMEBASE_COPY_CHANGED:' + str(destination))
    else:
        temp = destination.with_name(destination.name + '.pending')
        shutil.copyfile(source, temp)
        if file_hash(temp) != expected or file_hash(source) != expected:
            raise ValueError('TIMEBASE_SOURCE_CHANGED_DURING_COPY')
        temp.replace(destination)
    return expected


def _role(row):
    role = row.get('analysis_role', row.get('role'))
    if 'analysis_role' in row and 'role' in row and row['role'] != role:
        raise ValueError('MANIFEST_ROLE_CONFLICT:' + row['record_id'])
    return role


def validate_independence(split, manifest_rows, training_pool, admission):
    """Check actual fitting people, including cross-visit SHHS1/SHHS2 identity.

    Cohort separation alone is insufficient: a held-out SHHS2 patient's SHHS1
    visit cannot enter main-model training, decoder calibration, or selection.
    Role assignment is copied from the prior frozen split, never label-driven.
    """
    if split.get('role_sizes') != ROLE_SIZES or len(split.get('rows', [])) != 125:
        raise ValueError('FIXED_70_30_25_SPLIT_REQUIRED')
    records, people, roles = {}, set(), {name: 0 for name in ROLE_SIZES}
    for row in split['rows']:
        rid, person = row['record_id'], patient_id(row)
        role = row['role']
        if not rid.startswith('shhs2-') or role not in ROLE_SIZES:
            raise ValueError('FIXED_SHHS2_PROBABILITY_ROLE_REQUIRED')
        if rid in records or person in people:
            raise ValueError('ONE_SHHS2_RECORD_PER_PROBABILITY_PATIENT_REQUIRED')
        records[rid], people = row, people | {person}
        roles[role] += 1
    if roles != ROLE_SIZES:
        raise ValueError('PROBABILITY_ROLE_COUNTS_CHANGED')
    if (training_pool.get('old_weights_loaded') is not False or
        training_pool.get('random_initialization') is not True or
        training_pool.get('CP_people_overlap') != 0):
        raise ValueError('FRESH_INDEPENDENT_MAIN_MODEL_REQUIRED')
    actual = training_pool.get('person_ids', [])
    if not actual or len(actual) != len(set(actual)) or set(actual) & people:
        raise ValueError('ACTUAL_TRAINING_POOL_PATIENT_LEAKAGE_OR_DUPLICATION')
    seen, cp_records = set(), set()
    development = {name: set() for name in DEVELOPMENT_ROLES}
    excluded_siblings, excluded_development = [], []
    for row in manifest_rows:
        rid, person, role = row['record_id'], patient_id(row), _role(row)
        if rid in seen:
            raise ValueError('DUPLICATE_BASE_MANIFEST_RECORD:' + rid)
        seen.add(rid)
        if role in DEVELOPMENT_ROLES:
            if not rid.startswith('shhs1-'):
                raise ValueError('TIMEBASE_DEVELOPMENT_MUST_BE_SHHS1_ONLY')
            if person in people:
                raise ValueError('SHHS1_SIBLING_PATIENT_LEAKAGE:' + rid)
            active = row.get('train_eligible') is True if role == 'train' else row.get('eligible') is True
            if active and row.get('status') != 'READY':
                raise ValueError('ACTIVE_DEVELOPMENT_INPUT_MUST_BE_READY:' + rid)
            if active:
                development[role].add(person)
            else:
                excluded_development.append(rid)
        if rid in records:
            expected = records[rid]
            source_role = 'cp_evaluation' if expected['role'] == 'evaluation' else 'cp_calibration'
            if (person != expected['person_id'] or role != source_role or
                row.get('status') != 'READY' or
                row.get('fitting_prohibited') is not True or
                row.get('train_eligible') is not False or
                row.get('eligible') is not False or row.get('cp_eligible') is not True):
                raise ValueError('PROBABILITY_NIGHT_NOT_EXCLUDED_FROM_MAIN_MODEL:' + rid)
            cp_records.add(rid)
        elif person in people:
            if (row.get('fitting_prohibited') is not True or
                row.get('train_eligible') is not False or row.get('eligible') is not False or
                row.get('cp_eligible', False) is not False):
                raise ValueError('HELDOUT_SIBLING_NOT_EXCLUDED:' + rid)
            excluded_siblings.append(rid)
    if cp_records != set(records):
        raise ValueError('ALL_FIXED_125_SHHS2_NIGHTS_MUST_BE_REGISTERED')
    if development['train'] != set(actual):
        raise ValueError('ACTUAL_TRAINING_POOL_MANIFEST_MISMATCH')
    if not all(development.values()):
        raise ValueError('TRAIN_AND_BOTH_VALIDATION_ROLES_REQUIRED')
    audit_excluded = admission.get('excluded_record_ids', [])
    if not audit_excluded and 'excluded_records' in admission:
        audit_excluded = [r['record_id'] for r in admission['excluded_records']]
    if len(audit_excluded) != len(set(audit_excluded)) or not set(excluded_development) <= set(audit_excluded):
        raise ValueError('DEVELOPMENT_EXCLUSIONS_MUST_BE_IN_BOUND_ADMISSION_AUDIT')
    for left in DEVELOPMENT_ROLES:
        for right in DEVELOPMENT_ROLES - {left}:
            if development[left] & development[right]:
                raise ValueError('MAIN_DEVELOPMENT_PATIENT_OVERLAP')
    return dict(status='PASSED', probability_people=125, role_sizes=roles,
                main_development_people={k: len(v) for k, v in sorted(development.items())},
                main_development_cohort='SHHS1', heldout_patient_overlap=0,
                SHHS1_siblings_checked_by_person=True, excluded_sibling_records=sorted(excluded_siblings),
                excluded_development_records=sorted(excluded_development),
                actual_training_pool_matched=True, old_weights_loaded=False,
                split_canonical_sha256=canonical_hash(split), outcomes_used=False,
                evaluation_previously_viewed=True, evaluation_scope='exploratory follow-up; not a new untouched test')


def _method_pins(baseline, baseline_release, prior_release):
    root = Path(__file__).resolve().parents[1]
    for module_name in ['patient_confidence.pipeline', 'patient_confidence.features',
                        'patient_confidence.modeling', 'patient_confidence.evaluation',
                        'patient_confidence.governance', 'event_count_smallcnn.counting']:
        loaded = Path(importlib.import_module(module_name).__file__).resolve()
        if loaded != root / (module_name.replace('.', '/') + '.py'):
            raise ValueError('MIXED_UNREGISTERED_PROBABILITY_MODULE_IMPORT:' + module_name)
    names = {str(path.relative_to(root)).replace('\\', '/')
             for path in (root / 'patient_confidence').glob('*.py')}
    names.update(UNCHANGED_METHOD_FILES)
    names.add('timebase_multitask_v1/probability.py')
    for name in UNCHANGED_METHOD_FILES:
        expected = prior_release['files'].get('code/' + name)
        if expected is None or file_hash(root / name) != expected:
            raise ValueError('PROBABILITY_METHOD_CHANGED_AFTER_EVAL:' + name)
    pins = {}
    for name in sorted(names):
        expected = baseline_release['files'].get('code/' + name)
        if expected is None or file_hash(root / name) != expected:
            raise ValueError('EXECUTED_PROBABILITY_CODE_NOT_IN_TIMEBASE_RELEASE:' + name)
        pins[str((root / name).resolve())] = expected
        pins[str((baseline / 'code' / name).resolve())] = expected
    return pins


def prepare(baseline, prior, run):
    """Publish metadata/snapshot, without decoding outcome labels or running GPU."""
    if Path(run).is_symlink():
        raise ValueError('OUTPUT_RUN_SYMLINK_FORBIDDEN')
    baseline, prior, run = [Path(path).resolve() for path in (baseline, prior, run)]
    if (len({baseline, prior, run}) != 3 or
        any(run.is_relative_to(source) or source.is_relative_to(run) for source in (baseline, prior))):
        raise ValueError('DISTINCT_NONOVERLAPPING_OUTPUT_RUN_REQUIRED')
    if (run / 'prepared/RESULT.json').exists():
        pipeline.check_run(run)
        return read(run / 'prepared/RESULT.json')
    baseline_release, prior_release = _release(baseline), _release(prior)
    final = read(baseline / 'checkpoints/RESULT.json')
    timestamp = final.get('time') or read(baseline / 'checkpoints/FROZEN.json').get('time')
    if not timestamp:
        raise ValueError('FINAL_TRAINING_COMPLETION_TIMESTAMP_REQUIRED')
    audit = freeze_final_snapshot_metadata(baseline, selected_at=timestamp, previous_evaluation_seen=True)
    split = read(prior / 'PROBABILITY_SPLIT.json')
    binding = read(baseline / 'INPUT_BINDING.json')
    input_pins = {binding['manifest_path']: binding['manifest_sha256'],
                  binding['admission_path']: binding['admission_sha256']}
    verify_pins(input_pins)
    admission = read(binding['admission_path'])
    if admission.get('status') != 'PASSED':
        raise ValueError('TIMEBASE_INPUT_ADMISSION_REQUIRED')
    rows = read(binding['manifest_path'])['rows']
    isolation = validate_independence(split, rows, read(baseline / 'checkpoints/TRAINING_POOL.json'), admission)
    config = read(baseline / 'CONFIG.json')
    variant = config.get('variant')
    if variant not in {'multitask', 'single_task_pair'}:
        raise ValueError('REGISTERED_TIMEBASE_VARIANT_REQUIRED')
    contract = read(baseline / 'METHOD_CONTRACT.json')
    if contract.get('boundary_auxiliary_enabled') is not (variant == 'multitask'):
        raise ValueError('VARIANT_BOUNDARY_CONTRACT_MISMATCH')
    decoder = read(Path(audit['source_epoch_dir']) / 'DECODER.json')
    if (not math.isfinite(float(decoder['event_threshold'])) or not 0 < decoder['event_threshold'] < 1 or
        decoder.get('sleep_threshold') != .5 or decoder.get('minimum_duration_seconds', 10) != 10 or
        decoder.get('merge_gap_seconds', 0) != 0 or decoder.get('regression_used', False) is not False or
        decoder.get('boundary_used_for_event_decoding', False) is not False):
        raise ValueError('UNCHANGED_EVENT_COUNT_DECODER_REQUIRED')
    pins = dict(audit['source_pins'])
    # A pin to a release JSON alone does not recursively pin its code targets.
    pins.update({str(baseline / name): digest for name, digest in baseline_release['files'].items()})
    pins.update(input_pins)
    pins.update(_method_pins(baseline, baseline_release, prior_release))
    # Inherit source targets, not only the release JSON that names them.
    pins.update(prior_release.get('external_sources', {}))
    pins.update(baseline_release.get('external_sources', {}))
    protocol = copy.deepcopy(read(prior / 'PROTOCOL.json'))
    for key in ['source_CAL_outcomes', 'source_EVAL_outcomes']:
        path = protocol[key]
        expected = prior_release.get('external_sources', {}).get(path)
        if expected is None or file_hash(path) != expected:
            raise ValueError('PRIOR_OUTCOME_PIN_MISSING_OR_CHANGED:' + key)
        pins[path] = expected
    for name in ['PROTOCOL.json', 'PROBABILITY_SPLIT.json', 'SOURCE_RELEASE.json']:
        pins[str(prior / name)] = file_hash(prior / name)
    epoch_dir = Path(audit['source_epoch_dir'])
    for name in ['model.pt', 'DECODER.json', 'POINT_CONTRACT.json', 'METRICS.json']:
        pins[str(run / 'snapshot' / name)] = _copy(epoch_dir / name, run / 'snapshot' / name)
    pins[str(run / 'snapshot/BASELINE_CONTRACT.json')] = _copy(baseline / 'METHOD_CONTRACT.json', run / 'snapshot/BASELINE_CONTRACT.json')
    _copy(prior / 'PROBABILITY_SPLIT.json', run / 'PROBABILITY_SPLIT.json')
    _copy(binding['manifest_path'], run / 'SOURCE_MANIFEST.json')
    cp_ids = {r['record_id'] for r in split['rows']}
    cp_rows = [r for r in rows if r['record_id'] in cp_ids]
    pipeline.immutable(run / 'CP_PREDICTION_ROWS.json', dict(rows=cp_rows, source_manifest_sha256=binding['manifest_sha256'],
                      old_SmallCNN_prepared_inputs_reused=False))
    snapshot = dict(status='FROZEN', time=timestamp, source_run=str(baseline), run=str(run),
                    epoch=audit['epoch'], source_epoch=str(epoch_dir), pins=pins,
                    source_release_sha256=file_hash(baseline / 'SOURCE_RELEASE.json'),
                    baseline_final_early_stop_checkpoint=True, full_training_completed=True,
                    training_epochs_completed=audit['training_epochs_completed'],
                    training_end_reason=audit['training_end_reason'], all_baseline_weights_frozen=True,
                    previous_evaluation_outcomes_seen=True, evaluation_outcomes_accessed=False,
                    boundary_heads_used_in_event_decoder=False, model_family='TimeBase_multitask_v1', variant=variant)
    protocol.update(version=3, model_family='TimeBase_multitask_v1', variant=variant,
                    baseline_snapshot='final TimeBase VAL_SELECT BEST after original stopping rule',
                    baseline_training_requirement='original_training_completion',
                    baseline_selected_epoch=audit['epoch'], evaluation_previously_viewed=True,
                    evaluation_scope='fixed-method exploratory TimeBase follow-up on the same previously viewed SHHS2 patients, n=25',
                    evaluation_outcomes_used_to_revise_methods=False,
                    prior_probability_run=str(prior), reuse_prior_split_byte_for_byte=True,
                    feature_names=list(FEATURE_NAMES), probability_methods_unchanged=True,
                    probability_conformal_enabled=False, external_evaluation_enabled=False,
                    external_cohorts_frozen=True, boundary_heads_used_in_probability_features=False,
                    boundary_features_are_event_probability_endpoint_proxies=True,
                    auxiliary_boundary_supervision_only=variant == 'multitask',
                    boundary_features_or_EVAL_based_retuning_authorized=False)
    documents = {'SNAPSHOT.json': snapshot, 'PROTOCOL.json': protocol,
                 'BASELINE_SNAPSHOT_AUDIT.json': audit, 'PATIENT_ISOLATION_AUDIT.json': isolation}
    for name, value in documents.items():
        pipeline.immutable(run / name, value)
    files = {name: file_hash(run / name) for name in [*documents, 'PROBABILITY_SPLIT.json',
                                                       'SOURCE_MANIFEST.json', 'CP_PREDICTION_ROWS.json']}
    release = dict(version=3, files=files, external_sources=pins,
                   unchanged_probability_method_files=list(UNCHANGED_METHOD_FILES),
                   final_baseline_completion_required=True, evaluation_previously_viewed=True)
    pipeline.immutable(run / 'SOURCE_RELEASE.json', release)
    pipeline.check_run(run)
    receipt = dict(status='COMPLETE', time=timestamp, run=str(run), source_run=str(baseline),
                   snapshot_sha256=file_hash(run / 'SNAPSHOT.json'),
                   source_release_sha256=file_hash(run / 'SOURCE_RELEASE.json'),
                   baseline_best_epoch=audit['epoch'], baseline_training_completed=True,
                   role_sizes=ROLE_SIZES, inference_required=True, original_results_preserved=True,
                   outcomes_read=False, previously_viewed_EVAL_exploratory=True, GPU_used=False)
    pipeline.immutable(run / 'prepared/RESULT.json', receipt)
    return receipt


def validate_inference(run):
    """Check full population, source hashes, person identity and boundary schema."""
    run = Path(run).resolve()
    protocol, split, snapshot = pipeline.check_run(run)
    if protocol.get('model_family') != 'TimeBase_multitask_v1':
        raise ValueError('TIMEBASE_MULTITASK_PROBABILITY_RUN_REQUIRED')
    variant = protocol.get('variant')
    if variant not in {'multitask', 'single_task_pair'} or snapshot.get('variant') != variant:
        raise ValueError('REGISTERED_TIMEBASE_VARIANT_REQUIRED')
    inference = read(run / 'inference/RESULT.json')
    if (inference.get('status') != 'COMPLETE' or
        inference.get('snapshot_sha256') != file_hash(run / 'SNAPSHOT.json')):
        raise ValueError('COMPLETE_FROZEN_TIMEBASE_INFERENCE_REQUIRED')
    registry = {r['record_id']: r for r in split['rows']}
    entries = inference.get('rows', [])
    if len(entries) != 125 or {r['record_id'] for r in entries} != set(registry):
        raise ValueError('FIXED_TIMEBASE_INFERENCE_POPULATION_CHANGED')
    input_pins = {str(run / 'inference/RESULT.json'): file_hash(run / 'inference/RESULT.json')}
    for item in entries:
        rid = item['record_id']
        if item['person_id'] != registry[rid]['person_id']:
            raise ValueError('TIMEBASE_INFERENCE_PATIENT_MISMATCH:' + rid)
        item_pins = {item['prediction_path']: item['prediction_sha256'], item['point_path']: item['point_sha256']}
        verify_pins(item_pins)
        point = read(item['point_path'])
        if point['record_id'] != rid or patient_id(point) != registry[rid]['person_id']:
            raise ValueError('TIMEBASE_POINT_PATIENT_MISMATCH:' + rid)
        with np.load(item['prediction_path'], allow_pickle=False) as arrays:
            valid = arrays['valid']
            if valid.ndim != 1 or valid.dtype.kind != 'b':
                raise ValueError('BOOLEAN_ONE_SECOND_VALID_GRID_REQUIRED')
            for name in BOUNDARY_NAMES:
                if name not in arrays:
                    if variant == 'multitask':
                        raise ValueError('TIMEBASE_BOUNDARY_OUTPUT_REQUIRED:' + name)
                    continue
                if variant == 'single_task_pair':
                    raise ValueError('UNTRAINED_BOUNDARY_OUTPUT_FORBIDDEN:' + name)
                values = arrays[name]
                if (values.shape != valid.shape or not np.isfinite(values[valid]).all() or
                    np.any(values[valid] < 0) or np.any(values[valid] > 1)):
                    raise ValueError('INVALID_TIMEBASE_BOUNDARY_OUTPUT:' + name)
        input_pins.update(item_pins)
    result = dict(status='PASSED', snapshot_sha256=file_hash(run / 'SNAPSHOT.json'),
                  source_pins=input_pins, inference_people=125,
                  variant=variant,
                  boundary_arrays=list(BOUNDARY_NAMES) if variant == 'multitask' else [], boundary_outputs_used_in_features=False,
                  boundary_outputs_used_in_event_decoding=False, feature_names=list(FEATURE_NAMES),
                  reference_outcomes_read=False, population_drops=0)
    pipeline.immutable(run / 'inference/PROBABILITY_ADMISSION.json', result)
    return result


def fit(run):
    """Extract, fit, calibrate and evaluate with the frozen existing procedure."""
    # Preparation and fitting can run in different processes/environments.
    # Recheck the actually imported modules, not merely the old pinned paths.
    snapshot = read(Path(run) / 'SNAPSHOT.json')
    executed = [Path(__file__).resolve()]
    for name in ['patient_confidence.pipeline', 'patient_confidence.features',
                 'patient_confidence.modeling', 'patient_confidence.evaluation',
                 'patient_confidence.governance', 'patient_confidence.plots',
                 'event_count_smallcnn.counting']:
        executed.append(Path(importlib.import_module(name).__file__).resolve())
    for path in executed:
        expected = snapshot['pins'].get(str(path))
        if expected is None or file_hash(path) != expected:
            raise ValueError('EXECUTED_PROBABILITY_IMPORT_NOT_FROZEN:' + str(path))
    validate_inference(run)
    return pipeline.run_all(run)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    stages = parser.add_subparsers(dest='stage', required=True)
    prep = stages.add_parser('prepare')
    prep.add_argument('--baseline', type=Path, required=True)
    prep.add_argument('--prior', type=Path, required=True)
    prep.add_argument('--run', type=Path, required=True)
    fitting = stages.add_parser('fit')
    fitting.add_argument('--run', type=Path, required=True)
    args = parser.parse_args()
    result = prepare(args.baseline, args.prior, args.run) if args.stage == 'prepare' else fit(args.run)
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
