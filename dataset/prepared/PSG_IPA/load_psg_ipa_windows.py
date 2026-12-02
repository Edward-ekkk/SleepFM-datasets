"""PSG-IPA respiratory records in the project's 80 s / central 10 s format.

    ds = PSGIPA80s('respiration_32hz/SN1_Respiration.npz',
                  setting='manual', scorer_id=1)
    item = ds[0]  # x: float32[4,2560], targets/masks: [10]

Requires numpy and this prepared package's load_respiration.py and relative
annotation CSVs. Nothing is written. Select records/participants before using
a training DataLoader; do not randomly split windows or repeated scorings.
This is a native-label external experiment, not an AHI3A harmonization.
"""
from __future__ import annotations

import csv
import math
from pathlib import Path
import numpy as np

try:
    from .load_respiration import load_record
except ImportError:
    from load_respiration import load_record

FS, WINDOW_SECONDS, TARGET_OFFSET, TARGET_SECONDS = 32, 80, 40, 10
STRIDE_SECONDS, TRIM_SECONDS = 10, 900
CHANNELS = ('Flow', 'SpO2', 'Thor', 'Abdo')
APNEA_HYPOPNEA_LABELS = {
    'obstructive apnea', 'central apnea', 'mixed apnea', 'apnea',
    'hypopnea', 'central hypopnea', 'obstructive hypopnea',
}


def robust95(values):
    """Same statistic as timebase_window_delivery_v1.inputs.robust95."""
    values = np.asarray(values, dtype=np.float64)
    if not np.isfinite(values).all():
        raise ValueError('Nonfinite normalization input')
    if not len(values):
        return 0., 1.
    if len(values) == 1:
        return float(values[0]), 1.
    keep = max(2, int(math.floor(.95 * len(values))))
    order = np.argsort(np.abs(values - values.mean()), kind='stable')
    selected = values[order[:keep]]
    return float(selected.mean()), max(float(selected.std(ddof=1)), 1e-6)


def anchor_target(values):
    """Five consecutive event-positive seconds; unknown stays conservative."""
    values = np.asarray(values)
    if any(np.all(values[a:a + 5] == 1) for a in range(len(values) - 4)):
        return np.int64(1)
    if any(np.all(values[a:a + 5] != 0) for a in range(len(values) - 4)):
        return np.int64(-1)
    return np.int64(0)


def one_second_labels(data, annotation_path):
    """Conservative unknowns, exact CSV event identities, no rater voting.

    stage5 is known only when all 32 samples have the same known stage.
    sleep is known when the full second is consistently wake or sleep;
    N1/N2/N3/REM transitions within sleep do not make sleep unknown.
    All targets require the full second's source label-valid mask. Event,
    onset and offset loss is restricted to known sleep, as in the project's
    iSLEEPS adapter. source_event retains TIB positives/negatives during wake.
    Events cover every overlapping one-second bin, while each source event's
    onset and offset use floor(time). Adjacent/overlapping events retain their
    boundaries; boundaries are never inferred from the OR-ed event bit mask.
    """
    n = data['signals'].shape[1] // FS
    stage_samples = data['stage_ids'][:n * FS].reshape(n, FS)
    valid = data['label_valid'][:n * FS].reshape(n, FS).all(axis=1)
    stage = np.full(n, -1, dtype=np.int8)
    stage_known = valid & (stage_samples >= 0).all(axis=1)
    same_stage = stage_known & (stage_samples == stage_samples[:, :1]).all(axis=1)
    stage[same_stage] = stage_samples[same_stage, 0]
    sleep = np.full(n, -1, dtype=np.int8)
    sleep[stage_known & (stage_samples == 0).all(axis=1)] = 0
    sleep[stage_known & (stage_samples > 0).all(axis=1)] = 1
    source_event = np.where(valid, 0, -1).astype(np.int8)
    onset = np.where(sleep == 1, 0, -1).astype(np.int8)
    offset = onset.copy()
    with Path(annotation_path).open(encoding='utf-8', newline='') as stream:
        for row in csv.DictReader(stream):
            if row['label'].strip().lower() not in APNEA_HYPOPNEA_LABELS:
                continue
            start = float(row['onset_seconds'])
            duration = float(row['duration_seconds'])
            end = start + duration
            if not (math.isfinite(start) and math.isfinite(end) and duration > 0):
                raise ValueError('Invalid source event interval')
            a, b = max(0, math.floor(start)), min(n, math.ceil(end))
            ix = np.arange(a, max(a, b))
            source_event[ix[valid[ix]]] = 1
            for target, at in ((onset, start), (offset, end)):
                sec = math.floor(at)
                if 0 <= sec < n and sleep[sec] == 1:
                    target[sec] = 1
    event = np.where(sleep == 1, source_event, -1).astype(np.int8)
    bits = np.bitwise_or.reduce(data['event_bits'][:n * FS].reshape(n, FS), axis=1)
    return {'stage5': stage, 'sleep': sleep, 'event': event,
            'onset': onset, 'offset': offset, 'source_event': source_event,
            'source_event_bits': bits, 'source_label_valid': valid}


class PSGIPA80s:
    """One selected recording and explicitly selected scoring, kept in memory.

    setting: manual or semiauto with scorer_id 1..12, or auto with None.
    Input selection and normalization do not inspect labels. Unknown targets
    remain -1 with a separate boolean mask and never remove inference windows.
    No signal payload, persisted label, or previous manifest is changed.
    """
    def __init__(self, path, *, setting, scorer_id):
        self.path = Path(path)
        data = load_record(self.path, setting=setting, scorer_id=scorer_id)
        if data['sampling_hz'] != FS or tuple(data['channel_names']) != CHANNELS:
            raise ValueError('Expected Flow, SpO2, Thor, Abdo at 32 Hz')
        self.signal = data['signals']
        if self.signal.ndim != 2 or self.signal.shape[0] != 4:
            raise ValueError('Expected 4-channel signal')
        if data['signal_valid'].shape != self.signal.shape:
            raise ValueError('Signal validity shape mismatch')
        n = self.signal.shape[1]
        if n <= 2 * TRIM_SECONDS * FS:
            raise ValueError('Recording is shorter than the required trim')
        valid = (data['signal_valid'] & np.isfinite(self.signal)).all(axis=0)
        retained = slice(TRIM_SECONDS * FS, n - TRIM_SECONDS * FS)
        retained_valid = valid[retained]
        kept_seconds = len(retained_valid) // FS
        good_seconds = retained_valid[:kept_seconds * FS].reshape(-1, FS).all(axis=1)
        possible = np.arange(0, kept_seconds - WINDOW_SECONDS + 1, STRIDE_SECONDS, dtype=np.int64)
        prefix = np.r_[0, np.cumsum(~good_seconds, dtype=np.int64)]
        self.starts = possible[prefix[possible + WINDOW_SECONDS] == prefix[possible]] + TRIM_SECONDS
        moments = [robust95(self.signal[ch, retained][retained_valid]) if ch != 1 else (0., 1.)
                   for ch in range(4)]
        self.mean = np.asarray([a for a, _ in moments], dtype=np.float64)
        self.std = np.asarray([b for _, b in moments], dtype=np.float64)
        self.signal_valid_1s = valid[:(n // FS) * FS].reshape(-1, FS).all(axis=1)
        self.record_id = data['metadata']['record_id']
        self.setting, self.scorer_id = setting, scorer_id
        scoring_id = self.record_id + ('_auto' if setting == 'auto' else f'_{setting}_scorer{scorer_id}')
        self.annotation_path = (self.path.parent.parent / 'annotations_relative' / 'Resp_events'
                                / self.record_id / (scoring_id + '.csv'))
        self.labels = one_second_labels(data, self.annotation_path)
        self.normalization = {
            'method': 'project_robust95_sourcevalid',
            'mean': self.mean.tolist(), 'std': self.std.tolist(),
            'source_valid_retained_sample_count': int(retained_valid.sum()),
            'trim_seconds_each_end': TRIM_SECONDS,
            'population': 'all-four-channel jointly valid retained source samples; no label filter',
            'SpO2': 'clip(physical_percent/100, 0, 1); no fitted moments',
        }

    def __len__(self):
        return len(self.starts)

    def __getitem__(self, index):
        if not 0 <= index < len(self):
            raise IndexError(index)
        start = int(self.starts[index])
        if not self.signal_valid_1s[start:start + WINDOW_SECONDS].all():
            raise ValueError('Registered context contains invalid source signal')
        raw = self.signal[:, start * FS:(start + WINDOW_SECONDS) * FS].astype(np.float64)
        x = (raw - self.mean[:, None]) / self.std[:, None]
        x[1] = np.clip(raw[1] / 100., 0., 1.)
        x = x.astype(np.float32)
        if x.shape != (4, 2560) or not np.isfinite(x).all():
            raise ValueError('Invalid model input')
        a, b = start + TARGET_OFFSET, start + TARGET_OFFSET + TARGET_SECONDS
        out = {'x': x, 'record_id': self.record_id,
               'person_group_id': 'PSG_IPA:' + self.record_id,
               'window_start_seconds': np.int64(start),
               'target_start_seconds': np.int64(a),
               'setting': self.setting,
               # Explicit auto None is represented as 0 only for batch collation.
               'scorer_id': np.int64(0 if self.scorer_id is None else self.scorer_id),
               'automatic_is_gold': False,
               'source_label_valid': self.labels['source_label_valid'][a:b].copy(),
               'source_event_bits': self.labels['source_event_bits'][a:b].copy()}
        for key in ('event', 'sleep', 'onset', 'offset', 'stage5', 'source_event'):
            out[key] = self.labels[key][a:b].astype(np.int64)
            out[key + '_mask'] = out[key] >= 0
        out['anchor'] = anchor_target(out['event'])
        out['anchor_mask'] = np.bool_(out['anchor'] >= 0)
        return out
