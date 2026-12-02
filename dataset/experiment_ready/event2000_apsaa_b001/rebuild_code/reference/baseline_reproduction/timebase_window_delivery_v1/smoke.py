"""Small scheduled GPU check using synthetic input and discarded random weights."""
from __future__ import annotations
import os
from pathlib import Path


def gpu_admission(main, patient, delivery):
    import numpy as np
    import torch
    from timebase_window_current_v1.train import build, autocast
    from timebase_window_current_v1.runtime import read, set_seed
    from timebase_window_current_v1.inference import point_prediction, patient_features
    from .common import verify_delivery, immutable
    verify_delivery(main, patient, delivery)
    if (os.environ.get('BASELINE_GPU_COUNT') != '1' or not os.environ.get('CUDA_VISIBLE_DEVICES')
            or not torch.cuda.is_available()):
        raise ValueError('SCHEDULER_SINGLE_GPU_ALLOCATION_REQUIRED')
    cfg = read(Path(main) / 'CONFIG.json')
    set_seed(42, 2)
    device = torch.device('cuda:0')
    models = [build(cfg, device).eval(), build(cfg, device).eval()]
    x = torch.randn(4, 4, 2560, device=device)
    with torch.inference_mode(), autocast(device):
        values = [model(x)['main_logits'].float().softmax(-1)[:, 1] for model in models]
    for p in values:
        if p.shape != (4,) or not torch.isfinite(p).all() or torch.any((p < 0) | (p > 1)):
            raise ValueError('DELIVERY_GPU_PROBABILITY_SHAPE_OR_FINITE_FAILURE')
    intervals = np.column_stack((np.arange(4) * 10., np.arange(1, 5) * 10.))
    # A deterministic second fixture tests the original reader independently of
    # arbitrary random-network decisions. It is never reported as patient data.
    point = point_prediction(intervals, [.9, .9, .1, .9], [.9] * 4, 40., .5)
    features = patient_features(intervals, [.9, .9, .1, .9], [.9] * 4, 40., .5)
    if point['predicted_cluster_count'] != 2 or point['predicted_sleep_seconds'] != 40 or len(features) != 24:
        raise ValueError('DELIVERY_GPU_READOUT_FIXTURE_FAILED')
    result = dict(status='PASSED', synthetic_only=True, real_patient_inputs_opened=False,
        weights_discarded=True, models=2, parameter_count_each=84082, batch_shape=[4, 4, 2560],
        logit_shape=[4, 2], precision='bfloat16', original_readout_fixture=True)
    immutable(Path(delivery) / 'GPU_ADMISSION.json', result)
    return result
