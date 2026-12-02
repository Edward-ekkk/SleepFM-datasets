"""Guard selection, triage semantics, reports and protected-access sequencing."""
import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from . import common, predict, report, workflow


class DeliveryTests(unittest.TestCase):
    def test_primary_selected_from_exact_development_choice(self):
        selection = {'selected_methods': {'a': {'configuration': {'c': 1}}, 'b': {'configuration': {'c': 2}}}}
        comparison = {'rows': [{'method': 'a', 'configuration': {'c': 1}, 'metrics': {'nll': .7}},
                              {'method': 'b', 'configuration': {'c': 2}, 'metrics': {'nll': .6}},
                              {'method': 'b', 'configuration': {'c': 1}, 'metrics': {'nll': .1}}]}
        self.assertEqual(common.choose_primary(selection, comparison), 'b')
        comparison['rows'].append(copy.deepcopy(comparison['rows'][0]))
        with self.assertRaisesRegex(ValueError, 'EXACT_FROZEN'):
            common.choose_primary(selection, comparison)

    def test_receipt_tampering_is_rejected(self):
        value = common.seal({'status': 'FROZEN', 'scale_fitted': True})
        common.verify_seal(value)
        value['scale_fitted'] = False
        with self.assertRaisesRegex(ValueError, 'RECEIPT_CHANGED'):
            common.verify_seal(value)

    def test_content_pins_checked_against_files(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'model.json'
            path.write_text('fixed')
            pins = {str(path): common.sha(path)}
            common.verify_pins(pins)
            path.write_text('changed')
            with self.assertRaisesRegex(ValueError, 'ARTIFACT_CHANGED'):
                common.verify_pins(pins)

    def test_main_weights_and_decoder_are_frozen_before_calibration(self):
        import json
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for task in ('respiratory', 'sleep'):
                folder = root / 'models' / task / 'checkpoints'
                folder.mkdir(parents=True)
                (folder / 'best_model.pt').write_bytes(b'synthetic-checkpoint')
                (folder / 'TRAINING_POOL.json').write_text('{}')
                (folder / 'DECODER.json').write_text(json.dumps({'checkpoint_sha256': common.sha(folder / 'best_model.pt')}))
                (folder / 'RESULT.json').write_text(json.dumps(dict(status='COMPLETE',
                    checkpoint_sha256=common.sha(folder / 'best_model.pt'), decoder_sha256=common.sha(folder / 'DECODER.json'))))
            pins = {}
            models = common.pin_main_models(root, pins)
            self.assertEqual(set(models), {'respiratory', 'sleep'})
            self.assertEqual(len(pins), 8)
            (folder / 'best_model.pt').write_bytes(b'changed-weights')
            with self.assertRaisesRegex(ValueError, 'COMPLETE_FROZEN_MAIN_MODELS'):
                common.pin_main_models(root, pins)

    def test_protected_stages_fail_before_access_without_joint_gate(self):
        for stage in ('calibration_predict', 'probability_calibrate', 'interval_calibrate'):
            with self.subTest(stage=stage), patch.object(workflow, 'verify_delivery'), patch.object(
                    workflow, 'verify_precalibration_freeze', side_effect=ValueError('SCALE_NOT_FROZEN')):
                with self.assertRaisesRegex(ValueError, 'SCALE_NOT_FROZEN'):
                    workflow.run_stage('/main', '/patient', '/delivery', stage)

    def test_new_patient_GPU_cannot_be_started_without_queue_allocation(self):
        with patch.dict('os.environ', {'CUDA_VISIBLE_DEVICES': '', 'BASELINE_GPU_COUNT': ''}):
            with self.assertRaisesRegex(ValueError, 'SCHEDULER_SINGLE_GPU'):
                predict.Predictor.from_run('/main', '/patient', '/delivery')

    def test_new_patient_rejects_missing_deployment_before_reading_inputs(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(
                predict.Predictor, 'from_run', side_effect=ValueError('DEPLOYMENT_NOT_FROZEN')), \
             patch.object(predict, 'read') as reader:
            output = Path(directory) / 'must-not-exist'
            with self.assertRaisesRegex(ValueError, 'DEPLOYMENT_NOT_FROZEN'):
                predict.predict_file('/main', '/patient', '/delivery', '/private/patient.json', output)
            reader.assert_not_called()
            self.assertFalse(output.exists())

    def test_evidence_does_not_invent_REM_or_arousal(self):
        value = predict.evidence_summary({'features': {'ahi': 16., 'event_count': 96}})
        self.assertFalse(value['REM_estimated'])
        self.assertFalse(value['arousals_estimated'])
        self.assertFalse(value['exact_event_boundaries'])
        self.assertEqual(value['groups']['point_components']['event_count'], 96)

    def test_report_escapes_patient_identifiers_and_preserves_gaps(self):
        arrays = dict(intervals=np.array([[0, 10], [20, 30]], float),
                      respiratory_probability=np.array([.8, .2]), sleep_probability=np.array([.9, .4]))
        point = dict(record_id='<script>alert(1)</script>', status='SUCCESS', recording_seconds=40,
                     predicted_ahi=16., original_grade=2, original_grade_confidence=.6,
                     review_required=True, review_reasons=['grade_disagreement'])
        text = report.render_html(point, arrays)
        self.assertNotIn('<script>', text)
        self.assertIn('&lt;script&gt;', text)
        self.assertEqual(text.count('<polyline '), 4)
        self.assertIn('Gaps are not interpolated', text)

    def test_report_rejects_misaligned_probability_arrays(self):
        with self.assertRaisesRegex(ValueError, 'ALIGNMENT'):
            report.timeline_svg(dict(intervals=[[0, 10]], respiratory_probability=[.3, .5], sleep_probability=[.6]), 10, .5)

    def test_failed_prediction_report_remains_failed(self):
        text = report.render_html(dict(record_id='synthetic', status='FAILED', original_grade=None,
                                      predicted_ahi=None, recording_seconds=40),
                                  dict(intervals=np.empty((0, 2)), respiratory_probability=[], sleep_probability=[]))
        self.assertIn('Unavailable', text)
        self.assertIn('No valid signal windows', text)

    def test_reliability_curve_uses_observed_bins_and_escapes_names(self):
        text = report.reliability_svg({'<unsafe>': {'original_grade_reliability': [
            dict(n=20, mean_probability=.8, observed_frequency=.6),
            dict(n=0, mean_probability=None, observed_frequency=None)]}})
        self.assertNotIn('<unsafe>', text)
        self.assertIn('&lt;unsafe&gt;', text)
        self.assertIn('n=20', text)
        self.assertEqual(text.count('<circle'), 1)

    def test_real_fitted_probabilities_and_learned_intervals_compose_without_changing_AHI(self):
        from timebase_window_current_v1 import probability as prob
        from timebase_window_current_v1.test_probability import PROTECTED, sources
        from .test_adaptive import evidence
        from . import adaptive
        train, dev, cal = evidence(), evidence(32, 'development'), evidence(100, 'cal', True)
        source = sources()
        config = dict(family='regularized', feature_set='reliability', regularization_c=1.)
        selection = prob.strict_development_receipt(train, dev, source, forbidden_people=PROTECTED,
                                                     chosen_configuration=config)
        model = prob.fit_probability(train, source, feature_set='reliability', family='regularized',
                                     forbidden_people=PROTECTED, method_selection_receipt=selection)
        calibrated = prob.calibrate_probability(model, cal, source, expected_people=PROTECTED[:100])
        scale = adaptive.fit_error_scale(train, source, alpha=1., protected_people=PROTECTED)
        interval = adaptive.fit_interval_calibrator(scale, cal, source, expected_people=PROTECTED[:100])
        new = evidence(1, 'never-seen')[0]
        point = dict(status='SUCCESS', record_id=new['record_id'], canonical_person_id=new['canonical_person_id'],
                     predicted_ahi=new['features']['ahi'], original_grade=prob.severity(new['features']['ahi']),
                     features=new['features'], review_required=False)
        before = copy.deepcopy(point)
        output = predict.enrich_point(point, {'chosen': calibrated}, 'chosen', interval)
        self.assertEqual(point, before)
        self.assertEqual(output['predicted_ahi'], before['predicted_ahi'])
        self.assertAlmostEqual(sum(output['grade_probabilities']), 1.)
        self.assertEqual(output['original_grade_confidence'], output['grade_probabilities'][output['original_grade']])
        self.assertEqual(set(output['prediction_intervals']['intervals']), {'standard', 'adaptive'})
        self.assertEqual(output['prediction_intervals']['status'], 'SUCCESS')
        self.assertFalse(output['medical_causal_explanation'])
        point['input_review_reasons'] = ['registered_legacy_flow_sensor_identity_not_independently_verified']
        reviewed = predict.enrich_point(point, {'chosen': calibrated}, 'chosen', interval)
        self.assertTrue(reviewed['review_required'])
        self.assertIn(point['input_review_reasons'][0], reviewed['review_reasons'])
        self.assertEqual(reviewed['predicted_ahi'], output['predicted_ahi'])
        self.assertEqual(reviewed['grade_probabilities'], output['grade_probabilities'])
        self.assertEqual(reviewed['prediction_intervals'], output['prediction_intervals'])

    def test_original_grade_confidence_is_not_the_largest_probability(self):
        from . import adaptive
        fake_intervals = {'status': 'SUCCESS', 'intervals': {'adaptive': {'95': {'requires_review': False}}}}
        point = dict(status='SUCCESS', predicted_ahi=16., original_grade=2, features={'ahi': 16.})
        with patch('timebase_window_current_v1.probability.predict_probabilities', return_value=np.array([[.02, .65, .25, .08]])), \
             patch.object(adaptive, 'predict_intervals', return_value=fake_intervals):
            output = predict.enrich_point(point, {'chosen': {}}, 'chosen', {})
        self.assertEqual(output['original_grade'], 2)
        self.assertEqual(output['original_grade_confidence'], .25)
        self.assertEqual(output['probability_argmax_grade'], 1)
        self.assertTrue(output['review_required'])
        self.assertIn('probability_argmax_disagrees_with_original_AHI_grade', output['review_reasons'])


if __name__ == '__main__':
    unittest.main()
