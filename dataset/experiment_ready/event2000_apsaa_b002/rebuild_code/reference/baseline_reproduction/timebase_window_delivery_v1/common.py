"""Immutable deployment identity and a joint probability/scale calibration gate."""
from __future__ import annotations
import hashlib
import json
import math
from pathlib import Path

SCHEMA = 'CURRENT_window_complete_patient_delivery_v1'


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def immutable(path, value):
    from timebase_window_current_v1.runtime import write
    path = Path(path)
    if path.exists():
        if read(path) != value:
            raise ValueError('IMMUTABLE_DELIVERY_ARTIFACT_CHANGED:' + str(path))
    else:
        write(path, value)


def verify_pins(pins):
    if not isinstance(pins, dict) or not pins:
        raise ValueError('NONEMPTY_DELIVERY_PINS_REQUIRED')
    for path, expected in pins.items():
        if sha(path) != expected:
            raise ValueError('DELIVERY_FROZEN_ARTIFACT_CHANGED:' + str(path))


def seal(value):
    value = dict(value)
    value['receipt_sha256'] = digest(value)
    return value


def verify_seal(value):
    unsealed = dict(value)
    claimed = unsealed.pop('receipt_sha256', None)
    if claimed != digest(unsealed):
        raise ValueError('DELIVERY_RECEIPT_CHANGED')


def verify_delivery(main, patient, delivery):
    from timebase_window_patient_v1.workflow import verify_release, verify_patient_release
    main, patient, delivery = map(lambda p: Path(p).resolve(), (main, patient, delivery))
    pins = {}
    release = verify_release(delivery, pins)
    verify_patient_release(main, patient, pins)
    if (release.get('main_source_release_sha256') != sha(main / 'SOURCE_RELEASE.json')
            or release.get('patient_source_release_sha256') != sha(patient / 'SOURCE_RELEASE.json')):
        raise ValueError('DELIVERY_PARENT_RELEASE_CHANGED')
    if Path(__file__).resolve() != (delivery / 'code/timebase_window_delivery_v1/common.py').resolve():
        raise ValueError('DELIVERY_CODE_OUTSIDE_FROZEN_RELEASE')
    cfg = read(delivery / 'CONFIG.json')
    for key, path in (('main_run', main), ('patient_run', patient), ('delivery_run', delivery)):
        if Path(cfg[key]).resolve() != path:
            raise ValueError('DELIVERY_PATH_BINDING_CHANGED:' + key)
    if cfg.get('primary_probability_selection') != 'strict_development_NLL_before_final_calibration':
        raise ValueError('PREDECLARED_PROBABILITY_SELECTION_REQUIRED')
    return dict(config=cfg, artifact_sha256=pins)


def choose_primary(selection, comparison):
    """Choose only among frozen development choices, without calibration data."""
    choices = []
    for name, chosen in selection['selected_methods'].items():
        candidates = [row for row in comparison['rows']
                      if row['method'] == name and row['configuration'] == chosen['configuration']]
        if len(candidates) != 1:
            raise ValueError('EXACT_FROZEN_DEVELOPMENT_CHOICE_REQUIRED')
        nll = float(candidates[0]['metrics']['nll'])
        if not math.isfinite(nll):
            raise ValueError('FINITE_DEVELOPMENT_NLL_REQUIRED')
        choices.append((nll, name))
    if not choices:
        raise ValueError('NONEMPTY_FROZEN_COMPARISON_REQUIRED')
    return min(choices)[1]


def pin_main_models(main, pins):
    """Freeze actual weights and decoders before any protected calibration access."""
    models = {}
    for task in ('respiratory', 'sleep'):
        folder = Path(main) / 'models' / task / 'checkpoints'
        result = read(folder / 'RESULT.json')
        decoder = read(folder / 'DECODER.json')
        checkpoint_sha = sha(folder / 'best_model.pt')
        decoder_sha = sha(folder / 'DECODER.json')
        if (result.get('status') != 'COMPLETE'
                or result.get('checkpoint_sha256') != checkpoint_sha
                or result.get('decoder_sha256') != decoder_sha
                or decoder.get('checkpoint_sha256') != checkpoint_sha):
            raise ValueError('COMPLETE_FROZEN_MAIN_MODELS_REQUIRED')
        for filename in ('RESULT.json', 'DECODER.json', 'best_model.pt', 'TRAINING_POOL.json'):
            path = str(folder / filename)
            actual = sha(path)
            if path in pins and pins[path] != actual:
                raise ValueError('MAIN_MODEL_CHANGED_AFTER_PRECALIBRATION_FREEZE')
            pins[path] = actual
        models[task] = dict(checkpoint_sha256=checkpoint_sha, decoder_sha256=decoder_sha)
    return models


def freeze_before_calibration(main, patient, delivery):
    """Must run before ANY final-100 signal or outcome access in this workflow."""
    from timebase_window_current_v1 import probability as prob
    from timebase_window_patient_v1.workflow import _frozen_selection
    from .adaptive import validate_scale_freeze
    main, patient, delivery = map(lambda p: Path(p).resolve(), (main, patient, delivery))
    own = verify_delivery(main, patient, delivery)
    destination = delivery / 'PRECALIBRATION_FREEZE.json'
    if destination.exists():
        return verify_precalibration_freeze(main, patient, delivery)
    if (patient / 'CALIBRATION_ACCESS.json').exists() or (patient / 'calibration/REFERENCES.json').exists():
        raise ValueError('FINAL100_ALREADY_OPENED_BEFORE_SCALE_AND_PROBABILITY_FREEZE')
    selection, audit = _frozen_selection(main, patient)
    fit = read(patient / 'PATIENT_FIT.json')
    if (fit.get('status') != 'FITTED_NOT_CALIBRATED' or fit.get('fit_people') != 1913
            or fit.get('method_selection_sha256') != sha(patient / 'METHOD_SELECTION.json')
            or fit.get('oof_admission_sha256') != sha(patient / 'OOF_ADMISSION.json')
            or set(fit.get('models', {})) != set(selection['selected_methods'])):
        raise ValueError('ALL_PROBABILITY_MODELS_MUST_BE_FITTED_BEFORE_ACCESS')
    pins = dict(own['artifact_sha256'])
    pins.update(audit['artifact_sha256'])
    for name in ('METHOD_SELECTION.json', 'DEVELOPMENT_COMPARISON.json', 'PATIENT_FIT.json', 'OOF_ADMISSION.json'):
        pins[str(patient / name)] = sha(patient / name)
    for name, item in fit['models'].items():
        path = Path(item['path']).resolve()
        if path != (patient / 'models' / (name + '.json')).resolve() or sha(path) != item['sha256']:
            raise ValueError('PROBABILITY_MODEL_BINDING_CHANGED')
        model = read(path)
        prob._validate_model(model)
        if (model.get('status') != 'FITTED_NOT_CALIBRATED'
                or model['fit_people'] != sorted(audit['target_people'])
                or model['protected_people'] != sorted(audit['protected_people'])
                or model.get('fit_sha256') != item.get('fit_sha256')
                or model.get('method_selection_receipt') != selection['selected_methods'][name]['selection_receipt']):
            raise ValueError('UNCALIBRATED_FULL_OOF_MODEL_REQUIRED')
        pins[str(path)] = sha(path)
    scale = validate_scale_freeze(main, patient, delivery)
    pins.update(scale['artifact_sha256'])
    main_models = pin_main_models(main, pins)
    manifest = delivery / 'EVALUATION_MANIFEST.json'
    evaluation = read(manifest)
    if evaluation.get('status') != 'FROZEN' or evaluation.get('reference_outcomes_read') is not False:
        raise ValueError('FROZEN_OUTCOME_BLIND_EVALUATION_MANIFEST_REQUIRED')
    pins[str(manifest)] = sha(manifest)
    primary = choose_primary(selection, read(patient / 'DEVELOPMENT_COMPARISON.json'))
    value = seal(dict(schema=SCHEMA, status='FROZEN', primary_method=primary,
        probability_selection='strict_development_NLL_before_final_calibration',
        probability_and_scale_fitted=True, calibration_people=100,
        main_models=main_models,
        calibration_outcomes_read=False, calibration_signals_opened=False,
        standard_and_adaptive_methods_predeclared=True,
        scale_uses_calibrated_class_probabilities=False,
        artifact_sha256=pins))
    verify_pins(pins)
    immutable(destination, value)
    return value


def verify_precalibration_freeze(main, patient, delivery):
    verify_delivery(main, patient, delivery)
    value = read(Path(delivery) / 'PRECALIBRATION_FREEZE.json')
    verify_seal(value)
    if (value.get('schema') != SCHEMA or value.get('status') != 'FROZEN'
            or value.get('probability_and_scale_fitted') is not True
            or value.get('calibration_outcomes_read') is not False
            or value.get('scale_uses_calibrated_class_probabilities') is not False):
        raise ValueError('JOINT_PRECALIBRATION_FREEZE_REQUIRED')
    verify_pins(value['artifact_sha256'])
    return value


def freeze_deployment(main, patient, delivery):
    from timebase_window_current_v1 import probability as prob
    from .adaptive import _validate_calibrator
    main, patient, delivery = map(lambda p: Path(p).resolve(), (main, patient, delivery))
    pre = verify_precalibration_freeze(main, patient, delivery)
    pins = dict(pre['artifact_sha256'])
    pins[str(delivery / 'PRECALIBRATION_FREEZE.json')] = sha(delivery / 'PRECALIBRATION_FREEZE.json')
    cal = read(patient / 'CALIBRATION_RESULT.json')
    interval = read(delivery / 'INTERVAL_CALIBRATOR.json')
    if cal.get('status') != 'CALIBRATED' or interval.get('status') != 'CALIBRATED':
        raise ValueError('PROBABILITY_AND_INTERVAL_CALIBRATION_REQUIRED')
    fitted = read(patient / 'PATIENT_FIT.json')
    if set(cal.get('models', {})) != set(fitted['models']):
        raise ValueError('ALL_PREDECLARED_PROBABILITY_COMPARATORS_REQUIRED')
    _validate_calibrator(interval)
    if interval.get('precalibration_freeze_sha256') != sha(delivery / 'PRECALIBRATION_FREEZE.json'):
        raise ValueError('INTERVAL_PRECALIBRATION_BINDING_CHANGED')
    for bundle in (cal['calibration_evidence_artifact_sha256'], interval['artifact_sha256']):
        verify_pins(bundle)
        if any(path in pins and pins[path] != expected for path, expected in bundle.items()):
            raise ValueError('CALIBRATION_SOURCE_DIFFERS_FROM_FROZEN_MODEL')
        pins.update(bundle)
    methods = {}
    for name, item in cal['models'].items():
        path = Path(item['model_path']).resolve()
        if path != (patient / 'calibrated' / (name + '.json')).resolve() or sha(path) != item['model_sha256']:
            raise ValueError('CALIBRATED_MODEL_PATH_OR_HASH_CHANGED')
        model = read(path)
        prob._validate_model(model)
        if (model.get('status') != 'CALIBRATED' or len(model['calibration_people']) != 100
                or model['calibration_people'] != interval['calibration_people']):
            raise ValueError('FINAL100_CALIBRATED_MODEL_REQUIRED')
        methods[name] = str(path)
        pins[str(path)] = sha(path)
    if pre['primary_method'] not in methods:
        raise ValueError('PREDECLARED_PRIMARY_MODEL_MISSING')
    for path in (patient / 'CALIBRATION_RESULT.json', patient / 'CALIBRATION_ACCESS.json',
                 delivery / 'INTERVAL_CALIBRATOR.json', delivery / 'INTERVAL_CALIBRATION_RESULT.json'):
        pins[str(path)] = sha(path)
    models = pin_main_models(main, pins)
    if models != pre['main_models']:
        raise ValueError('MAIN_MODELS_DIFFER_FROM_PRECALIBRATION_FREEZE')
    value = seal(dict(schema=SCHEMA, status='FROZEN', primary_method=pre['primary_method'],
        probability_models=methods, interval_calibrator=str(delivery / 'INTERVAL_CALIBRATOR.json'),
        main_models=models, artifact_sha256=pins, input_protocol='original_four_channel_32Hz_80s10s',
        point_formula='window_clusters * 3600 / predicted_sleep_seconds',
        calibration_metrics_are_test=False, new_patient_labels_required=False))
    verify_pins(pins)
    immutable(delivery / 'DEPLOYMENT_FREEZE.json', value)
    return value


def validate_deployment(main, patient, delivery):
    verify_delivery(main, patient, delivery)
    value = read(Path(delivery) / 'DEPLOYMENT_FREEZE.json')
    verify_seal(value)
    if value.get('status') != 'FROZEN' or value.get('schema') != SCHEMA:
        raise ValueError('COMPLETE_FROZEN_DEPLOYMENT_REQUIRED')
    verify_pins(value['artifact_sha256'])
    result = dict(value)
    result['config'] = read(Path(delivery) / 'CONFIG.json')
    return result
