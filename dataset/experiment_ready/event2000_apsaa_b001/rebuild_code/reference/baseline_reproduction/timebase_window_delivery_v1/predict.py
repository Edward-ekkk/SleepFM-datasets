"""One label-free patient: frozen TimeBase, probabilities, intervals, evidence."""
from __future__ import annotations
import argparse
import copy
import os
from pathlib import Path

import numpy as np

from .common import read, sha, validate_deployment


def enrich_point(point, probability_models, primary_method, interval_calibrator):
    from timebase_window_current_v1.probability import predict_probabilities, attach_probabilities
    from .adaptive import predict_intervals
    result = copy.deepcopy(point)
    features = point.get('features')
    valid = point.get('status') == 'SUCCESS' and features is not None
    if primary_method not in probability_models:
        raise ValueError('PREDECLARED_PRIMARY_METHOD_REQUIRED')
    comparisons = {}
    for name, model in probability_models.items():
        p = predict_probabilities(model, [features])[0] if valid else None
        merged = attach_probabilities(point, p)
        comparisons[name] = {key: merged[key] for key in
            ('grade_probabilities', 'original_grade_confidence', 'probability_argmax_grade', 'grade_disagreement')}
    result.update(comparisons[primary_method])
    result['primary_probability_method'] = primary_method
    result['probability_methods'] = comparisons
    result['prediction_intervals'] = predict_intervals(point, features, interval_calibrator)
    reasons = list(point.get('failure_reasons', [])) + list(point.get('input_review_reasons', []))
    if not valid:
        reasons.append('invalid_point_prediction')
    if result.get('grade_disagreement'):
        reasons.append('probability_argmax_disagrees_with_original_AHI_grade')
    interval = result['prediction_intervals']
    if interval.get('status') == 'SUCCESS':
        if interval['intervals']['adaptive']['95']['requires_review']:
            reasons.append('adaptive_95_interval_spans_severity_grades')
    else:
        reasons.append('interval_unavailable')
    result['review_required'] = bool(reasons)
    result['review_reasons'] = sorted(set(reasons))
    result['review_policy'] = 'research triage: input identity unresolved, invalid output, grade disagreement, or multi-grade adaptive95 interval'
    result['interval_coverage_is_patient_probability'] = False
    result['medical_causal_explanation'] = False
    result['evidence'] = evidence_summary(result)
    return result


def evidence_summary(point):
    """Describe observable model evidence, without inventing physiological causes."""
    f = point.get('features') or {}
    groups = {
        'point_components': ('ahi', 'event_count', 'predicted_sleep_hours'),
        'signal_availability': ('observed_hours', 'coverage_fraction', 'coverage_components', 'longest_gap_hours'),
        'window_uncertainty': ('event_entropy_mean', 'sleep_entropy_mean',
                               'event_probability_margin_mean', 'sleep_probability_margin_mean'),
        'possible_missed_event_proxies': ('subthreshold_event_score_mean',
            'near_threshold_negative_fraction', 'subthreshold_high_score_fraction'),
        'threshold_sensitivity': ('event_count_threshold_cv', 'event_count_threshold_relative_range',
                                  'sleep_hours_threshold_cv', 'ahi_threshold_cv'),
        'cluster_properties': ('cluster_length_mean_seconds', 'cluster_length_max_seconds', 'singleton_cluster_fraction'),
        'task_disagreement': ('event_wake_fraction',),
    }
    return dict(groups={name: {key: f.get(key) for key in keys} for name, keys in groups.items()},
        interpretation='Observed prediction evidence and sensitivity proxies, not confirmed missed events or medical causes.',
        window_resolution_seconds=10, exact_event_boundaries=False,
        EEG_available=False, REM_estimated=False, arousals_estimated=False,
        raw_grade_preserved=True, all_features_inference_available=True)


class Predictor:
    @classmethod
    def from_run(cls, main, patient, delivery, device='cuda:0'):
        import torch
        if not str(device).startswith('cuda'):
            raise ValueError('FROZEN_BF16_GPU_INFERENCE_REQUIRED_USE_SCHEDULER')
        if (not os.environ.get('CUDA_VISIBLE_DEVICES') or os.environ.get('BASELINE_GPU_COUNT') != '1'
                or not torch.cuda.is_available()):
            raise ValueError('SCHEDULER_SINGLE_GPU_ALLOCATION_REQUIRED')
        from timebase_window_current_v1.evaluation import load_pair
        from timebase_window_current_v1.runtime import set_seed
        bound = validate_deployment(main, patient, delivery)
        self = cls()
        self.main, self.patient, self.delivery = map(lambda p: Path(p).resolve(), (main, patient, delivery))
        self.device = torch.device(device)
        self.settings = read(self.main / 'CONFIG.json')['training']
        set_seed(self.settings['seed'], self.settings.get('threads', 4))
        self.models, self.bindings = load_pair(self.main, self.device)
        for name, expected in bound['main_models'].items():
            if any(self.bindings[name][key] != value for key, value in expected.items()):
                raise ValueError('DEPLOYED_MAIN_MODEL_CHANGED')
        self.probability_models = {name: read(path) for name, path in bound['probability_models'].items()}
        self.interval_calibrator = read(bound['interval_calibrator'])
        self.primary_method = bound['primary_method']
        self.deployment_sha256 = sha(self.delivery / 'DEPLOYMENT_FREEZE.json')
        return self

    def predict(self, row):
        import torch
        from timebase_window_current_v1.train import autocast
        from timebase_window_current_v1.inference import point_prediction, patient_features
        from .inputs import NewPatientDataset
        dataset = NewPatientDataset(row)
        try:
            chunks = {'respiratory': [], 'sleep': []}
            with torch.inference_mode():
                for first in range(0, len(dataset), self.settings['batch_size']):
                    indices = np.arange(first, min(first + self.settings['batch_size'], len(dataset)))
                    x = torch.as_tensor(dataset.numpy_batch(indices), dtype=torch.float32, device=self.device)
                    with autocast(self.device):
                        for task, model in self.models.items():
                            p = model(x)['main_logits'].float().softmax(-1)[:, 1]
                            if not torch.isfinite(p).all():
                                raise ValueError('NONFINITE_NEW_PATIENT_WINDOW_PREDICTION')
                            chunks[task].append(p.cpu().numpy())
            arrays = {key: np.concatenate(value) if value else np.empty(0, np.float32) for key, value in chunks.items()}
            intervals = np.asarray(dataset.intervals)
            threshold = self.bindings['respiratory']['threshold']
            point = point_prediction(intervals, arrays['respiratory'], arrays['sleep'],
                                     row['recording_seconds'], threshold, include_clusters=True)
            point['features'] = patient_features(intervals, arrays['respiratory'], arrays['sleep'],
                                                  row['recording_seconds'], threshold)
            source_proof = row.get('input_source_proof', row.get('source_proof', {}))
            input_review = []
            if (source_proof.get('flow_alias_ambiguous')
                    and source_proof.get('flow_sensor_identity') != 'verified_thermal_overlay'):
                input_review.append('registered_legacy_flow_sensor_identity_not_independently_verified')
            point.update(record_id=row['record_id'], canonical_person_id=row.get('canonical_person_id'),
                deployment_sha256=self.deployment_sha256, reference_outcomes_read=False,
                evaluation_scope=row.get('evaluation_scope', 'label-free new-patient inference; outcomes not read'),
                input_source_proof=source_proof, input_review_reasons=input_review,
                inference_precision='bfloat16', models=self.bindings)
            return enrich_point(point, self.probability_models, self.primary_method, self.interval_calibrator), dict(
                intervals=intervals, respiratory_probability=arrays['respiratory'], sleep_probability=arrays['sleep'])
        finally:
            dataset.close()


def predict_file(main, patient, delivery, input_spec, output_dir):
    from .inputs import prepare_record
    from .report import write_patient_report
    # Deployment/source/allocation gates precede all patient signal access,
    # including when a caller invokes the CLI directly instead of the queue.
    predictor = Predictor.from_run(main, patient, delivery)
    spec = read(input_spec)
    output = Path(output_dir).resolve()
    output.mkdir(parents=True, exist_ok=True)
    if spec.get('kind') == 'edf':
        from .edf_input import prepare_edf
        spec = prepare_edf(spec, output / 'input_cache')
    row = prepare_record(spec)
    point, arrays = predictor.predict(row)
    receipt = write_patient_report(point, arrays, output / 'patient')
    from timebase_window_current_v1.runtime import write
    result = dict(status='COMPLETE', prediction_status=point['status'],
        input_spec_sha256=sha(input_spec), deployment_sha256=predictor.deployment_sha256,
        report=receipt, reference_outcomes_read=False)
    write(output / 'RESULT.json', result)
    return result


def main():
    parser = argparse.ArgumentParser()
    for key in ('main-run', 'patient-run', 'delivery-run', 'input-spec', 'output-dir'):
        parser.add_argument('--' + key, required=True)
    args = parser.parse_args()
    print(predict_file(args.main_run, args.patient_run, args.delivery_run, args.input_spec, args.output_dir))


if __name__ == '__main__':
    main()
