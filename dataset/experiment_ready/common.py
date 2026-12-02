"""Pinned geometry and exact sample-level targets for native_current_window_v1."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path, PurePosixPath
import numpy as np

PROTOCOL = 'native_current_window_v1'
PLAN_SCHEMA = 'native_current_window_plan_v1'
CHANNELS = ('Flow', 'SpO2', 'Thor', 'Abdo')
FS, CONTEXT, TARGET_START, TARGET_SECONDS, STRIDE, TRIM = 32, 80, 40, 10, 10, 900
GEOMETRY = {'channels': list(CHANNELS), 'sampling_hz': FS, 'input_seconds': CONTEXT,
            'target_seconds': [TARGET_START, TARGET_START + TARGET_SECONDS],
            'stride_seconds': STRIDE, 'trim_each_end_seconds': TRIM, 'dtype': 'float32'}
ISLEEPS_POSITIVE_NAMES = frozenset({
    'hypopnea', 'central hypopnea', 'obstructive hypopnea',
    'obstructive apnea', 'central apnea', 'mixed apnea',
})


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    value = hashlib.sha256()
    with Path(path).open('rb') as stream:
        first = stream.read(8 * 1024**2)
        require(not first.startswith(b'version https://git-lfs.github.com/spec/v1'),
                'GIT_LFS_PAYLOAD_MISSING: run git lfs pull for ' + str(path))
        value.update(first)
        for block in iter(lambda: stream.read(8 * 1024**2), b''):
            value.update(block)
    return value.hexdigest()


def rows(path):
    with Path(path).open('rb') as stream:
        require(not stream.read(128).startswith(b'version https://git-lfs.github.com/spec/v1'),
                'GIT_LFS_PAYLOAD_MISSING: run git lfs pull for ' + str(path))
    with Path(path).open(encoding='utf-8') as stream:
        return [json.loads(line) for line in stream if line.strip()]


def relative_path(root, value):
    """Resolve registered, portable paths strictly below the dataset root."""
    require(isinstance(value, str) and value and '\\' not in value, 'PORTABLE_RELATIVE_PATH_REQUIRED')
    path = PurePosixPath(value)
    require(not path.is_absolute() and ':' not in value and '..' not in path.parts,
            'PATH_OUTSIDE_DATASET_FORBIDDEN')
    root = Path(root).resolve()
    resolved = (root / Path(*path.parts)).resolve()
    require(resolved.is_relative_to(root), 'PATH_OUTSIDE_DATASET_FORBIDDEN')
    return resolved


def interval_bounds(onset, end, sample_count):
    """Samples are positive iff onset <= i/32 < end; no whole-second rounding."""
    onset, end = float(onset), float(end)
    require(math.isfinite(onset) and math.isfinite(end) and end > onset,
            'FINITE_POSITIVE_SOURCE_INTERVAL_REQUIRED')
    a, b = math.ceil(onset * FS), math.ceil(end * FS)
    return max(0, min(sample_count, a)), max(0, min(sample_count, b))


def raster_positive(intervals, sample_count):
    """Union source-positive intervals. Identity/count remains in source catalog."""
    result = np.zeros(int(sample_count), dtype=np.uint8)
    for onset, end in intervals:
        a, b = interval_bounds(onset, end, len(result))
        result[a:b] = 1
    return result


def exact_binary_targets(full_record_positive, starts):
    """CURRENT contiguous160-sample rule, using the full original record clock.

    Deliberately accepts only a positive/negative raster, never an unknown
    value. Caller separately excludes targets whose full central320 samples
    are not known. This preserves unknowns instead of encoding them as zero.
    """
    labels = np.asarray(full_record_positive)
    starts = np.asarray(starts)
    require(labels.ndim == 1 and np.isin(labels, (0, 1)).all(), 'BINARY_SAMPLE_RASTER_REQUIRED')
    require(starts.ndim == 1 and starts.dtype.kind in 'iu', 'INTEGER_WINDOW_STARTS_REQUIRED')
    left = starts.astype(np.int64) * FS + TARGET_START * FS
    right = left + TARGET_SECONDS * FS
    require(np.all(left >= 0) and np.all(right <= len(labels)), 'TARGET_OUTSIDE_SIGNAL')
    if not len(starts):
        return np.empty(0, np.int8)
    prefix = np.r_[0, np.cumsum(labels > 0, dtype=np.int64)]
    complete = prefix[160:] - prefix[:-160]
    run_prefix = np.r_[0, np.cumsum(complete == 160, dtype=np.int64)]
    return (run_prefix[right - 160 + 1] > run_prefix[left]).astype(np.int8)


def strict_starts(valid_1s, normalized_signal):
    """All possible source-valid80s contexts; no label array is accepted here."""
    signal = np.asarray(normalized_signal)
    valid = np.asarray(valid_1s)
    require(signal.dtype == np.float32 and signal.ndim == 2 and signal.shape[0] == 4,
            'FLOAT32_FOUR_CHANNEL_SOURCE_REQUIRED')
    require(signal.shape[1] % FS == 0, 'WHOLE_SECOND_DERIVED_SIGNAL_REQUIRED')
    n = signal.shape[1] // FS
    require(valid.dtype.kind == 'b' and valid.shape == (n,), 'SOURCE_VALIDITY_SHAPE_REQUIRED')
    finite = np.isfinite(signal).reshape(4, n, FS).all(axis=(0, 2))
    joint = valid & finite
    possible = np.arange(TRIM, max(TRIM, n - TRIM - CONTEXT + 1), STRIDE, dtype=np.int64)
    prefix = np.r_[0, np.cumsum(~joint, dtype=np.int64)]
    starts = possible[prefix[possible + CONTEXT] == prefix[possible]]
    return starts, joint


def make_targets(starts, positive, source_event_known_1s, manual_sleep_1s, *, precise_unknown_samples=None):
    starts = np.asarray(starts, dtype=np.int64)
    known = np.asarray(source_event_known_1s)
    sleep = np.asarray(manual_sleep_1s)
    n = len(positive) // FS
    require(known.dtype.kind == 'b' and known.shape == (n,), 'EVENT_KNOWN_MASK_REQUIRED')
    require(sleep.shape == (n,) and np.isin(sleep, (-1, 0, 1)).all(), 'BINARY_OR_UNKNOWN_SLEEP_REQUIRED')
    seconds = starts[:, None] + TARGET_START + np.arange(TARGET_SECONDS)
    center_known = known[seconds].all(axis=1)
    if precise_unknown_samples is not None:
        uncertain = np.asarray(precise_unknown_samples)
        require(uncertain.dtype.kind == 'b' and uncertain.shape == positive.shape,
                'AUDITED_UNKNOWN_SAMPLE_MASK_REQUIRED')
        prefix = np.r_[0, np.cumsum(uncertain, dtype=np.int64)]
        left = (starts + TARGET_START) * FS
        center_known &= prefix[left + TARGET_SECONDS * FS] == prefix[left]
    target = exact_binary_targets(positive, starts)
    target[~center_known] = -1
    center_sleep = sleep[seconds].astype(np.int8)
    return {'input_starts_seconds': starts, 'respiratory_target': target,
            'center_event_all_known': center_known,
            'center_manual_sleep_1s': center_sleep,
            'center_manual_sleep_known': center_sleep >= 0,
            'center_manual_sleep_known_seconds': (center_sleep >= 0).sum(axis=1).astype(np.int8),
            'center_manual_sleep_seconds_among_known': (center_sleep == 1).sum(axis=1).astype(np.int8)}
