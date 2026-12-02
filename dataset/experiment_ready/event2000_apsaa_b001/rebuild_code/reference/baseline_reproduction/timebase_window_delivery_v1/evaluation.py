"""Frozen CURRENT external-cohort evaluation with deferred reference access.

The complete existing MESA/MrOS population is fixed before final calibration.
Historical registrations are audited as metadata, not assumed to be a new
study-blind test. Per-record failures remain in the frozen population and in
coverage/automation denominators. No external result tunes any model or rule.
"""
from __future__ import annotations

from collections import Counter
import csv
import hashlib
import json
import math
from pathlib import Path
import time

import numpy as np

from .inputs import read, write, sha, digest, require, prepare_record, verify_row

SCHEMA = 'CURRENT_frozen_external_window_delivery_evaluation_v1'
EXPECTED_COHORT_RECORDS = {'mesa': 1874, 'mros1': 2738, 'mros2': 930}
METADATA_FIELDS = frozenset(('record_id', 'person_id', 'canonical_person_id', 'cohort', 'role',
    'analysis_role', 'usage_role', 'evaluation_group', 'parent_partition', 'source', 'registered_source',
    'source_manifest', 'source_sha256', 'clinical_source', 'protocol', 'protocol_family', 'split',
    'prepared_path', 'prepared_sha256', 'new_input_status'))


def _space(text, offset):
    while offset < len(text) and text[offset].isspace(): offset += 1
    return offset


def _skip(text, offset):
    """Skip JSON syntax without decoding ignored clinical scalar values."""
    start = offset = _space(text, offset)
    require(offset < len(text), 'INCOMPLETE_METADATA_JSON')
    if text[offset] == '"':
        offset += 1
        while offset < len(text):
            if text[offset] == '\\': offset += 2
            elif text[offset] == '"': return offset + 1
            else: offset += 1
        raise ValueError('UNTERMINATED_METADATA_STRING')
    if text[offset] in '[{':
        closing = ']' if text[offset] == '[' else '}'
        offset += 1
        while True:
            offset = _space(text, offset)
            require(offset < len(text), 'INCOMPLETE_METADATA_CONTAINER')
            if text[offset] == closing: return offset + 1
            if text[offset] in ',:': offset += 1
            else: offset = _skip(text, offset)
    while offset < len(text) and text[offset] not in ',]} \t\r\n': offset += 1
    require(offset > start, 'INVALID_METADATA_JSON_TOKEN')
    return offset


def _object_items(text, offset):
    offset = _space(text, offset); require(text[offset] == '{', 'METADATA_OBJECT_REQUIRED')
    offset += 1
    while True:
        offset = _space(text, offset)
        if text[offset] == '}': return
        require(text[offset] == '"', 'METADATA_KEY_REQUIRED')
        end = _skip(text, offset); key = json.loads(text[offset:end])
        offset = _space(text, end); require(text[offset] == ':', 'METADATA_COLON_REQUIRED')
        value_start = _space(text, offset + 1); value_end = _skip(text, value_start)
        yield key, value_start, value_end
        offset = _space(text, value_end)
        if text[offset] == '}': return
        require(text[offset] == ',', 'METADATA_COMMA_REQUIRED'); offset += 1


def metadata_rows(path, fields=METADATA_FIELDS):
    """Project identity/source fields without decoding labels/AHI values.

    This accepts the historical list, {rows:[...]}, or {records:[...]} layouts.
    The file is traversed as JSON syntax, but only whitelisted field values
    are decoded. Numeric/string outcomes in all other fields are skipped.
    """
    text = Path(path).read_text(encoding='utf-8-sig'); start = _space(text, 0)
    if text[start] == '{':
        arrays = [(a, b) for key, a, b in _object_items(text, start) if key in ('rows', 'records')]
        require(len(arrays) == 1, 'UNIQUE_HISTORICAL_RECORD_ARRAY_REQUIRED')
        start = arrays[0][0]
    require(text[start] == '[', 'METADATA_RECORD_ARRAY_REQUIRED')
    rows = []; offset = start + 1
    while True:
        offset = _space(text, offset)
        if text[offset] == ']': break
        end = _skip(text, offset)
        rows.append({key: json.loads(text[a:b]) for key, a, b in _object_items(text, offset) if key in fields})
        offset = _space(text, end)
        if text[offset] == ']': break
        require(text[offset] == ',', 'METADATA_ARRAY_COMMA_REQUIRED'); offset += 1
    return rows


def _pin(pins, path, expected=None):
    path = str(Path(path).resolve()); actual = sha(path)
    require(expected is None or expected == actual, 'FROZEN_EVALUATION_SOURCE_CHANGED:' + path)
    require(path not in pins or pins[path] == actual, 'SOURCE_CHANGED_DURING_EVALUATION_AUDIT')
    pins[path] = actual
    return actual


def _verify_pins(pins):
    require(bool(pins), 'NONEMPTY_EVALUATION_SOURCE_PINS_REQUIRED')
    for path, expected in pins.items(): require(sha(path) == expected, 'FROZEN_EVALUATION_SOURCE_CHANGED:' + path)


def reference_record_id(cohort, source_identifier):
    value = str(source_identifier).strip().lower()
    if cohort == 'mesa':
        require(value.isdigit(), 'NUMERIC_MESA_ID_REQUIRED')
        return 'mesa-sleep-' + str(int(value)).zfill(4)
    require(cohort in ('mros1', 'mros2') and value and value.isalnum(), 'MROS_VISIT_ID_REQUIRED')
    return ('mros-visit1-' if cohort == 'mros1' else 'mros-visit2-') + value


def freeze_population(rows, fit_people, protected_people, history, *, expected_counts=None):
    """Pure population audit; historical rows must already be metadata-only."""
    external = [r for r in rows if r.get('analysis_role') == 'external']
    counts = dict(Counter(r['cohort'] for r in external))
    if expected_counts is not None: require(counts == expected_counts, 'FULL_REGISTERED_EXTERNAL_POPULATION_REQUIRED')
    require(external and len({r['record_id'] for r in external}) == len(external), 'UNIQUE_EXTERNAL_RECORDS_REQUIRED')
    people = {r['canonical_person_id'] for r in external}
    require(not people & set(fit_people), 'EXTERNAL_CANONICAL_PATIENT_IN_BASE_FIT_OR_SELECTION')
    require(not people & set(protected_people), 'EXTERNAL_PATIENT_IN_PROTECTED_CALIBRATION_POOL')
    by_person = {}
    for source, old_rows in history.items():
        for old in old_rows:
            person = old.get('canonical_person_id', old.get('person_id'))
            if person not in people: continue
            item = dict(source=source, record_id=old.get('record_id'),
                        role=old.get('analysis_role', old.get('role', old.get('split', 'unspecified'))),
                        protocol=old.get('protocol_family', old.get('protocol')))
            by_person.setdefault(person, []).append(item)
    result = []
    for row in sorted(external, key=lambda r: r['record_id']):
        require(row['cohort'] in EXPECTED_COHORT_RECORDS and row.get('source'), 'REGISTERED_EXTERNAL_HDF_REQUIRED')
        require(row['source'].get('path') and set(row['source']) >= {'path', 'size', 'mtime_ns'}, 'REGISTERED_EXTERNAL_SIGNATURE_REQUIRED')
        person = row['canonical_person_id']; exposure = by_person.get(person, [])
        result.append(dict(record_id=row['record_id'], canonical_person_id=person, cohort=row['cohort'],
            source=row['source'], analysis_role='external', fitting_prohibited=True,
            input_spec=dict(record_id=row['record_id'], canonical_person_id=person, cohort=row['cohort'],
                role='frozen_external_evaluation', hdf_path=row['source']['path'], original_hdf_signature=row['source'],
                input_format='original_timebase_hdf', allow_hdf_duration_inference=True),
            historical_registration=exposure,
            exposure_status='historically_registered_external_not_study_blind' if exposure else 'historical_exposure_unresolved_not_certified_blind',
            independent_of_current_fit=True, strict_new_untouched_test=False))
    cohort_people = {cohort: {r['canonical_person_id'] for r in result if r['cohort'] == cohort} for cohort in counts}
    return dict(rows=result, records=len(result), people=len(people), cohort_records=counts,
        cohort_people={k: len(v) for k, v in cohort_people.items()},
        mros_cross_visit_people=len(cohort_people.get('mros1', set()) & cohort_people.get('mros2', set())),
        historical_exposure_counts=dict(Counter(r['exposure_status'] for r in result)),
        current_fit_overlap=0, protected_overlap=0, strict_new_untouched_test=False)


def prepare_evaluation(main_run, patient_run, delivery_root):
    from .common import verify_delivery
    main, patient, delivery = map(lambda p: Path(p).resolve(), (main_run, patient_run, delivery_root))
    bound = verify_delivery(main, patient, delivery); config = bound['config']; pins = dict(bound['artifact_sha256'])
    if (delivery / 'EVALUATION_MANIFEST.json').exists():
        existing = read(delivery / 'EVALUATION_MANIFEST.json'); _verify_pins(existing['artifact_sha256'])
        require(existing.get('status') == 'FROZEN' and existing.get('reference_outcomes_read') is False,
                'EXISTING_EXTERNAL_MANIFEST_NOT_FROZEN')
        write(delivery / 'EVALUATION_ADMISSION.json', dict(status='PASSED', evaluation_manifest_sha256=sha(delivery / 'EVALUATION_MANIFEST.json'),
              records=existing['records'], people=existing['people'], reference_outcomes_read=False), immutable=True)
        return existing
    require(not (patient / 'CALIBRATION_ACCESS.json').exists(), 'EVALUATION_POPULATION_MUST_FREEZE_BEFORE_FINAL100_ACCESS')
    cfg = read(main / 'CONFIG.json')
    binding = read(cfg['parent_source_binding_path']); _pin(pins, cfg['parent_source_binding_path'], cfg['parent_source_binding_sha256'])
    _pin(pins, binding['current_path'], binding['current_sha256']); _pin(pins, binding['registry_path'], binding['registry_sha256'])
    registry = metadata_rows(binding['registry_path'])
    actual = read(main / 'data/MANIFEST.json'); _pin(pins, main / 'data/MANIFEST.json')
    fit = {r['canonical_person_id'] for r in actual['rows'] if r.get('usage_role') in ('train', 'val_cal', 'val_select')}
    reservation = read(cfg['reservation_path']); _pin(pins, cfg['reservation_path'], cfg['reservation_sha256'])
    protected = {r['canonical_person_id'] for r in reservation['rows']}
    history = {}
    for source in config['external_history_manifests']:
        _pin(pins, source['path'], source['sha256']); history[source['path']] = metadata_rows(source['path'])
    require(history, 'EXPLICIT_HISTORICAL_EXPOSURE_AUDIT_REQUIRED')
    population = freeze_population(registry, fit, protected, history, expected_counts=EXPECTED_COHORT_RECORDS)
    for row in population['rows']:
        row['input_spec']['registered_source_proof'] = dict(path=binding['registry_path'], sha256=binding['registry_sha256'])
    references = config['external_reference_sources']
    require(set(references) == set(EXPECTED_COHORT_RECORDS), 'ALL_THREE_VISIT_SPECIFIC_REFERENCE_SOURCES_REQUIRED')
    for cohort, source in references.items():
        _pin(pins, source['path'], source['sha256'])  # Opaque byte hash; no value extraction.
        require(source['cohort'] == cohort and source.get('denominator') == 'official_full_record_sleep_hours'
                and source.get('encoding') == 'latin1', 'COHORT_REFERENCE_DENOMINATOR_REQUIRED')
        require(source.get('event_definition') and source.get('definition_source_url') and source.get('definition_status'),
                'OFFICIAL_REFERENCE_EVENT_DEFINITION_PROVENANCE_REQUIRED')
        with Path(source['path']).open(encoding=source['encoding'], newline='') as stream:
            header = next(csv.reader(stream))
        require(header.count(source['id_column']) == 1 and header.count(source['ahi_column']) == 1,
                'UNIQUE_OFFICIAL_REFERENCE_COLUMNS_REQUIRED')
    cache = config.get('original_signal_cache_dir')
    if cache:
        for row in population['rows']: row['input_spec']['existing_cache_dir'] = cache
    value = dict(schema=SCHEMA, status='FROZEN', **population,
        reference_sources=references, reference_outcomes_read=False, signal_arrays_read=False,
        population_selection_uses_outcomes=False, final100_access_preceded=False,
        current_models_independent_external_evaluation=True, full_study_blind_test=False,
        strict_new_test_unavailable_reason='CURRENT external cohorts have historical registrations; no newly untouched cohort was invented',
        aggregate_policy='metrics separately for mesa, mros1 and mros2; no pooled independent-patient claim across repeated MrOS visits',
        source_main_release_sha256=sha(main / 'SOURCE_RELEASE.json'), artifact_sha256=pins)
    _verify_pins(pins)
    write(delivery / 'EVALUATION_MANIFEST.json', value, immutable=True)
    write(delivery / 'EVALUATION_ADMISSION.json', dict(status='PASSED', evaluation_manifest_sha256=sha(delivery / 'EVALUATION_MANIFEST.json'),
          records=population['records'], people=population['people'], reference_outcomes_read=False), immutable=True)
    return value


def _manifest(delivery):
    value = read(delivery / 'EVALUATION_MANIFEST.json'); admission = read(delivery / 'EVALUATION_ADMISSION.json')
    require(value.get('schema') == SCHEMA and value.get('status') == 'FROZEN'
            and value.get('reference_outcomes_read') is False and admission.get('status') == 'PASSED'
            and admission.get('evaluation_manifest_sha256') == sha(delivery / 'EVALUATION_MANIFEST.json'),
            'FROZEN_EXTERNAL_POPULATION_ADMISSION_REQUIRED')
    _verify_pins(value['artifact_sha256'])
    return value


def _identity(delivery):
    return dict(deployment_sha256=sha(delivery / 'DEPLOYMENT_FREEZE.json'),
                evaluation_manifest_sha256=sha(delivery / 'EVALUATION_MANIFEST.json'),
                delivery_source_release_sha256=sha(delivery / 'SOURCE_RELEASE.json'))


def _failure(row, reason, predictor):
    from .predict import enrich_point
    point = dict(record_id=row['record_id'], canonical_person_id=row['canonical_person_id'], cohort=row['cohort'],
                 status='FAILED', failure_reasons=[reason], predicted_ahi=None, original_grade=None,
                 evaluation_scope='CURRENT-frozen external evaluation; historically registered cohorts; not a new study-blind test',
                 features=None, review_required=True, reference_outcomes_read=False)
    return enrich_point(point, predictor.probability_models, predictor.primary_method, predictor.interval_calibrator)


def _patient_failure(error):
    # Only predeclared patient data limitations are terminal. Source mismatch,
    # missing files, EIO/ESTALE/ENOSPC and programming errors must stop/resume.
    allowed = {'NO_ORIGINAL_VALID_80_SECOND_WINDOWS', 'DECLARED_HDF_QUALITY_MASK_MISSING',
               'HDF_QUALITY_MASK_SCHEMA_CHANGED', 'ALIGNED_FOUR_CHANNEL_ARRAYS_REQUIRED',
               'ORIGINAL_HDF_INFO_REQUIRED'}
    return isinstance(error, ValueError) and str(error) in allowed


def _record_html(path, point, arrays):
    from .report import render_html
    if arrays is None:
        arrays = dict(intervals=np.empty((0, 2)), respiratory_probability=np.empty(0), sleep_probability=np.empty(0))
    html = render_html(point, arrays)
    if path.exists(): require(path.read_text(encoding='utf-8') == html, 'FROZEN_PATIENT_HTML_CHANGED')
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(html, encoding='utf-8')


def predict_evaluation(main_run, patient_run, delivery_root):
    from .common import validate_deployment
    from .predict import Predictor
    main, patient, delivery = map(lambda p: Path(p).resolve(), (main_run, patient_run, delivery_root))
    validate_deployment(main, patient, delivery); manifest = _manifest(delivery)
    require(manifest['records'] == 5542, 'COMPLETE_CURRENT_EXTERNAL_EVALUATION_REQUIRED')
    predictor = Predictor.from_run(main, patient, delivery)
    folder = delivery / 'evaluation'; identity = _identity(delivery); artifacts = {}; points = []
    for i, row in enumerate(manifest['rows']):
        record = row['record_id']; path = folder / 'records' / (record + '.json')
        if path.exists():
            cached = read(path); require(cached.get('identity') == identity, 'EXTERNAL_PREDICTION_CACHE_IDENTITY_CHANGED')
            if cached.get('arrays_sha256'):
                require(sha(path.with_suffix('.npz')) == cached['arrays_sha256'], 'EXTERNAL_PREDICTION_ARRAY_CHANGED')
            if cached.get('input_row_sha256'):
                require(sha(folder / 'inputs' / (record + '.json')) == cached['input_row_sha256'], 'EXTERNAL_INPUT_ROW_CHANGED')
            point = cached['prediction']
            arrays = None
            if cached.get('arrays_sha256'):
                with np.load(path.with_suffix('.npz'), allow_pickle=False) as loaded:
                    arrays = {k: loaded[k] for k in loaded.files}
        else:
            input_row = None; arrays = None
            try:
                input_path = folder / 'inputs' / (record + '.json')
                if input_path.exists(): input_row = read(input_path); verify_row(input_row)
                else: input_row = prepare_record(row['input_spec'], input_path)
                point, arrays = predictor.predict(input_row)
                point['cohort'] = row['cohort']
                point['evaluation_scope'] = 'CURRENT-frozen external evaluation; historically registered cohorts; not a new study-blind test'
            except (ValueError, OSError, KeyError) as error:
                if not _patient_failure(error): raise
                point = _failure(row, type(error).__name__ + ':' + str(error), predictor)
            # GPU/runtime/memory failures propagate and are resumable; they must
            # not turn the remaining cohort into a misleading failed-patient set.
            path.parent.mkdir(parents=True, exist_ok=True)
            if arrays is not None: np.savez_compressed(path.with_suffix('.npz'), **arrays)
            cached = dict(identity=identity, prediction=point,
                input_row_sha256=sha(folder / 'inputs' / (record + '.json')) if input_row is not None else None,
                arrays_sha256=sha(path.with_suffix('.npz')) if arrays is not None else None)
            write(path, cached, immutable=True)
        require(point.get('record_id') == record and point.get('canonical_person_id') == row['canonical_person_id'],
                'EXTERNAL_RECORD_PREDICTION_IDENTITY_CHANGED')
        _record_html(path.with_suffix('.html'), point, arrays)
        artifacts[path.relative_to(folder).as_posix()] = sha(path)
        artifacts[path.with_suffix('.html').relative_to(folder).as_posix()] = sha(path.with_suffix('.html'))
        if cached.get('arrays_sha256'): artifacts[path.with_suffix('.npz').relative_to(folder).as_posix()] = cached['arrays_sha256']
        if cached.get('input_row_sha256'): artifacts['inputs/' + record + '.json'] = cached['input_row_sha256']
        points.append(point)
        write(folder / 'STATUS.json', dict(stage='frozen_external_signal_inference', completed=i + 1, total=5542,
              failed=sum(p['status'] != 'SUCCESS' for p in points), reference_outcomes_read=False, time_unix=time.time()))
    require(len(points) == 5542 and {p['record_id'] for p in points} == {r['record_id'] for r in manifest['rows']},
            'ALL_FROZEN_RECORDS_NEED_TERMINAL_PREDICTION')
    write(folder / 'PATIENT_SIGNALS.json', dict(identity=identity, predictions=points, reference_outcomes_read=False), immutable=True)
    value = dict(status='COMPLETE', schema=SCHEMA, identity=identity, records=5542,
        successful_records=sum(p['status'] == 'SUCCESS' for p in points),
        failed_records=[p['record_id'] for p in points if p['status'] != 'SUCCESS'],
        signals_sha256=sha(folder / 'PATIENT_SIGNALS.json'), prediction_artifacts_sha256=artifacts,
        reference_outcomes_read=False, failed_patients_preserved=True)
    write(folder / 'PREDICTION_RESULT.json', value, immutable=True)
    return value


def _extract_references(manifest):
    """Call only after deployment and every prediction artifact are frozen."""
    wanted = {r['record_id']: r for r in manifest['rows']}; result = {}
    for cohort, source in manifest['reference_sources'].items():
        require(sha(source['path']) == source['sha256'], 'OFFICIAL_REFERENCE_SOURCE_CHANGED')
        with Path(source['path']).open(encoding=source['encoding'], newline='') as stream:
            reader = csv.reader(stream); header = next(reader)
            iid, iahi = header.index(source['id_column']), header.index(source['ahi_column'])
            for fields in reader:
                require(len(fields) == len(header), 'OFFICIAL_REFERENCE_ROW_SHAPE_CHANGED')
                record = reference_record_id(cohort, fields[iid])
                if record not in wanted or wanted[record]['cohort'] != cohort: continue
                require(record not in result, 'DUPLICATE_OFFICIAL_REFERENCE:' + record)
                raw = fields[iahi].strip()
                try: value = float(raw)
                except (TypeError, ValueError): value = None
                valid = value is not None and math.isfinite(value) and value >= 0
                result[record] = dict(record_id=record, canonical_person_id=wanted[record]['canonical_person_id'], cohort=cohort,
                    reference_ahi=value if valid else None, reference_status='AVAILABLE' if valid else 'MISSING_OR_INVALID',
                    reference_grade=int(np.searchsorted([5, 15, 30], value, side='right')) if valid else None)
        require(sha(source['path']) == source['sha256'], 'OFFICIAL_REFERENCE_CHANGED_DURING_READ')
    for record, row in wanted.items():
        if record not in result:
            result[record] = dict(record_id=record, canonical_person_id=row['canonical_person_id'], cohort=row['cohort'],
                reference_ahi=None, reference_grade=None, reference_status='OFFICIAL_RECORD_NOT_FOUND')
    return [result[record] for record in sorted(result)]


def point_metrics(points, references):
    valid = [r for r in references if r['reference_ahi'] is not None]
    by_id = {p['record_id']: p for p in points}; confusion = np.zeros((4, 5), np.int64); errors = []
    for row in valid:
        point = by_id[row['record_id']]; truth = row['reference_grade']
        predicted = point.get('predicted_ahi')
        ok = point.get('status') == 'SUCCESS' and predicted is not None and math.isfinite(float(predicted)) and predicted >= 0
        grade = int(np.searchsorted([5, 15, 30], predicted, side='right')) if ok else 4
        confusion[truth, grade] += 1
        if ok: errors.append(float(predicted) - row['reference_ahi'])
    f1 = []
    for k in range(4):
        tp = int(confusion[k, k]); denominator = int(confusion[k, :].sum() + confusion[:, k].sum())
        f1.append(2 * tp / denominator if denominator else 0.)
    n = len(valid); success = len(errors)
    return dict(reference_records=n, missing_references=len(references) - n, prediction_successes=success,
        prediction_failures=n - success, accuracy_with_failures=float(np.trace(confusion[:, :4]) / n) if n else None,
        accuracy_valid_predictions=float(np.trace(confusion[:, :4]) / success) if success else None,
        macro_f1_with_failures=float(np.mean(f1)) if n else None,
        mae_valid_predictions=float(np.mean(np.abs(errors))) if errors else None,
        bias_predicted_minus_reference=float(np.mean(errors)) if errors else None,
        confusion_matrix=confusion.tolist(), confusion_columns=['normal', 'mild', 'moderate', 'severe', 'failed'],
        failed_predictions_not_silently_excluded=True)


def review_metrics(points, references, method, fractions=(0., .1, .2, .3)):
    """Fixed review budget across all known-reference patients, failures first."""
    by_id = {p['record_id']: p for p in points}
    pairs = [(r, by_id[r['record_id']]) for r in references if r['reference_ahi'] is not None]
    successful = [(r, p) for r, p in pairs if p.get('status') == 'SUCCESS' and p.get('probability_methods', {}).get(method, {}).get('original_grade_confidence') is not None]
    successful.sort(key=lambda pair: (pair[1]['probability_methods'][method]['original_grade_confidence'],
                                     hashlib.sha256(pair[0]['record_id'].encode()).hexdigest()))
    n, failed = len(pairs), len(pairs) - len(successful); result = []
    for fraction in fractions:
        budget = math.ceil(n * fraction); extra = max(0, budget - failed); automated = successful[extra:]
        wrong = sum(p['original_grade'] != r['reference_grade'] for r, p in automated)
        result.append(dict(requested_review_fraction=fraction, requested_review_count=budget,
            mandatory_failed_patient_reviews=failed, actual_reviewed=n - len(automated),
            review_budget_feasible=failed <= budget, automated=len(automated),
            automatic_fraction=len(automated) / n if n else None,
            grading_error_rate=wrong / len(automated) if automated else None,
            denominator='all patients with an available official reference, including failed predictions'))
    combined = [(r, p) for r, p in pairs if p.get('status') == 'SUCCESS' and p.get('review_required') is False]
    wrong = sum(p['original_grade'] != r['reference_grade'] for r, p in combined)
    return dict(reference_patients=n, missing_references=len(references)-n,
        probability_prediction_failures=failed, fixed_review_results=result,
        combined_policy=dict(automated=len(combined), automatic_fraction=len(combined)/n if n else None,
            original_grade_error_rate=wrong/len(combined) if combined else None,
            policy='point review_required: invalid prediction, primary grade disagreement, adaptive95 multi-grade interval, or flagged input provenance',
            distinct_from_interval_singleton_automation=True))


def summarize(points, references, primary_method):
    from timebase_window_current_v1.probability import evaluate_probabilities
    from .adaptive import evaluate_intervals
    cohorts = {}; point_by = {p['record_id']: p for p in points}
    for cohort in sorted({r['cohort'] for r in references}):
        refs = sorted([r for r in references if r['cohort'] == cohort], key=lambda r: r['record_id'])
        selected = [point_by[r['record_id']] for r in refs]
        require(len({r['canonical_person_id'] for r in refs}) == len(refs), 'ONE_RECORD_PER_PERSON_WITHIN_VISIT_REQUIRED')
        scope = cohort + ': frozen external cohort; historical registrations; not a newly untouched study-blind test'
        interval = evaluate_intervals(refs, [p['prediction_intervals'] for p in selected], scope=scope)
        eligible = [(r, p) for r, p in zip(refs, selected) if r['reference_ahi'] is not None and p['status'] == 'SUCCESS' and p.get('features')]
        probability = {}
        if eligible:
            method_names = set(eligible[0][1]['probability_methods'])
            for method in sorted(method_names):
                prob_rows = [dict(r, features=p['features']) for r, p in eligible]
                values = np.asarray([p['probability_methods'][method]['grade_probabilities'] for _, p in eligible])
                probability[method] = evaluate_probabilities(prob_rows, values, scope=scope)
                probability[method]['full_population_review'] = review_metrics(selected, refs, method)
                probability[method]['conditional_score_denominator'] = len(eligible)
                probability[method]['failed_or_probability_unavailable'] = sum(r['reference_ahi'] is not None for r in refs) - len(eligible)
        cohorts[cohort] = dict(scope=scope, records=len(refs), people=len(refs), point=point_metrics(selected, refs),
                              probability=probability, intervals=interval, primary_probability_method=primary_method)
    return dict(cohorts=cohorts, model_or_rule_selected_using_external_results=False,
                pooled_repeated_visit_independence_claim=False, external_conformal_coverage_guaranteed=False)


def _verify_record_predictions(main, folder, manifest, receipt, points, deployment):
    """Recompute AHI/features/probabilities/intervals before opening outcomes."""
    from timebase_window_current_v1.inference import point_prediction, patient_features
    from .predict import enrich_point
    models = {name: read(path) for name, path in deployment['probability_models'].items()}
    calibrator = read(deployment['interval_calibrator'])
    threshold = read(main / 'models/respiratory/checkpoints/DECODER.json')['threshold']
    by_id = {p['record_id']: p for p in points}; expected_artifacts = set()
    for row in manifest['rows']:
        record = row['record_id']; point = by_id[record]
        require(point.get('canonical_person_id') == row['canonical_person_id'] and point.get('cohort') == row['cohort']
                and point.get('reference_outcomes_read') is False, 'EXTERNAL_OUTPUT_PERSON_OR_SCOPE_CHANGED')
        relative = 'records/' + record; cached = read(folder / (relative + '.json'))
        require(cached.get('identity') == receipt['identity'] and cached.get('prediction') == point,
                'EXTERNAL_RECORD_AGGREGATE_MISMATCH')
        expected_artifacts.update((relative + '.json', relative + '.html'))
        if cached.get('input_row_sha256'):
            input_path = folder / 'inputs' / (record + '.json')
            require(sha(input_path) == cached['input_row_sha256'], 'EXTERNAL_INPUT_ROW_CHANGED')
            input_row = read(input_path); verify_row(input_row)
            require(input_row['record_id'] == record and input_row['canonical_person_id'] == row['canonical_person_id']
                    and input_row['source_proof']['input_spec_sha256'] == digest(row['input_spec']),
                    'EXTERNAL_INPUT_NOT_FROM_FROZEN_REGISTRY')
            expected_artifacts.add('inputs/' + record + '.json')
        else: input_row = None
        if cached.get('arrays_sha256'):
            require(input_row is not None and sha(folder / (relative + '.npz')) == cached['arrays_sha256'],
                    'EXTERNAL_ARRAY_SOURCE_REQUIRED')
            expected_artifacts.add(relative + '.npz')
            with np.load(folder / (relative + '.npz'), allow_pickle=False) as arrays:
                require(set(arrays.files) == {'intervals', 'respiratory_probability', 'sleep_probability'},
                        'EXTERNAL_PREDICTION_ARRAY_SCHEMA_CHANGED')
                intervals = np.column_stack((np.asarray(input_row['input_starts']) + 40,
                                             np.asarray(input_row['input_starts']) + 50))
                require(np.array_equal(intervals, arrays['intervals']), 'ALL_ORIGINAL_VALID_WINDOWS_REQUIRED')
                base = point_prediction(intervals, arrays['respiratory_probability'], arrays['sleep_probability'],
                                        input_row['recording_seconds'], threshold, include_clusters=True)
                features = patient_features(intervals, arrays['respiratory_probability'], arrays['sleep_probability'],
                                            input_row['recording_seconds'], threshold)
            require(all(point.get(k) == v for k, v in base.items() if k != 'review_required') and point.get('features') == features,
                    'EXTERNAL_POINT_OR_FEATURES_NOT_REPRODUCIBLE')
            source_proof = input_row['source_proof']
            input_reasons = (['registered_legacy_flow_sensor_identity_not_independently_verified']
                if source_proof.get('flow_alias_ambiguous') and source_proof.get('flow_sensor_identity') != 'verified_thermal_overlay' else [])
            require(point.get('input_review_reasons', []) == input_reasons
                    and point.get('input_source_proof') == source_proof, 'EXTERNAL_INPUT_REVIEW_PROVENANCE_CHANGED')
            raw = dict(base, features=features, record_id=record, canonical_person_id=row['canonical_person_id'],
                       input_review_reasons=input_reasons, input_source_proof=source_proof)
        else:
            require(point.get('status') == 'FAILED' and point.get('features') is None
                    and all(_patient_failure(ValueError(reason.removeprefix('ValueError:')))
                            for reason in point.get('failure_reasons', []))
                    and bool(point.get('failure_reasons')), 'UNVERIFIED_TERMINAL_INPUT_FAILURE')
            raw = dict(status='FAILED', failure_reasons=point['failure_reasons'], features=None, predicted_ahi=None,
                       original_grade=None, review_required=True, record_id=record, canonical_person_id=row['canonical_person_id'])
        rebuilt = enrich_point(raw, models, deployment['primary_method'], calibrator)
        require(all(point.get(k) == rebuilt[k] for k in ('grade_probabilities', 'original_grade_confidence',
                'probability_argmax_grade', 'grade_disagreement', 'probability_methods', 'prediction_intervals',
                'review_required', 'review_reasons')), 'EXTERNAL_PROBABILITY_INTERVAL_OR_REVIEW_CHANGED')
    require(set(receipt['prediction_artifacts_sha256']) == expected_artifacts,
            'EXACT_EXTERNAL_ARTIFACT_SET_REQUIRED')


def evaluate_evaluation(main_run, patient_run, delivery_root):
    from .common import validate_deployment
    main, patient, delivery = map(lambda p: Path(p).resolve(), (main_run, patient_run, delivery_root))
    deployment = validate_deployment(main, patient, delivery); manifest = _manifest(delivery)
    folder = delivery / 'evaluation'; receipt = read(folder / 'PREDICTION_RESULT.json'); identity = _identity(delivery)
    require(receipt.get('status') == 'COMPLETE' and receipt.get('identity') == identity and receipt.get('records') == manifest['records']
            and receipt.get('reference_outcomes_read') is False, 'ALL_EXTERNAL_PREDICTIONS_MUST_FREEZE_BEFORE_OUTCOMES')
    require(sha(folder / 'PATIENT_SIGNALS.json') == receipt['signals_sha256'], 'EXTERNAL_PREDICTION_AGGREGATE_CHANGED')
    for relative, expected in receipt['prediction_artifacts_sha256'].items():
        path = (folder / relative).resolve(); require(path.is_relative_to(folder), 'EVALUATION_ARTIFACT_PATH_ESCAPE')
        require(sha(path) == expected, 'EXTERNAL_PREDICTION_ARTIFACT_CHANGED:' + relative)
    signals = read(folder / 'PATIENT_SIGNALS.json'); points = signals['predictions']
    require(signals.get('identity') == identity and len(points) == manifest['records']
            and len({p['record_id'] for p in points}) == len(points)
            and {p['record_id'] for p in points} == {r['record_id'] for r in manifest['rows']}, 'EXACT_FROZEN_EXTERNAL_OUTPUT_POPULATION_REQUIRED')
    _verify_record_predictions(main, folder, manifest, receipt, points, deployment)
    # Reference extraction is intentionally after all preceding source checks.
    references = _extract_references(manifest)
    write(folder / 'REFERENCES.json', dict(status='COMPLETE', prediction_result_sha256=sha(folder / 'PREDICTION_RESULT.json'),
          rows=references, reference_sources=manifest['reference_sources']), immutable=True)
    metrics = summarize(points, references, deployment['primary_method'])
    require(set(metrics['cohorts']) == set(EXPECTED_COHORT_RECORDS)
            and all(c['point']['reference_records'] > 0 and c['point']['prediction_successes'] > 0
                    for c in metrics['cohorts'].values()), 'INCOMPLETE_EXTERNAL_COHORT_METRICS_NO_SUCCESS_CLAIM')
    result = dict(schema=SCHEMA, status='COMPLETE', identity=identity, **metrics,
        evaluated_records=len(points), evaluated_unique_people=len({p['canonical_person_id'] for p in points}),
        historical_exposure_counts=manifest['historical_exposure_counts'],
        mros_cross_visit_people=manifest['mros_cross_visit_people'],
        current_fit_independent=True, strict_new_untouched_test=False,
        official_reference_sources=manifest['reference_sources'],
        reference_scope='official whole-record AHI; predictions use common valid 10-second targets after original 900-second end trimming',
        exact_scoring_and_observation_equivalence_verified=False,
        reference_outcomes_read=True, reference_sha256=sha(folder / 'REFERENCES.json'),
        prediction_result_sha256=sha(folder / 'PREDICTION_RESULT.json'))
    write(folder / 'RESULT.json', result, immutable=True)
    return result


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=('prepare', 'predict', 'score'))
    for name in ('main-run', 'patient-run', 'delivery-run'): parser.add_argument('--' + name, required=True)
    args = parser.parse_args(); function = {'prepare': prepare_evaluation, 'predict': predict_evaluation, 'score': evaluate_evaluation}[args.stage]
    value = function(args.main_run, args.patient_run, args.delivery_run)
    print(dict(status=value['status'], stage=args.stage))
