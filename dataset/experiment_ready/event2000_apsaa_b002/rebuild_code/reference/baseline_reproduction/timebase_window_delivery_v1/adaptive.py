"""Learn an AHI error-amplitude scale before independent final-100 calibration.

This adapter uses the CURRENT 10-second window readout and the five audited OOF
pairs. It never imports the old 70/30 workflow or a 30-second event aggregator.
The scale estimates a positive residual-amplitude proxy, not a patient probability
or an unbiased conditional error. Final temperature fitting is a separate branch.

The small conformal algebra below preserves conformal_ahi/core.py semantics;
source SHA256 a3a93cc7546ce6752530bb16861c68d4adc58d9f5f0ee118924b71a2a18e0acc.
The delivery SOURCE_RELEASE pins this implementation, not the mutable old package.
"""
from __future__ import annotations

import copy
from decimal import Decimal, ROUND_CEILING
import math
from pathlib import Path

import numpy as np

from timebase_window_current_v1 import probability as prob
from timebase_window_current_v1.inference import FEATURE_NAMES, FEATURE_REVISION, severity
from timebase_window_patient_v1 import workflow as wf


SCHEMA = 'CURRENT_window_learned_error_scale_v1'
CORE_SOURCE_SHA256 = 'a3a93cc7546ce6752530bb16861c68d4adc58d9f5f0ee118924b71a2a18e0acc'
ALPHA_GRID = (.1, 1., 10.)
COVERAGES = (.90, .95)
FIXED = dict(family='ridge_log_absolute_error', feature_set='reliability',
             target='log(abs(official_AHI - unchanged_point_AHI) + 1)',
             residual_offset=1., scale_floor=.01, scale_ceiling=1000.,
             selection_metric='strict_development_log_residual_MSE',
             probability_temperature_used=False)


def _seal(value, key='receipt_sha256'):
    result = copy.deepcopy(value)
    if key in result:
        raise ValueError('ALREADY_SEALED')
    result[key] = wf.digest(result)
    return result


def _check_seal(value, key='receipt_sha256'):
    body = copy.deepcopy(value)
    expected = body.pop(key, None)
    if expected != wf.digest(body):
        raise ValueError('SEALED_ADAPTIVE_ARTIFACT_CHANGED')


def _people(rows):
    return {r['canonical_person_id'] for r in rows}


def _positive_reference(row):
    value = row.get('reference_ahi')
    if value is None or isinstance(value, bool):
        raise ValueError('OFFICIAL_REFERENCE_AHI_REQUIRED')
    value = float(value)
    severity(value)
    return value


def _feature_matrix(features):
    for row in features:
        if set(row) != set(FEATURE_NAMES) or not np.isfinite([row[k] for k in FEATURE_NAMES]).all():
            raise ValueError('EXACT_INFERENCE_ONLY_FEATURES_REQUIRED')
    return prob._design(features, 'reliability')


def fit_error_scale(rows, source_models, *, alpha, protected_people):
    """Pure CPU fitting with explicit OOF provenance; no final CAL inputs."""
    protected = set(protected_people)
    if len(protected) != 125 or len(protected_people) != 125:
        raise ValueError('EXACT_125_PROTECTED_PEOPLE_REQUIRED')
    if float(alpha) not in ALPHA_GRID:
        raise ValueError('PREDECLARED_SCALE_GRID_REQUIRED')
    audit = prob.validate_evidence(rows, source_models, evidence_type='oof', forbidden_people=protected)
    x, names = _feature_matrix([r['features'] for r in rows])
    targets = np.log(np.asarray([abs(_positive_reference(r) - r['features']['ahi']) for r in rows]) + 1.)
    mean = x.mean(0)
    std = np.maximum(x.std(0), 1e-6)
    z = (x - mean) / std
    intercept = float(targets.mean())
    coef = np.linalg.solve(z.T @ z + float(alpha) * np.eye(z.shape[1]), z.T @ (targets - intercept))
    if not np.isfinite(coef).all():
        raise ValueError('NONFINITE_ERROR_SCALE_FIT')
    return _seal(dict(schema=SCHEMA, status='FITTED_FROZEN', fixed_configuration=FIXED,
        regularization_alpha=float(alpha), feature_revision=FEATURE_REVISION,
        design_names=names, mean=mean.tolist(), std=std.tolist(), coef=coef.tolist(), intercept=intercept,
        fit_people=sorted(_people(rows)), fit_records=sorted(r['record_id'] for r in rows),
        protected_people=sorted(protected), evidence_sha256=wf.digest(rows), evidence_audit=audit,
        source_checkpoint_pins={name: source_models[name]['checkpoint_sha256'] for name in audit['source_models']},
        calibration_outcomes_used=False, temperature_used=False), 'model_sha256')


def validate_scale_model(model):
    _check_seal(model, 'model_sha256')
    if (model.get('schema') != SCHEMA or model.get('status') != 'FITTED_FROZEN'
            or model.get('fixed_configuration') != FIXED or model.get('feature_revision') != FEATURE_REVISION
            or model.get('regularization_alpha') not in ALPHA_GRID
            or model.get('calibration_outcomes_used') is not False or model.get('temperature_used') is not False):
        raise ValueError('FROZEN_CURRENT_SCALE_MODEL_REQUIRED')
    _, names = _feature_matrix([])
    if model.get('design_names') != names:
        raise ValueError('SCALE_DESIGN_CHANGED')
    arrays = [np.asarray(model[k], float) for k in ('mean', 'std', 'coef')]
    if any(x.shape != (len(names),) or not np.isfinite(x).all() for x in arrays):
        raise ValueError('FINITE_SCALE_COEFFICIENTS_REQUIRED')
    if np.any(arrays[1] <= 0) or not math.isfinite(float(model['intercept'])):
        raise ValueError('VALID_SCALE_STANDARDIZATION_REQUIRED')
    if (len(set(model.get('protected_people', []))) != 125
            or len(model['protected_people']) != 125
            or set(model['fit_people']) & set(model['protected_people'])
            or len(model['fit_people']) != len(set(model['fit_people']))):
        raise ValueError('SCALE_PATIENT_ISOLATION_CHANGED')
    return model


def predict_scale(model, features):
    validate_scale_model(model)
    x, names = _feature_matrix(features)
    if names != model['design_names']:
        raise ValueError('SCALE_DESIGN_CHANGED')
    z = (x - np.asarray(model['mean'])) / np.asarray(model['std'])
    value = z @ np.asarray(model['coef']) + model['intercept']
    return np.exp(np.clip(value, math.log(FIXED['scale_floor']), math.log(FIXED['scale_ceiling'])))


def select_scale_candidates(training_rows, development_rows, sources, protected):
    """Inner B+C fit / outer A validation; dev people excluded from all fit sources."""
    train_people, dev_people = _people(training_rows), _people(development_rows)
    if not train_people or not dev_people or train_people & dev_people:
        raise ValueError('DISJOINT_STRICT_SCALE_DEVELOPMENT_REQUIRED')
    train_audit = prob.validate_evidence(training_rows, sources, evidence_type='oof',
                                         forbidden_people=set(protected) | dev_people)
    dev_audit = prob.validate_evidence(development_rows, sources, evidence_type='oof', forbidden_people=protected)
    truth = np.log(np.asarray([abs(_positive_reference(r) - r['features']['ahi']) for r in development_rows]) + 1.)
    scores = []
    for alpha in ALPHA_GRID:
        model = fit_error_scale(training_rows, sources, alpha=alpha, protected_people=protected)
        predictions = np.log(predict_scale(model, [r['features'] for r in development_rows]))
        scores.append(dict(regularization_alpha=alpha, log_residual_mse=float(np.mean((predictions - truth)**2)),
                           candidate_model_sha256=model['model_sha256']))
    chosen = min(scores, key=lambda r: (r['log_residual_mse'], r['regularization_alpha']))
    receipt = _seal(dict(status='FROZEN', strict_development_verified=True,
        training_people=sorted(train_people), selection_people=sorted(dev_people),
        training_evidence_sha256=wf.digest(training_rows), development_evidence_sha256=wf.digest(development_rows),
        training_evidence_audit=train_audit, development_evidence_audit=dev_audit,
        fixed_configuration=FIXED, chosen_alpha=chosen['regularization_alpha'],
        final_calibration_used=False, probability_temperature_used=False))
    return receipt, scores


def _verify_delivery(main, patient, out, pins):
    wf.verify_patient_release(main, patient, pins)
    release = wf.verify_release(out, pins)
    if (release.get('main_source_release_sha256') != wf.sha(main / 'SOURCE_RELEASE.json')
            or release.get('patient_source_release_sha256') != wf.sha(patient / 'SOURCE_RELEASE.json')):
        raise ValueError('DELIVERY_SOURCE_LINEAGE_CHANGED')
    if Path(__file__).resolve() != (out / 'code/timebase_window_delivery_v1/adaptive.py').resolve():
        raise ValueError('ADAPTIVE_IMPORTED_OUTSIDE_FROZEN_DELIVERY')
    return release


def _before_access(patient):
    for relative in ('CALIBRATION_ACCESS.json', 'calibration/PREDICTION_RESULT.json', 'calibration/REFERENCES.json'):
        if (patient / relative).exists():
            raise ValueError('SCALE_TRAINING_FORBIDDEN_AFTER_FINAL100_ACCESS')


def _audited_inputs(main, patient, out):
    pins = {}
    _verify_delivery(main, patient, out, pins)
    audit, plan, groups, sources = wf.audit_oof(main)
    audit = copy.deepcopy(audit)
    audit['artifact_sha256'].update(pins)
    audit['delivery_source_release_sha256'] = wf.sha(out / 'SOURCE_RELEASE.json')
    audit['patient_source_release_sha256'] = wf.sha(patient / 'SOURCE_RELEASE.json')
    return audit, plan, groups, sources


def select_scale(main, patient, out):
    main, patient, out = (Path(p).resolve() for p in (main, patient, out))
    _before_access(patient)
    audit, plan, groups, sources = _audited_inputs(main, patient, out)
    receipt, comparison = select_scale_candidates(groups['inner_1'] + groups['inner_2'], groups['outer_0'],
                                                  sources, audit['protected_people'])
    wf.immutable(out / 'SCALE_OOF_ADMISSION.json', audit)
    wf.immutable(out / 'SCALE_DEVELOPMENT_COMPARISON.json', dict(schema=SCHEMA, rows=comparison,
        scope='strict development selection; not independent test', final_calibration_used=False))
    result = _seal(dict(schema=SCHEMA, status='FROZEN', fixed_configuration=FIXED,
        alpha_grid=list(ALPHA_GRID), chosen_alpha=receipt['chosen_alpha'], selection_receipt=receipt,
        oof_admission_sha256=wf.sha(out / 'SCALE_OOF_ADMISSION.json'),
        comparison_sha256=wf.sha(out / 'SCALE_DEVELOPMENT_COMPARISON.json'),
        main_source_release_sha256=wf.sha(main / 'SOURCE_RELEASE.json'),
        patient_source_release_sha256=wf.sha(patient / 'SOURCE_RELEASE.json'),
        delivery_source_release_sha256=wf.sha(out / 'SOURCE_RELEASE.json'),
        plan_sha256=plan['plan_sha256'], calibration_people=plan['calibration_people'],
        protected_people=audit['protected_people'], final_calibration_used=False,
        standard_comparator=True, adaptive_prespecified_primary=True))
    wf.verify_pins(audit['artifact_sha256'])
    _before_access(patient)
    wf.immutable(out / 'SCALE_SELECTION.json', result)
    return result


def _frozen_scale_selection(main, patient, out):
    audit, plan, groups, sources = _audited_inputs(main, patient, out)
    selection = wf.read(out / 'SCALE_SELECTION.json')
    _check_seal(selection)
    comparison = wf.read(out / 'SCALE_DEVELOPMENT_COMPARISON.json')
    expected_receipt, expected_scores = select_scale_candidates(groups['inner_1'] + groups['inner_2'],
        groups['outer_0'], sources, audit['protected_people'])
    if (selection.get('status') != 'FROZEN' or selection.get('fixed_configuration') != FIXED
            or selection.get('alpha_grid') != list(ALPHA_GRID)
            or selection.get('chosen_alpha') != expected_receipt['chosen_alpha']
            or selection.get('selection_receipt') != expected_receipt
            or comparison.get('rows') != expected_scores
            or selection.get('final_calibration_used') is not False
            or selection.get('plan_sha256') != plan['plan_sha256']
            or selection.get('calibration_people') != plan['calibration_people']
            or selection.get('protected_people') != audit['protected_people']
            or wf.read(out / 'SCALE_OOF_ADMISSION.json') != audit
            or selection.get('oof_admission_sha256') != wf.sha(out / 'SCALE_OOF_ADMISSION.json')
            or selection.get('comparison_sha256') != wf.sha(out / 'SCALE_DEVELOPMENT_COMPARISON.json')
            or selection.get('main_source_release_sha256') != wf.sha(main / 'SOURCE_RELEASE.json')
            or selection.get('patient_source_release_sha256') != wf.sha(patient / 'SOURCE_RELEASE.json')
            or selection.get('delivery_source_release_sha256') != wf.sha(out / 'SOURCE_RELEASE.json')):
        raise ValueError('FROZEN_ERROR_SCALE_SELECTION_CHANGED')
    return selection, audit, plan, groups, sources


def fit_scale(main, patient, out):
    main, patient, out = (Path(p).resolve() for p in (main, patient, out))
    _before_access(patient)
    selection, audit, plan, groups, sources = _frozen_scale_selection(main, patient, out)
    rows = sum((groups[name] for name in ('outer_0', 'outer_1', 'outer_2')), [])
    if len(rows) != 1913 or _people(rows) != set(plan['target_people']):
        raise ValueError('EXACT_1913_OUTER_SCALE_FIT_REQUIRED')
    model = fit_error_scale(rows, sources, alpha=selection['chosen_alpha'], protected_people=audit['protected_people'])
    path = out / 'models/ERROR_SCALE.json'
    wf.immutable(path, model)
    result = _seal(dict(schema=SCHEMA, status='FITTED_FROZEN', fit_people=1913,
        target_people=sorted(plan['target_people']), protected_people=audit['protected_people'],
        calibration_people=plan['calibration_people'], scale_selection_sha256=wf.sha(out / 'SCALE_SELECTION.json'),
        oof_admission_sha256=wf.sha(out / 'SCALE_OOF_ADMISSION.json'),
        model_path=str(path), model_file_sha256=wf.sha(path), model_sha256=model['model_sha256'],
        final_calibration_used=False, probability_temperature_used=False))
    wf.verify_pins(audit['artifact_sha256'])
    _before_access(patient)
    wf.immutable(out / 'SCALE_FIT.json', result)
    return result


def validate_scale_freeze(main, patient, out):
    """Read-only final100 gate: independently recheck actual OOF inputs and fit."""
    main, patient, out = (Path(p).resolve() for p in (main, patient, out))
    selection, audit, plan, groups, sources = _frozen_scale_selection(main, patient, out)
    fit = wf.read(out / 'SCALE_FIT.json')
    _check_seal(fit)
    path = out / 'models/ERROR_SCALE.json'
    model = wf.read(path)
    validate_scale_model(model)
    rows = sum((groups[name] for name in ('outer_0', 'outer_1', 'outer_2')), [])
    expected = fit_error_scale(rows, sources, alpha=selection['chosen_alpha'], protected_people=audit['protected_people'])
    if (fit.get('status') != 'FITTED_FROZEN' or fit.get('fit_people') != 1913 or len(rows) != 1913
            or fit.get('target_people') != sorted(plan['target_people'])
            or model['fit_people'] != sorted(plan['target_people']) or model != expected
            or fit.get('protected_people') != audit['protected_people']
            or fit.get('calibration_people') != plan['calibration_people']
            or fit.get('model_path') != str(path) or fit.get('model_file_sha256') != wf.sha(path)
            or fit.get('model_sha256') != model['model_sha256']
            or fit.get('scale_selection_sha256') != wf.sha(out / 'SCALE_SELECTION.json')
            or fit.get('oof_admission_sha256') != wf.sha(out / 'SCALE_OOF_ADMISSION.json')
            or fit.get('final_calibration_used') is not False or fit.get('probability_temperature_used') is not False):
        raise ValueError('IMMUTABLE_ERROR_SCALE_FIT_CHANGED')
    pins = dict(audit['artifact_sha256'])
    for relative in ('SCALE_SELECTION.json', 'SCALE_FIT.json', 'SCALE_OOF_ADMISSION.json',
                     'SCALE_DEVELOPMENT_COMPARISON.json', 'models/ERROR_SCALE.json'):
        wf.pin(out / relative, pins)
    wf.verify_pins(pins)
    return dict(selection=selection, fit=fit, model=model, audit=audit, artifact_sha256=pins)


def finite_sample_quantile(scores, coverage):
    """Exact 1-based ceil((n+1)*coverage) order statistic; no interpolation."""
    if isinstance(coverage, bool):
        raise ValueError('INVALID_COVERAGE')
    target = Decimal(str(coverage))
    if not target.is_finite() or not Decimal(0) < target < Decimal(1):
        raise ValueError('INVALID_COVERAGE')
    values = []
    for value in scores:
        if isinstance(value, bool) or not math.isfinite(float(value)) or value < 0:
            raise ValueError('FINITE_NONNEGATIVE_CALIBRATION_SCORES_REQUIRED')
        values.append(float(value))
    if not values:
        raise ValueError('EMPTY_CALIBRATION_SET')
    rank = int((Decimal(len(values) + 1) * target).to_integral_value(rounding=ROUND_CEILING))
    return math.inf if rank > len(values) else sorted(values)[rank - 1]


def _interval(point, quantile, scale):
    if not math.isfinite(point) or point < 0 or not math.isfinite(scale) or scale <= 0:
        raise ValueError('VALID_POINT_AND_POSITIVE_SCALE_REQUIRED')
    if math.isnan(quantile) or quantile < 0:
        raise ValueError('VALID_CONFORMAL_QUANTILE_REQUIRED')
    lower, upper = max(0., point - quantile * scale), point + quantile * scale
    edges = (0., 5., 15., 30., math.inf)
    candidates = [i for i in range(4) if upper >= edges[i] and lower < edges[i + 1]]
    return dict(lower=lower, upper=upper, candidate_severities=candidates,
        crossed_thresholds=[t for t in (5., 15., 30.) if lower < t <= upper],
        requires_review=len(candidates) != 1, auto_classify=len(candidates) == 1,
        automatic_severity=candidates[0] if len(candidates) == 1 else None)


def fit_interval_calibrator(model, rows, source_models, *, expected_people):
    """Pure final100 algebra after source/outcome admission by the orchestration."""
    validate_scale_model(model)
    expected, protected = set(expected_people), set(model['protected_people'])
    if len(expected) != 100 or len(expected_people) != 100 or len(rows) != 100 or _people(rows) != expected:
        raise ValueError('EXACT_PREDECLARED_100_INTERVAL_CALIBRATION_REQUIRED')
    if not expected <= protected or expected & set(model['fit_people']):
        raise ValueError('CALIBRATION_OVERLAPS_SCALE_FIT')
    audit = prob.validate_evidence(rows, source_models, evidence_type='independent_calibration')
    for identity in audit['source_models']:
        source = source_models[identity]
        touched = set().union(*(set(source[k]) for k in ('train_people', 'calibration_people', 'selection_people')))
        if touched & protected:
            raise ValueError('PROTECTED_PERSON_USED_BY_CALIBRATION_SOURCE')
    errors = np.asarray([abs(_positive_reference(r) - r['features']['ahi']) for r in rows])
    scales = predict_scale(model, [r['features'] for r in rows])
    methods = {}
    for name, scores in (('standard', errors), ('adaptive', errors / scales)):
        methods[name] = dict(quantiles={str(int(c * 100)): finite_sample_quantile(scores, c) for c in COVERAGES})
    return _seal(dict(schema=SCHEMA, status='CALIBRATED', scale_model=model,
        scale_model_sha256=model['model_sha256'], calibration_people=sorted(expected),
        calibration_evidence_sha256=wf.digest(rows), calibration_audit=audit,
        source_checkpoint_pins={key: source_models[key]['checkpoint_sha256'] for key in audit['source_models']},
        methods=methods, finite_sample_ranks={'90': 91, '95': 96},
        standard_comparator=True, adaptive_prespecified_primary=True,
        point_unchanged=True, probability_temperature_used=False,
        coverage_scope='marginal for exchangeable calibration and future patients; external shift not guaranteed',
        patient_specific_probability=False, core_source_sha256=CORE_SOURCE_SHA256), 'calibrator_sha256')


def _validate_calibrator(calibrator):
    _check_seal(calibrator, 'calibrator_sha256')
    validate_scale_model(calibrator['scale_model'])
    if (calibrator.get('schema') != SCHEMA or calibrator.get('status') != 'CALIBRATED'
            or calibrator.get('scale_model_sha256') != calibrator['scale_model']['model_sha256']
            or calibrator.get('point_unchanged') is not True
            or calibrator.get('probability_temperature_used') is not False
            or len(set(calibrator.get('calibration_people', []))) != 100
            or len(calibrator['calibration_people']) != 100
            or calibrator.get('finite_sample_ranks') != {'90': 91, '95': 96}
            or set(calibrator.get('methods', {})) != {'standard', 'adaptive'}):
        raise ValueError('FROZEN_STANDARD_AND_ADAPTIVE_CALIBRATOR_REQUIRED')
    for method in calibrator['methods'].values():
        qs = method.get('quantiles', {})
        if set(qs) != {'90', '95'} or any(not math.isfinite(float(q)) or q < 0 for q in qs.values()) or qs['95'] < qs['90']:
            raise ValueError('FINITE_ORDERED_FINAL100_QUANTILES_REQUIRED')


def predict_intervals(point, features, calibrator):
    """Label-free composition; caller checks file pins once before deployment."""
    _validate_calibrator(calibrator)
    raw = point.get('predicted_ahi')
    failed = point.get('status') != 'SUCCESS' or raw is None
    if not failed:
        failed = isinstance(raw, bool) or not math.isfinite(float(raw)) or float(raw) < 0
    result = dict(record_id=point.get('record_id'), canonical_person_id=point.get('canonical_person_id'),
        status='FAILED' if failed else 'SUCCESS', point_ahi=None if failed else float(raw),
        learned_scale=None, point_unchanged=True, intervals={},
        failure_reasons=list(point.get('failure_reasons', [])) if failed else [])
    if failed:
        if not result['failure_reasons']:
            result['failure_reasons'] = ['invalid_or_failed_point_prediction']
        empty = dict(lower=None, upper=None, candidate_severities=[], crossed_thresholds=[],
                     requires_review=True, auto_classify=False, automatic_severity=None)
        result['intervals'] = {name: {c: copy.deepcopy(empty) for c in ('90', '95')} for name in ('standard', 'adaptive')}
        return result
    if features is None or not math.isclose(float(features['ahi']), float(raw), rel_tol=0, abs_tol=1e-10):
        raise ValueError('UNCHANGED_POINT_FEATURE_BINDING_REQUIRED')
    scale = float(predict_scale(calibrator['scale_model'], [features])[0])
    result['learned_scale'] = scale
    for name, current_scale in (('standard', 1.), ('adaptive', scale)):
        result['intervals'][name] = {}
        for c in ('90', '95'):
            interval = _interval(float(raw), float(calibrator['methods'][name]['quantiles'][c]), current_scale)
            if point.get('review_required', False):
                interval.update(requires_review=True, auto_classify=False, automatic_severity=None)
            result['intervals'][name][c] = interval
    return result


def evaluate_intervals(rows, predictions, *, scope):
    """Keep failures in coverage/automation denominators; never select a method."""
    if not scope or len(rows) != len(predictions) or not rows:
        raise ValueError('EXPLICIT_SCOPE_AND_MATCHING_PATIENT_POPULATION_REQUIRED')
    ids = [r['record_id'] for r in rows]
    if (len(ids) != len(set(ids)) or len(_people(rows)) != len(rows)
            or ids != [r.get('record_id') for r in predictions]):
        raise ValueError('FIXED_ORDERED_UNIQUE_INTERVAL_POPULATION_REQUIRED')
    valid = []
    missing = []
    for row, prediction in zip(rows, predictions):
        if row.get('canonical_person_id') != prediction.get('canonical_person_id'):
            raise ValueError('INTERVAL_PERSON_BINDING_CHANGED')
        try:
            truth = _positive_reference(row)
        except (ValueError, TypeError):
            missing.append(row['record_id'])
            continue
        valid.append((truth, prediction))
    output = {}
    for name in ('standard', 'adaptive'):
        output[name] = {}
        for c in ('90', '95'):
            covered = failed = automatic = wrong = 0
            widths = []
            by_grade = {str(k): dict(n=0, covered=0, failures=0) for k in range(4)}
            for truth, prediction in valid:
                bucket = by_grade[str(severity(truth))]
                bucket['n'] += 1
                interval = prediction['intervals'][name][c]
                if prediction.get('status') != 'SUCCESS' or interval.get('lower') is None or interval.get('upper') is None:
                    failed += 1; bucket['failures'] += 1
                    continue
                lower, upper = float(interval['lower']), float(interval['upper'])
                if not math.isfinite(lower) or math.isnan(upper) or lower < 0 or upper < lower:
                    raise ValueError('INVALID_INTERVAL_ARTIFACT')
                edges = (0., 5., 15., 30., math.inf)
                candidates = [k for k in range(4) if upper >= edges[k] and lower < edges[k + 1]]
                crossed = [t for t in (5., 15., 30.) if lower < t <= upper]
                if (interval.get('candidate_severities') != candidates or interval.get('crossed_thresholds') != crossed
                        or (interval['auto_classify'] and (len(candidates) != 1 or interval['requires_review']
                            or interval.get('automatic_severity') != candidates[0]))
                        or (not interval['auto_classify'] and not interval['requires_review'])):
                    raise ValueError('INTERVAL_CLASS_FLAGS_CHANGED')
                covered_here = lower <= truth <= upper
                covered += covered_here; bucket['covered'] += covered_here
                widths.append(upper - lower)
                if interval['auto_classify'] and not interval['requires_review']:
                    automatic += 1
                    wrong += interval['automatic_severity'] != severity(truth)
            n = len(valid)
            for bucket in by_grade.values():
                bucket['coverage'] = bucket['covered'] / bucket['n'] if bucket['n'] else None
            output[name][c] = dict(target_coverage=int(c) / 100., reference_patients=n,
                covered=int(covered), actual_coverage=covered / n if n else None, failed_predictions=failed,
                width_patients=len(widths), mean_width=float(np.mean(widths)) if widths else None,
                median_width=float(np.median(widths)) if widths else None,
                width_p90=float(np.quantile(widths, .9)) if widths else None,
                per_reference_grade=by_grade, automatic_patients=automatic,
                automatic_fraction=automatic / n if n else None,
                reviewed_patients=n - automatic,
                grading_error_rate_among_automatic=wrong / automatic if automatic else None,
                unconditional_automatic_error_rate=wrong / n if n else None)
    return dict(schema=SCHEMA, scope=scope, patients=len(rows), metrics=output,
        missing_reference_record_ids=missing, failures_count_as_noncoverage=True,
        class_conditional_coverage_guaranteed=False, automatic_subset_error_guaranteed=False,
        methods_selected_using_these_outcomes=False)


def calibrate_intervals(main, patient, out):
    main, patient, out = (Path(p).resolve() for p in (main, patient, out))
    from .common import verify_precalibration_freeze
    verify_precalibration_freeze(main, patient, out)
    frozen = validate_scale_freeze(main, patient, out)
    selection, audit = wf._frozen_selection(main, patient)
    fit = wf.read(patient / 'PATIENT_FIT.json')
    if (fit.get('status') != 'FITTED_NOT_CALIBRATED' or fit.get('fit_people') != 1913
            or fit.get('method_selection_sha256') != wf.sha(patient / 'METHOD_SELECTION.json')
            or fit.get('oof_admission_sha256') != wf.sha(patient / 'OOF_ADMISSION.json')
            or set(fit.get('models', {})) != set(selection['selected_methods'])):
        raise ValueError('FROZEN_PROBABILITY_FIT_BEFORE_CALIBRATION_REQUIRED')
    pins = dict(frozen['artifact_sha256'])
    for item in fit['models'].values():
        wf.pin(item['path'], pins, item['sha256'])
        prob._validate_model(wf.read(item['path']))
    bundle = wf.calibration_bundle(main, patient, selection, audit)
    if selection['calibration_people'] != frozen['selection']['calibration_people']:
        raise ValueError('PROBABILITY_AND_INTERVAL_CALIBRATION_PEOPLE_DIFFER')
    result = fit_interval_calibrator(frozen['model'], bundle['rows'], bundle['source_models'],
                                    expected_people=selection['calibration_people'])
    result.pop('calibrator_sha256')
    pins.update(bundle['artifact_sha256'])
    for relative in ('METHOD_SELECTION.json', 'PATIENT_FIT.json', 'OOF_ADMISSION.json', 'CALIBRATION_ACCESS.json'):
        wf.pin(patient / relative, pins)
    result.update(scale_selection_sha256=wf.sha(out / 'SCALE_SELECTION.json'),
        scale_fit_sha256=wf.sha(out / 'SCALE_FIT.json'), artifact_sha256=pins,
        calibration_prediction_sha256=wf.sha(patient / 'calibration/PREDICTION_RESULT.json'),
        precalibration_freeze_sha256=wf.pin(out / 'PRECALIBRATION_FREEZE.json', pins))
    result = _seal(result, 'calibrator_sha256')
    wf.verify_pins(pins)
    wf.immutable(out / 'INTERVAL_CALIBRATOR.json', result)
    predictions = []
    for row in bundle['rows']:
        point = dict(status='SUCCESS', record_id=row['record_id'], canonical_person_id=row['canonical_person_id'],
                     predicted_ahi=row['features']['ahi'])
        predictions.append(predict_intervals(point, row['features'], result))
    report = dict(schema=SCHEMA, status='CALIBRATED', people=100,
        calibrator_sha256=wf.sha(out / 'INTERVAL_CALIBRATOR.json'),
        predictions=predictions, metrics=evaluate_intervals(bundle['rows'], predictions,
            scope='100-person interval calibration fitting; not independent test'),
        probability_temperature_used=False, independent_test_results_pending=True)
    wf.verify_pins(pins)
    wf.immutable(out / 'INTERVAL_CALIBRATION_RESULT.json', report)
    return report
