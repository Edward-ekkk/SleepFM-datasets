"""Original TimeBase window inputs with independent respiratory/sleep labels.

No signal is copied or transformed beyond the frozen original normalization.
The default inference interface never loads supervision. Dataset construction
rejects mixed personnel roles and protected patients before opening any source.
"""
from __future__ import annotations

from collections import OrderedDict
import hashlib
import json
import os
from pathlib import Path

import h5py
import numpy as np

FS, INPUT_SECONDS, TRIM_SECONDS = 32, 80, 900
TARGET_START, TARGET_SECONDS, STRIDE_SECONDS = 40, 10, 10
CHANNELS = ('Flow', 'SpO2', 'Thor', 'Abdo')
FIT_ROLES = frozenset(('train', 'val_cal', 'val_select'))
TASKS = ('respiratory', 'sleep')


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def signature(path):
    p = Path(path).resolve()
    stat = p.stat()
    return dict(path=str(p), size=stat.st_size, mtime_ns=stat.st_mtime_ns)


def verify_file(path, expected):
    if not isinstance(expected, str) or len(expected) != 64 or sha(path) != expected:
        raise ValueError('SOURCE_CONTENT_CHANGED:' + str(path))


def verify_signature(expected):
    if not isinstance(expected, dict) or signature(expected['path']) != expected:
        raise ValueError('SOURCE_SIGNATURE_CHANGED:' + str(expected))


def assert_fit_row(row):
    if (row.get('usage_role') not in FIT_ROLES or row.get('reserved_patient') is not False
            or row.get('fitting_prohibited') is not False):
        raise ValueError('FIT_PATIENT_PERMISSION_REQUIRED_BEFORE_SOURCE_ACCESS')
    if row.get('status') != 'READY':
        raise ValueError('READY_RECORD_REQUIRED')


def original_binary_targets(raw_labels, input_starts_absolute):
    """Equivalent to nsrr_dataset.binary_center_targets, with EDF clock input."""
    labels = np.asarray(raw_labels)
    starts = np.asarray(input_starts_absolute)
    if (labels.ndim != 1 or labels.dtype.kind not in 'biuf'
            or not np.isfinite(labels).all()
            or np.any((labels < 0) | (labels > 4) | (labels != np.floor(labels)))):
        raise ValueError('INVALID_ORIGINAL_HDF_RESPIRATORY_LABELS')
    if starts.ndim != 1 or starts.dtype.kind not in 'iu':
        raise ValueError('INTEGER_EDF_INPUT_STARTS_REQUIRED')
    local = (starts.astype(np.int64) - TRIM_SECONDS) * FS
    if np.any(local < 0) or np.any(local + INPUT_SECONDS * FS > len(labels)):
        raise ValueError('RESPIRATORY_TARGET_OUTSIDE_RETAINED_HDF')
    if not len(local):
        return np.empty(0, np.int8)
    prefix = np.concatenate(([0], np.cumsum(labels > 0, dtype=np.int64)))
    complete_runs = prefix[160:] - prefix[:-160]
    run_prefix = np.concatenate(([0], np.cumsum(complete_runs == 160, dtype=np.int64)))
    left = local + TARGET_START * FS
    right = local + (TARGET_START + TARGET_SECONDS) * FS - 160 + 1
    return (run_prefix[right] > run_prefix[left]).astype(np.int8)


def sleep_window_targets(full_edf_sleep, input_starts_absolute):
    """New 10-second sleep target: all seconds known, >=5 sleeping seconds."""
    sleep = np.asarray(full_edf_sleep)
    starts = np.asarray(input_starts_absolute)
    if (sleep.ndim != 1 or sleep.dtype.kind not in 'biu'
            or not np.isin(sleep, (-1, 0, 1)).all()):
        raise ValueError('INVALID_AUDITED_SLEEP_TARGET')
    if starts.ndim != 1 or starts.dtype.kind not in 'iu':
        raise ValueError('INTEGER_EDF_INPUT_STARTS_REQUIRED')
    target = starts.astype(np.int64)[:, None] + TARGET_START + np.arange(TARGET_SECONDS)
    if np.any(target < 0) or np.any(target >= len(sleep)):
        raise ValueError('SLEEP_TARGET_OUTSIDE_FULL_EDF_CLOCK')
    seconds = sleep[target]
    labels = np.full(len(starts), -1, np.int8)
    known = (seconds >= 0).all(axis=1)
    labels[known] = ((seconds[known] == 1).sum(axis=1) >= 5).astype(np.int8)
    return labels


def validate_starts(row, starts, *, ordered=True):
    starts = np.asarray(starts)
    duration, retained = float(row['recording_seconds']), float(row['signal_seconds'])
    if (starts.ndim != 1 or starts.dtype.kind not in 'iu'
            or row.get('observation_offset') != TRIM_SECONDS
            or abs(retained - (duration - 1800)) > 1 / FS + 1e-9
            or np.any(starts < TRIM_SECONDS)
            or np.any((starts - TRIM_SECONDS) % STRIDE_SECONDS)
            or np.any(starts + INPUT_SECONDS > duration - TRIM_SECONDS + 1 / FS + 1e-9)
            or (ordered and len(starts) > 1 and np.any(np.diff(starts) <= 0))):
        raise ValueError('ORIGINAL_INPUT_CLOCK_OR_WINDOW_PLAN_CHANGED')
    return starts.astype(np.int64, copy=False)


def load_record(row, *, labels=True):
    """Load only small window arrays. Labels are never implicitly inferred."""
    assert_fit_row(row)
    verify_file(row['input_plan_path'], row['input_plan_sha256'])
    with np.load(row['input_plan_path'], allow_pickle=False) as plan:
        starts = validate_starts(row, plan['input_starts'].copy())
    result = dict(input_starts=starts, target_starts=starts + TARGET_START,
                  intervals=np.column_stack((starts + TARGET_START, starts + TARGET_START + TARGET_SECONDS)))
    if labels:
        verify_file(row['window_targets_path'], row['window_targets_sha256'])
        with np.load(row['window_targets_path'], allow_pickle=False) as prepared:
            if not np.array_equal(starts, prepared['input_starts']):
                raise ValueError('WINDOW_SUPERVISION_PLAN_CHANGED')
            for task in TASKS:
                value = prepared[task].copy()
                allowed = (0, 1) if task == 'respiratory' else (-1, 0, 1)
                if value.shape != starts.shape or not np.isin(value, allowed).all():
                    raise ValueError('WINDOW_SUPERVISION_SCHEMA_CHANGED:' + task)
                result[task] = value.astype(np.int8)
    return result


class SignalBank:
    """Small process-local read-only LRU, equivalent to frozen TimeBase Bank."""
    def __init__(self, max_open=64):
        self.max_open = int(max_open)
        self.resources = OrderedDict()
        self.pid = None

    @staticmethod
    def _close(resource):
        if isinstance(resource, h5py.File):
            resource.close()
        elif getattr(resource, '_mmap', None) is not None:
            resource._mmap.close()

    def close(self):
        for resource, _, _, overlay in self.resources.values():
            self._close(resource)
            if overlay is not None:
                self._close(overlay)
        self.resources.clear()

    def __getstate__(self):
        return dict(max_open=self.max_open, resources=OrderedDict(), pid=None)

    def _open(self, row):
        assert_fit_row(row)
        if self.pid != os.getpid():
            self.close()
            self.pid = os.getpid()
        key = row['record_id']
        if key in self.resources:
            value = self.resources.pop(key)
            self.resources[key] = value
            return value
        verify_signature(row['source_hdf_signature'])
        verify_signature(row['signal_signature'])
        if Path(row['signal_path']).resolve() != Path(row['signal_signature']['path']).resolve():
            raise ValueError('SIGNAL_PATH_BINDING_MISMATCH')
        count = round(float(row['signal_seconds']) * FS)
        if row['signal_format'] == 'memmap':
            resource = np.load(row['signal_path'], mmap_mode='r', allow_pickle=False)
            if resource.shape != (4, count) or resource.dtype != np.float32:
                raise ValueError('SIGNAL_CACHE_SCHEMA_CHANGED')
        elif row['signal_format'] == 'hdf5':
            resource = h5py.File(row['signal_path'], 'r', rdcc_nbytes=4 * 1024**2)
            if any(resource[name + '/signal_samples'].shape != (count,) for name in CHANNELS):
                resource.close()
                raise ValueError('HDF_SIGNAL_SCHEMA_CHANGED')
        else:
            raise ValueError('UNKNOWN_SIGNAL_FORMAT')
        mean = np.asarray(row['normalization']['mean'], np.float64)[:, None]
        std = np.asarray(row['normalization']['std'], np.float64)[:, None]
        if (mean.shape != (4, 1) or std.shape != (4, 1) or not np.isfinite(mean).all()
                or not np.isfinite(std).all() or np.any(std <= 0)
                or mean[1, 0] != 0 or std[1, 0] != 1):
            self._close(resource)
            raise ValueError('FROZEN_ORIGINAL_NORMALIZATION_REQUIRED')
        overlay = None
        correction = row.get('flow_override')
        if correction is not None:
            if (correction.get('reason') != 'legacy_flow_alias_preempted_verified_thermal_AIRFLOW'
                    or correction.get('raw_channel') != 1 or correction.get('raw_time_origin_seconds') != 0
                    or correction.get('observation_offset_seconds') != TRIM_SECONDS
                    or correction.get('sensor_type') != 'thermal_oronasal'
                    or correction.get('original_name', '').strip().upper() not in {'AUX', 'NEWAIR', 'NEW AIR'}
                    or correction.get('approved_name', '').strip().upper() != 'AIRFLOW'):
                self._close(resource)
                raise ValueError('UNREGISTERED_FLOW_OVERRIDE')
            verify_signature(correction['raw_signature'])
            if Path(correction['raw_path']).resolve() != Path(correction['raw_signature']['path']).resolve():
                raise ValueError('FLOW_OVERRIDE_PATH_BINDING_MISMATCH')
            overlay = np.load(correction['raw_path'], mmap_mode='r', allow_pickle=False)
            if overlay.shape != (4, round(float(row['recording_seconds']) * FS)) or overlay.dtype != np.float32:
                raise ValueError('FLOW_OVERRIDE_ARRAY_SCHEMA_CHANGED')
        value = resource, mean, std, overlay
        self.resources[key] = value
        while len(self.resources) > self.max_open:
            _, (resource_old, _, _, overlay_old) = self.resources.popitem(last=False)
            self._close(resource_old)
            if overlay_old is not None:
                self._close(overlay_old)
        return value

    def batch(self, row, starts):
        starts = validate_starts(row, np.asarray(starts), ordered=False)
        resource, mean, std, overlay = self._open(row)
        output = np.empty((len(starts), 4, INPUT_SECONDS * FS), np.float32)
        for index, absolute in enumerate(starts):
            left = int(absolute - TRIM_SECONDS) * FS
            right = left + INPUT_SECONDS * FS
            if isinstance(resource, h5py.File):
                values = np.stack([resource[name + '/signal_samples'][left:right] for name in CHANNELS])
            else:
                values = resource[:, left:right]
            if overlay is not None:
                values = np.array(values, dtype=np.float32, copy=True)
                values[0] = overlay[1, int(absolute) * FS:int(absolute) * FS + INPUT_SECONDS * FS]
            output[index] = ((np.asarray(values, np.float64) - mean) / std).astype(np.float32)
        output[:, 1] = np.clip(output[:, 1] / np.float32(100), 0, 1)
        if not np.isfinite(output).all():
            raise ValueError('NONFINITE_REGISTERED_INPUT')
        return output


class RecordDataset:
    """All input-valid windows; task=None opens no target file."""
    def __init__(self, row, task=None, max_open=1):
        assert_fit_row(row)
        if task is not None and task not in TASKS:
            raise ValueError('UNKNOWN_WINDOW_TASK')
        self.row, self.task = row, task
        self.arrays = load_record(row, labels=task is not None)
        self.input_starts = self.arrays['input_starts']
        self.target_starts, self.intervals = self.arrays['target_starts'], self.arrays['intervals']
        self.bank = SignalBank(max_open)

    def __len__(self):
        return len(self.input_starts)

    def __getitem__(self, index):
        return self.__getitems__([index])[0]

    def __getitems__(self, indices):
        import torch
        selected = np.asarray(indices, np.int64)
        if np.any(selected < 0) or np.any(selected >= len(self)):
            raise IndexError('Window index out of range')
        values = self.bank.batch(self.row, self.input_starts[selected])
        if self.task is None:
            return [torch.from_numpy(x) for x in values]
        return [(torch.from_numpy(x), int(self.arrays[self.task][i])) for x, i in zip(values, selected)]

    def close(self):
        self.bank.close()


class WindowDataset:
    """A single independent role, with task-unknown windows excluded from loss."""
    def __init__(self, rows, task, max_open=64):
        if task not in TASKS:
            raise ValueError('UNKNOWN_WINDOW_TASK')
        self.rows, self.task = list(rows), task
        if not self.rows:
            raise ValueError('NONEMPTY_FIT_POPULATION_REQUIRED')
        for row in self.rows:
            assert_fit_row(row)
        if len({r['usage_role'] for r in self.rows}) != 1:
            raise ValueError('MIXED_FIT_ROLES_FORBIDDEN')
        self.role = self.rows[0]['usage_role']
        self.starts, self.targets, self.offsets = [], [], [0]
        self.class_counts = np.zeros(2, np.int64)
        for row in self.rows:
            arrays = load_record(row)
            known = arrays[task] >= 0
            starts, targets = arrays['input_starts'][known], arrays[task][known]
            self.starts.append(starts)
            self.targets.append(targets)
            self.offsets.append(self.offsets[-1] + len(starts))
            self.class_counts += np.bincount(targets, minlength=2)
        self.offsets = np.asarray(self.offsets, np.int64)
        self.class_counts = self.class_counts.tolist()
        if not self.offsets[-1]:
            raise ValueError('NO_KNOWN_WINDOWS_FOR_TASK')
        self.bank = SignalBank(max_open)
        self.person_ids = sorted({r['canonical_person_id'] for r in self.rows})

    def __len__(self):
        return int(self.offsets[-1])

    def __getitem__(self, index):
        return self.__getitems__([index])[0]

    def __getitems__(self, indices):
        import torch
        groups, result = {}, [None] * len(indices)
        for destination, index in enumerate(indices):
            index = int(index)
            if not 0 <= index < len(self):
                raise IndexError(index)
            record = int(np.searchsorted(self.offsets, index, side='right') - 1)
            local = index - self.offsets[record]
            groups.setdefault(record, []).append((destination, local))
        for record, requests in groups.items():
            local = np.asarray([i for _, i in requests], np.int64)
            values = self.bank.batch(self.rows[record], self.starts[record][local])
            for batch_index, (destination, item) in enumerate(requests):
                result[destination] = (torch.from_numpy(values[batch_index]), int(self.targets[record][item]))
        return result

    def validate_sources(self):
        for row in self.rows:
            verify_signature(row['source_hdf_signature'])
            verify_signature(row['signal_signature'])
            verify_file(row['input_plan_path'], row['input_plan_sha256'])
            verify_file(row['window_targets_path'], row['window_targets_sha256'])
            correction = row.get('flow_override') or row.get('flow_identity_equivalence')
            if correction:
                verify_signature(correction['raw_signature'])

    def close(self):
        self.bank.close()
