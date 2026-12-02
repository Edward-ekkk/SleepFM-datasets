"""Synthetic QA only; these tests never read real protected patient outcomes."""
import copy
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from timebase_window_current_v1.test_probability import PROTECTED, rows, sources
from . import adaptive as a


def evidence(n=96, prefix='fit', cal=False):
    result = rows(n, prefix=prefix, cal=cal)
    for i, row in enumerate(result):
        uncertain = (i % 11) / 10.
        row['features']['event_entropy_mean'] = uncertain
        row['features']['event_count_threshold_cv'] = uncertain * uncertain
        row['reference_ahi'] = row['features']['ahi'] + math.expm1(.2 + 1.8 * uncertain)
    return result


class AdaptiveTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.source = sources()

    def tearDown(self):
        self.tmp.cleanup()

    def model(self):
        return a.fit_error_scale(evidence(), self.source, alpha=1., protected_people=PROTECTED)

    def calibrator(self):
        return a.fit_interval_calibrator(self.model(), evidence(100, 'cal', True), self.source,
                                         expected_people=PROTECTED[:100])

    def test_learned_scale_tracks_heldout_error_evidence(self):
        model = self.model()
        test = evidence(35, 'unseen')
        predicted = a.predict_scale(model, [r['features'] for r in test])
        truth = np.array([abs(r['reference_ahi'] - r['features']['ahi']) + 1. for r in test])
        self.assertLess(np.mean((np.log(predicted) - np.log(truth))**2), .001)
        self.assertGreater(np.ptp(predicted), 4.)
        self.assertEqual(len(model['design_names']), 27)

    def test_scale_does_not_fit_the_point_or_use_probability_temperature(self):
        original = evidence()
        before = copy.deepcopy(original)
        model = a.fit_error_scale(original, self.source, alpha=1., protected_people=PROTECTED)
        self.assertEqual(original, before)
        self.assertFalse(model['temperature_used'])
        changed = copy.deepcopy(model)
        changed['intercept'] += 1.
        with self.assertRaisesRegex(ValueError, 'ARTIFACT_CHANGED'):
            a.predict_scale(changed, [original[0]['features']])

    def test_temperature_cannot_be_silently_added_to_features(self):
        features = copy.deepcopy(evidence()[0]['features'])
        features['calibrated_grade_probability'] = .9
        with self.assertRaisesRegex(ValueError, 'INFERENCE_ONLY'):
            a.predict_scale(self.model(), [features])

    def test_cross_visit_base_fit_and_entire_protected_pool_are_rejected(self):
        for person, expected in [('fit-0', 'CROSS_VISIT'), (PROTECTED[-1], 'PROTECTED_PERSON')]:
            bad = sources(); bad['sleep']['train_people'].append(person)
            with self.assertRaisesRegex(ValueError, expected):
                a.fit_error_scale(evidence(), bad, alpha=1., protected_people=PROTECTED)

    def test_strict_dev_not_allowed_in_inner_evidence_sources(self):
        bad = sources(); bad['respiratory']['selection_people'].append('dev-0')
        with self.assertRaisesRegex(ValueError, 'PROTECTED_PERSON'):
            a.select_scale_candidates(evidence(), evidence(32, 'dev'), bad, PROTECTED)

    def test_selection_uses_only_three_fixed_candidates_and_development_error(self):
        train, dev = evidence(), evidence(32, 'dev')
        receipt, compared = a.select_scale_candidates(train, dev, self.source, PROTECTED)
        self.assertEqual([r['regularization_alpha'] for r in compared], list(a.ALPHA_GRID))
        self.assertEqual(receipt['chosen_alpha'], min(compared,
                         key=lambda r: (r['log_residual_mse'], r['regularization_alpha']))['regularization_alpha'])
        self.assertFalse(receipt['final_calibration_used'])
        with self.assertRaisesRegex(ValueError, 'DISJOINT'):
            a.select_scale_candidates(train, train, self.source, PROTECTED)

    def test_scale_never_nan_zero_or_unbounded_for_extreme_features(self):
        model = self.model()
        features = copy.deepcopy(evidence()[0]['features'])
        features['event_entropy_mean'] = 1e100
        scale = a.predict_scale(model, [features])[0]
        self.assertTrue(math.isfinite(scale))
        self.assertGreaterEqual(scale, a.FIXED['scale_floor'] - 1e-12)
        self.assertLessEqual(scale, a.FIXED['scale_ceiling'] + 1e-10)

    def test_no_interpolated_quantiles_and_exact_100_ranks(self):
        self.assertEqual(a.finite_sample_quantile(range(100), .9), 90.)
        self.assertEqual(a.finite_sample_quantile(range(100), .95), 95.)
        self.assertEqual(a.finite_sample_quantile(range(8), .9), math.inf)
        self.assertEqual(a.finite_sample_quantile(range(19), .95), 18.)
        self.assertEqual(a.finite_sample_quantile(range(39), .95), 37.)
        with self.assertRaises(ValueError):
            a.finite_sample_quantile([], .9)
        with self.assertRaises(ValueError):
            a.finite_sample_quantile([0., math.nan], .9)

    def test_interval_boundaries_candidates_and_infinite_radius(self):
        interval = a._interval(4., 1., 1.)
        self.assertEqual(interval['candidate_severities'], [0, 1])
        self.assertEqual(interval['crossed_thresholds'], [5.])
        self.assertTrue(interval['requires_review'])
        self.assertEqual(a._interval(0., 2., 1.)['lower'], 0.)
        self.assertEqual(a._interval(16., math.inf, 1.)['candidate_severities'], [0, 1, 2, 3])

    def test_calibration_exact_people_and_no_leakage_via_other_protected_people(self):
        cal = evidence(100, 'cal', True)
        with self.assertRaisesRegex(ValueError, 'EXACT_PREDECLARED'):
            a.fit_interval_calibrator(self.model(), cal[:99], self.source, expected_people=PROTECTED[:100])
        bad = sources(); bad['sleep']['selection_people'].append(PROTECTED[-1])
        with self.assertRaisesRegex(ValueError, 'PROTECTED_PERSON'):
            a.fit_interval_calibrator(self.model(), cal, bad, expected_people=PROTECTED[:100])
        bad_cal = copy.deepcopy(cal); bad_cal[-1] = bad_cal[0]
        with self.assertRaisesRegex(ValueError, 'EXACT_PREDECLARED'):
            a.fit_interval_calibrator(self.model(), bad_cal, self.source, expected_people=PROTECTED[:100])

    def test_standard_and_adaptive_calibration_are_separate_and_point_preserved(self):
        cal = evidence(100, 'cal', True)
        model = self.model()
        result = a.fit_interval_calibrator(model, cal, self.source, expected_people=PROTECTED[:100])
        errors = [abs(r['reference_ahi'] - r['features']['ahi']) for r in cal]
        scales = a.predict_scale(model, [r['features'] for r in cal])
        self.assertEqual(result['methods']['standard']['quantiles']['90'], sorted(errors)[90])
        self.assertEqual(result['methods']['adaptive']['quantiles']['95'], sorted(np.asarray(errors) / scales)[95])
        point = dict(record_id='new', canonical_person_id='new-person', status='SUCCESS', predicted_ahi=20.)
        features = copy.deepcopy(evidence()[0]['features']); features['ahi'] = 20.
        original = copy.deepcopy(point)
        prediction = a.predict_intervals(point, features, result)
        self.assertEqual(point, original)
        self.assertEqual(prediction['point_ahi'], 20.)
        self.assertGreaterEqual(prediction['intervals']['adaptive']['95']['upper'], prediction['intervals']['adaptive']['90']['upper'])
        bad = copy.deepcopy(result); bad['methods']['adaptive']['quantiles']['90'] += .1
        with self.assertRaisesRegex(ValueError, 'ARTIFACT_CHANGED'):
            a.predict_intervals(point, features, bad)

    def test_zero_sleep_failed_case_remains_in_coverage_denominator(self):
        cal = self.calibrator()
        row = evidence(1, 'evaluation')[0]
        point = dict(status='FAILED', predicted_ahi=None, record_id=row['record_id'],
                     canonical_person_id=row['canonical_person_id'], failure_reasons=['zero_predicted_sleep'])
        prediction = a.predict_intervals(point, None, cal)
        metrics = a.evaluate_intervals([row], [prediction], scope='synthetic heldout')
        m = metrics['metrics']['adaptive']['90']
        self.assertEqual(m['reference_patients'], 1)
        self.assertEqual(m['actual_coverage'], 0.)
        self.assertEqual(m['failed_predictions'], 1)
        self.assertEqual(m['automatic_fraction'], 0.)
        self.assertIsNone(m['mean_width'])

    def test_calibration_set_is_not_claimed_as_independent_test(self):
        cal = self.calibrator(); rows_ = evidence(100, 'cal', True)
        predictions = [a.predict_intervals(dict(record_id=r['record_id'], canonical_person_id=r['canonical_person_id'],
                       status='SUCCESS', predicted_ahi=r['features']['ahi']), r['features'], cal) for r in rows_]
        report = a.evaluate_intervals(rows_, predictions, scope='calibration fitting only; not independent test')
        self.assertIn('not independent test', report['scope'])
        self.assertGreaterEqual(report['metrics']['adaptive']['90']['actual_coverage'], .90)
        self.assertFalse(report['class_conditional_coverage_guaranteed'])
        with self.assertRaisesRegex(ValueError, 'FIXED_ORDERED'):
            a.evaluate_intervals(rows_, list(reversed(predictions)), scope='bad order')

    def test_scale_training_refuses_already_opened_final_calibration(self):
        main, patient, out = [self.root / name for name in ('main', 'patient', 'delivery')]
        a.wf.write(patient / 'CALIBRATION_ACCESS.json', dict(status='AUTHORIZED_SIGNAL_INFERENCE'))
        with self.assertRaisesRegex(ValueError, 'FORBIDDEN_AFTER_FINAL100'):
            a.select_scale(main, patient, out)
        with self.assertRaisesRegex(ValueError, 'FORBIDDEN_AFTER_FINAL100'):
            a.fit_scale(main, patient, out)

    def test_interval_calibration_requires_joint_freeze_before_loading_outcomes(self):
        from . import common
        with patch.object(common, 'verify_precalibration_freeze', side_effect=ValueError('MISSING_JOINT_FREEZE')):
            with patch.object(a.wf, 'calibration_bundle') as bundle:
                with self.assertRaisesRegex(ValueError, 'MISSING_JOINT_FREEZE'):
                    a.calibrate_intervals(self.root / 'main', self.root / 'patient', self.root / 'delivery')
                bundle.assert_not_called()

    def test_full_1913_fit_and_immutable_receipts(self):
        main, patient, out = [self.root / name for name in ('main', 'patient', 'delivery')]
        data = evidence(1913, 'outer')
        groups = {f'outer_{i}': data[i::3] for i in range(3)}
        audit = dict(protected_people=PROTECTED, artifact_sha256={})
        plan = dict(target_people=sorted(a._people(data)), calibration_people=PROTECTED[:100])
        selection = dict(chosen_alpha=1.)
        a.wf.write(out / 'SCALE_SELECTION.json', selection)
        a.wf.write(out / 'SCALE_OOF_ADMISSION.json', audit)
        a.wf.write(out / 'SCALE_DEVELOPMENT_COMPARISON.json', dict(rows=[]))
        marker = self.root / 'marker.json'; a.wf.write(marker, dict(synthetic=True))
        audit['artifact_sha256'][str(marker)] = a.wf.sha(marker)
        context = (selection, audit, plan, groups, self.source)
        with patch.object(a, '_frozen_scale_selection', return_value=context):
            result = a.fit_scale(main, patient, out)
            gate = a.validate_scale_freeze(main, patient, out)
            self.assertEqual(result['fit_people'], 1913)
            self.assertEqual(len(gate['model']['fit_people']), 1913)
            self.assertEqual(a.fit_scale(main, patient, out), result)
            model_path = out / 'models/ERROR_SCALE.json'
            changed = a.wf.read(model_path); changed['coef'][0] += .1
            a.wf.write(model_path, changed)
            with self.assertRaisesRegex(ValueError, 'ARTIFACT_CHANGED'):
                a.validate_scale_freeze(main, patient, out)

    def test_frozen_selection_recomputes_development_scores_not_just_declared_hash(self):
        main, patient, out = [self.root / name for name in ('main', 'patient', 'delivery')]
        for folder in (main, patient, out):
            a.wf.write(folder / 'SOURCE_RELEASE.json', dict(synthetic=str(folder)))
        marker = self.root / 'fixed-source.json'; a.wf.write(marker, dict(synthetic=True))
        groups = dict(inner_1=evidence(40, 'inner1'), inner_2=evidence(40, 'inner2'), outer_0=evidence(32, 'dev'))
        audit = dict(protected_people=PROTECTED, artifact_sha256={str(marker): a.wf.sha(marker)})
        plan = dict(plan_sha256='synthetic-plan', calibration_people=PROTECTED[:100])
        with patch.object(a, '_audited_inputs', return_value=(audit, plan, groups, self.source)):
            selected = a.select_scale(main, patient, out)
            a._frozen_scale_selection(main, patient, out)
            table = a.wf.read(out / 'SCALE_DEVELOPMENT_COMPARISON.json')
            table['rows'][0]['log_residual_mse'] += 1.
            a.wf.write(out / 'SCALE_DEVELOPMENT_COMPARISON.json', table)
            selected.pop('receipt_sha256')
            selected['comparison_sha256'] = a.wf.sha(out / 'SCALE_DEVELOPMENT_COMPARISON.json')
            a.wf.write(out / 'SCALE_SELECTION.json', a._seal(selected))
            with self.assertRaisesRegex(ValueError, 'FROZEN_ERROR_SCALE_SELECTION'):
                a._frozen_scale_selection(main, patient, out)

    def test_interval_flags_cannot_fabricate_an_automatic_singleton(self):
        row = evidence(1, 'test')[0]
        prediction = a.predict_intervals(dict(record_id=row['record_id'],
            canonical_person_id=row['canonical_person_id'], status='SUCCESS', predicted_ahi=row['features']['ahi']),
            row['features'], self.calibrator())
        interval = prediction['intervals']['standard']['90']
        interval.update(lower=0., upper=40., auto_classify=True, requires_review=False, automatic_severity=0)
        with self.assertRaisesRegex(ValueError, 'INTERVAL_CLASS_FLAGS'):
            a.evaluate_intervals([row], [prediction], scope='synthetic tamper')


if __name__ == '__main__':
    unittest.main()
