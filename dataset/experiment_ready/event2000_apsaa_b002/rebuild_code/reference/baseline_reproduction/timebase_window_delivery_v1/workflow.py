"""Queued delivery stages; protected calibration is gated by both fitted models."""
from __future__ import annotations
import argparse
from pathlib import Path

from .common import (read, sha, digest, immutable, verify_delivery, freeze_before_calibration,
                     verify_precalibration_freeze, freeze_deployment, validate_deployment, seal)


STAGES = ('gpu_admission', 'scale_select', 'scale_fit', 'evaluation_prepare', 'precalibration_freeze',
          'calibration_predict', 'probability_calibrate', 'interval_calibrate',
          'deployment_freeze', 'evaluation_predict', 'evaluation_score', 'report')


def finish_report(main, patient, delivery):
    """No scientific success is inferred from a process exit or missing result."""
    delivery = Path(delivery).resolve()
    deployment = validate_deployment(main, patient, delivery)
    result = read(delivery / 'evaluation/RESULT.json')
    if result.get('status') != 'COMPLETE':
        raise ValueError('COMPLETE_FROZEN_EVALUATION_REQUIRED_BEFORE_DELIVERY')
    from .report import evaluation_html
    report = delivery / 'evaluation' / 'REPORT.html'
    rendered = evaluation_html(result)
    if report.exists() and report.read_text(encoding='utf-8') != rendered:
        raise ValueError('IMMUTABLE_EVALUATION_REPORT_CHANGED')
    report.write_text(rendered, encoding='utf-8')
    paths = ('PRECALIBRATION_FREEZE.json', 'SCALE_SELECTION.json', 'SCALE_FIT.json',
             'INTERVAL_CALIBRATOR.json', 'INTERVAL_CALIBRATION_RESULT.json',
             'DEPLOYMENT_FREEZE.json', 'EVALUATION_MANIFEST.json', 'evaluation/RESULT.json', 'evaluation/REPORT.html')
    receipt = seal(dict(status='COMPLETE', primary_method=deployment['primary_method'],
        artifact_sha256={str(delivery / path): sha(delivery / path) for path in paths},
        point_prediction='original 10s window clusters / predicted sleep hours',
        uncertainty_outputs=['four_class_probabilities', 'confidence_in_original_grade',
                             'standard_90_95_intervals', 'learned_scale_90_95_intervals'],
        reports='per-record JSON, NPZ and self-contained HTML',
        external_scope=result.get('scope', 'frozen external evaluation; historical exposure disclosed'),
        historical_exposure_is_not_erased=True, clinical_event_boundaries_exact=False,
        calibration_fit_is_independent_test=False))
    immutable(delivery / 'DELIVERY_RESULT.json', receipt)
    return receipt


def run_stage(main, patient, delivery, stage):
    main, patient, delivery = map(lambda p: Path(p).resolve(), (main, patient, delivery))
    verify_delivery(main, patient, delivery)
    if stage == 'gpu_admission':
        from .smoke import gpu_admission
        result = gpu_admission(main, patient, delivery)
    elif stage in ('scale_select', 'scale_fit'):
        if (patient / 'CALIBRATION_ACCESS.json').exists():
            raise ValueError('CANNOT_FIT_SCALE_AFTER_FINAL100_OPENED')
        from .adaptive import select_scale, fit_scale
        result = (select_scale if stage == 'scale_select' else fit_scale)(main, patient, delivery)
    elif stage == 'evaluation_prepare':
        from .evaluation import prepare_evaluation
        result = prepare_evaluation(main, patient, delivery)
    elif stage == 'precalibration_freeze':
        result = freeze_before_calibration(main, patient, delivery)
    elif stage in ('calibration_predict', 'probability_calibrate', 'interval_calibrate'):
        before = verify_precalibration_freeze(main, patient, delivery)
        if stage == 'calibration_predict':
            from timebase_window_patient_v1.calibration_predict import predict
            result = predict(main, patient)
        elif stage == 'probability_calibrate':
            from timebase_window_patient_v1.workflow import calibrate
            result = calibrate(main, patient)
        else:
            from .adaptive import calibrate_intervals
            result = calibrate_intervals(main, patient, delivery)
        after = verify_precalibration_freeze(main, patient, delivery)
        if before != after:
            raise ValueError('CALIBRATION_GATE_CHANGED_DURING_STAGE')
    elif stage == 'deployment_freeze':
        result = freeze_deployment(main, patient, delivery)
    elif stage in ('evaluation_predict', 'evaluation_score'):
        validate_deployment(main, patient, delivery)
        from .evaluation import predict_evaluation, evaluate_evaluation
        result = (predict_evaluation if stage == 'evaluation_predict' else evaluate_evaluation)(main, patient, delivery)
    elif stage == 'report':
        result = finish_report(main, patient, delivery)
    else:
        raise ValueError('UNKNOWN_DELIVERY_STAGE')
    # Distinct stage receipts permit the scheduler to audit the new guarded
    # calls even where their original scientific output lives in patient_run.
    if result.get('status') not in ('COMPLETE', 'PASSED', 'FROZEN', 'FITTED_FROZEN', 'CALIBRATED'):
        raise ValueError('DELIVERY_STAGE_DID_NOT_COMPLETE:' + str(result.get('status')))
    receipt = seal(dict(status='COMPLETE', stage=stage,
        delivery_source_release_sha256=sha(delivery / 'SOURCE_RELEASE.json'),
        result_status=result.get('status'), result_sha256=digest(result)))
    immutable(delivery / 'stages' / (stage + '.json'), receipt)
    return result


def main():
    parser = argparse.ArgumentParser()
    for key in ('main-run', 'patient-run', 'delivery-run'):
        parser.add_argument('--' + key, required=True)
    parser.add_argument('--stage', choices=STAGES, required=True)
    args = parser.parse_args()
    try:
        result = run_stage(args.main_run, args.patient_run, args.delivery_run, args.stage)
        print(dict(stage=args.stage, status=result['status'], delivery_run=args.delivery_run), flush=True)
    except Exception as error:
        from timebase_window_current_v1.runtime import write, now
        write(Path(args.delivery_run) / 'errors' / (args.stage + '.json'), dict(time=now(), error=repr(error)))
        raise


if __name__ == '__main__':
    main()
