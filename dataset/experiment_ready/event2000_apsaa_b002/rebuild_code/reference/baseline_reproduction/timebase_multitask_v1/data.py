"""Read-only TimeBase data adapter on the original EDF clock.

Signals retain the reviewed TimeBase 900-second trim and record normalization.
Targets are audited clinical-event annotations, never the old occupancy labels.
SHHS2 confidence records expose signals and QC only through this module.
"""
from __future__ import annotations

from collections import OrderedDict
import hashlib
import json
import math
import os
from pathlib import Path

import h5py
import numpy as np

CHANNELS = ('Flow', 'SpO2', 'Thor', 'Abdo')
FS = 32
INPUT_SECONDS = 80
TARGET_START = 40
TARGET_SECONDS = 10
TRIM_SECONDS = 900
FIT_ROLES = frozenset({'train', 'val_cal', 'val_select'})
CP_ROLES = frozenset({'cp_calibration', 'cp_evaluation'})
TASKS = ('event', 'sleep', 'onset', 'offset', 'anchor')


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(8 * 1024**2), b''):
            h.update(block)
    return h.hexdigest()


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                     allow_nan=False).encode()).hexdigest()


def verify_file(path, expected):
    if not expected or sha(path) != expected:
        raise ValueError('DATA_SOURCE_HASH_CHANGED:' + str(path))


def signature(path):
    path = Path(path)
    if path.is_symlink() or not path.is_file():
        raise ValueError('REGULAR_SOURCE_FILE_REQUIRED:' + str(path))
    stat = path.stat()
    return dict(path=str(path.resolve()), size=stat.st_size, mtime_ns=stat.st_mtime_ns)


def verify_signature(expected):
    if signature(expected['path']) != expected:
        raise ValueError('DATA_SOURCE_SIGNATURE_CHANGED:' + expected['path'])


def canonical_person(record_id):
    if not isinstance(record_id, str) or not record_id.startswith(('shhs1-', 'shhs2-')):
        raise ValueError('SHHS_ID_REQUIRED')
    suffix = record_id.split('-', 1)[1]
    if not suffix.isdigit():
        raise ValueError('CANONICAL_SHHS_ID_REQUIRED')
    return 'shhs:' + suffix


def assign_roles(train_ids, val_ids, shhs2_people, salt='timebase_multitask_v1_cal_seed42'):
    """Preserve original validation and reserve 10% of source TRAIN for thresholds."""
    train, val = list(train_ids), list(val_ids)
    if len(train) != len(set(train)) or len(val) != len(set(val)) or set(train) & set(val):
        raise ValueError('DUPLICATE_OR_OVERLAPPING_SOURCE_PATIENTS')
    source = set(train) | set(val)
    if source & set(shhs2_people):
        raise ValueError('SHHS2_PATIENT_IN_TIMEBASE_DEVELOPMENT')
    if len(train) < 2 or not val:
        raise ValueError('SOURCE_TRAIN_AND_VALIDATION_REQUIRED')
    order = sorted(train, key=lambda p: (hashlib.sha256((salt + '|' + p).encode()).digest(), p))
    count = max(1, int(math.ceil(len(order) * .1)))
    roles = {p: ('val_cal' if i < count else 'train') for i, p in enumerate(order)}
    roles.update({p: 'val_select' for p in val})
    return roles


def check_duplicate_sources(rows):
    """Reject active duplicate EDFs/physical arrays, including across CP roles."""
    for key in ('source_edf_sha256', 'source_raw_sha256'):
        seen = {}
        for row in rows:
            if row.get('status') != 'READY':
                continue
            value = row.get(key)
            if not value:
                raise ValueError('SOURCE_HASH_REQUIRED:' + key)
            if value in seen:
                raise ValueError('DUPLICATE_ACTIVE_SOURCE:' + key + ':' + row['record_id'])
            seen[value] = row['record_id']


def make_plan(recording_seconds, signal_seconds, qc_starts, *, observation_offset=TRIM_SECONDS,
              signal_valid_seconds=None):
    """Absolute 80s inputs, disjoint 10s centers; never cross a QC gap or trim."""
    n = int(math.floor(float(recording_seconds)))
    if (not math.isfinite(float(recording_seconds)) or n <= 0 or
            observation_offset != TRIM_SECONDS or not isinstance(signal_seconds, (int, np.integer)) or
            signal_seconds <= INPUT_SECONDS or abs(signal_seconds - (recording_seconds - 2*TRIM_SECONDS)) > 1/FS):
        raise ValueError('EXACT_EDF_TO_RETAINED_TIME_MAPPING_REQUIRED')
    starts = np.asarray(qc_starts)
    if (starts.ndim != 1 or starts.dtype.kind not in 'iu' or len(np.unique(starts)) != len(starts) or
            np.any(starts < 0) or np.any(starts % 30) or np.any(starts + 30 > n)):
        raise ValueError('ORIGINAL_QC_30_SECOND_GRID_REQUIRED')
    good = np.zeros(n, bool)
    for start in starts:
        good[int(start):int(start)+30] = True
    begin, end = observation_offset, observation_offset + int(signal_seconds)
    good[:begin] = False
    good[end:] = False
    if signal_valid_seconds is not None:
        local = np.asarray(signal_valid_seconds)
        if local.dtype.kind != 'b' or local.shape != (signal_seconds,):
            raise ValueError('RETAINED_SIGNAL_VALIDITY_SHAPE')
        good[begin:end] &= local
    possible = np.arange(begin, end - INPUT_SECONDS + 1, TARGET_SECONDS, dtype=np.int64)
    bad_prefix = np.r_[0, np.cumsum(~good, dtype=np.int64)]
    selected = possible[(bad_prefix[possible + INPUT_SECONDS] - bad_prefix[possible]) == 0]
    valid = np.zeros(n, bool)
    for start in selected:
        valid[start+TARGET_START:start+TARGET_START+TARGET_SECONDS] = True
    return selected, valid


def binary_anchor(event_targets):
    """Continuous >=5s in central 10s; unknown labels propagate only if decisive."""
    target = np.asarray(event_targets)
    if target.shape[-1:] != (TARGET_SECONDS,) or not np.isin(target, [-1, 0, 1]).all():
        raise ValueError('TEN_SECOND_KNOWN_UNKNOWN_ANCHOR_REQUIRED')
    definite = np.zeros(target.shape[:-1], bool)
    possible = np.zeros(target.shape[:-1], bool)
    for i in range(TARGET_SECONDS-5+1):
        definite |= np.all(target[..., i:i+5] == 1, axis=-1)
        possible |= np.all(target[..., i:i+5] != 0, axis=-1)
    return np.where(definite, 1, np.where(possible, -1, 0)).astype(np.int64)


def make_targets(starts, event, sleep, decisions, recording_seconds):
    """Use original event identities for boundaries; never infer them from runs."""
    n = int(math.floor(float(recording_seconds)))
    starts, event, sleep = np.asarray(starts), np.asarray(event), np.asarray(sleep)
    if (starts.ndim != 1 or starts.dtype.kind not in 'iu' or len(np.unique(starts)) != len(starts) or
            np.any(starts < 0) or np.any(starts % 30) or np.any(starts+30 > n) or
            event.shape != (len(starts), 30) or sleep.shape != (len(starts),) or
            not np.isin(event, [-1, 0, 1]).all() or not np.isin(sleep, [-1, 0, 1]).all()):
        raise ValueError('AUDITED_DENSE_TARGET_SCHEMA_REQUIRED')
    full_event, full_sleep = np.full(n, -1, np.int8), np.full(n, -1, np.int8)
    indices = starts[:, None] + np.arange(30)
    full_event[indices] = event
    full_sleep[indices] = sleep[:, None]
    if np.any((full_event >= 0) & (full_sleep != 1)):
        raise ValueError('EVENT_SUPERVISION_MUST_BE_KNOWN_SLEEP_ONLY')
    onset = np.where(full_event >= 0, 0, -1).astype(np.int8)
    offset = onset.copy()
    ids, counts = set(), dict(qualified_instances=0, onset_collisions=0, offset_collisions=0,
                             onset_supervised=0, offset_supervised=0)
    for item in decisions:
        identity = item.get('source_index')
        if identity is None or identity in ids:
            raise ValueError('UNIQUE_ORIGINAL_EVENT_ID_REQUIRED')
        ids.add(identity)
        a, b = float(item['start']), float(item['end'])
        if not math.isfinite(a) or not math.isfinite(b) or not (0 <= a < b):
            raise ValueError('ORIGINAL_EVENT_TIME_OUTSIDE_EDF')
        if item.get('label') != 1:
            continue
        counts['qualified_instances'] += 1
        for target, at, name in ((onset, a, 'onset'), (offset, b, 'offset')):
            index = int(math.floor(at))
            if index < n and target[index] >= 0:
                counts[name + '_collisions'] += int(target[index] == 1)
                counts[name + '_supervised'] += 1
                target[index] = 1
    return dict(event=full_event, sleep=full_sleep, onset=onset, offset=offset), counts


def inference_plan(row):
    if row.get('status') != 'READY':
        raise ValueError('READY_SIGNAL_RECORD_REQUIRED')
    verify_file(row['input_plan_path'], row['input_plan_sha256'])
    with np.load(row['input_plan_path'], allow_pickle=False) as f:
        starts, valid = f['input_starts'].copy(), f['valid'].copy()
    if (starts.ndim != 1 or starts.dtype.kind not in 'iu' or valid.dtype.kind != 'b' or
            valid.shape != (int(math.floor(row['recording_seconds'])),) or
            len(starts) != row['input_windows']):
        raise ValueError('INFERENCE_PLAN_SCHEMA_CHANGED')
    return starts, valid


def development_targets(row):
    if row['analysis_role'] not in FIT_ROLES or row.get('fitting_prohibited'):
        raise ValueError('CP_OR_EXTERNAL_TARGET_ACCESS_FORBIDDEN')
    verify_file(row['targets_path'], row['targets_sha256'])
    n = int(math.floor(row['recording_seconds']))
    with np.load(row['targets_path'], allow_pickle=False) as f:
        out = {name: f[name].copy() for name in ('event', 'sleep', 'onset', 'offset')}
    if any(value.shape != (n,) or value.dtype.kind != 'i' or not np.isin(value, [-1,0,1]).all()
           for value in out.values()):
        raise ValueError('DEVELOPMENT_TARGET_SCHEMA_CHANGED')
    return out


class Bank:
    """LRU of existing memmaps/HDF files; no shared-cache mutations or signal copies."""
    def __init__(self, max_open=64):
        self.max_open = int(max_open)
        if self.max_open < 1:
            raise ValueError('POSITIVE_SIGNAL_LRU_LIMIT_REQUIRED')
        self.resources = OrderedDict()
        self.verified_overlay_sources = set()
        self.pid = os.getpid()

    def close(self):
        for resource, _, _, overlay in self.resources.values():
            if isinstance(resource, h5py.File):
                resource.close()
            elif getattr(resource, '_mmap', None) is not None:
                resource._mmap.close()
            if overlay is not None and getattr(overlay,'_mmap',None) is not None:
                overlay._mmap.close()
        self.resources.clear()

    def __getstate__(self):
        state = self.__dict__.copy()
        state['resources'] = OrderedDict()
        state['verified_overlay_sources'] = set()
        state['pid'] = None
        return state

    def _open(self, row):
        if os.getpid() != self.pid:
            self.close()
            self.verified_overlay_sources.clear()
            self.pid = os.getpid()
        key = row['record_id']
        if key in self.resources:
            value = self.resources.pop(key)
            self.resources[key] = value
            return value
        verify_signature(row['source_hdf_signature'])
        verify_signature(row['signal_signature'])
        if row['signal_format'] == 'memmap':
            resource = np.load(row['signal_path'], mmap_mode='r', allow_pickle=False)
            if resource.shape != (4, row['signal_seconds']*FS) or resource.dtype != np.float32:
                raise ValueError('SIGNAL_CACHE_SCHEMA_CHANGED')
        elif row['signal_format'] == 'hdf5':
            resource = h5py.File(row['signal_path'], 'r', rdcc_nbytes=4*1024**2)
        else:
            raise ValueError('UNREGISTERED_SIGNAL_FORMAT')
        mean = np.asarray(row['normalization']['mean'], np.float64)[:, None]
        std = np.asarray(row['normalization']['std'], np.float64)[:, None]
        if (mean.shape != (4,1) or std.shape != (4,1) or not np.isfinite(mean).all() or
                not np.isfinite(std).all() or np.any(std <= 0) or mean[1,0] != 0 or std[1,0] != 1):
            raise ValueError('FROZEN_TIMEBASE_NORMALIZATION_REQUIRED')
        overlay=None
        if row.get('flow_override') is not None:
            correction=row['flow_override']
            if (correction.get('reason')!='legacy_flow_alias_preempted_verified_thermal_AIRFLOW' or
                    correction.get('raw_channel')!=1 or correction.get('raw_time_origin_seconds')!=0 or
                    correction.get('observation_offset_seconds')!=TRIM_SECONDS or
                    correction.get('sensor_type')!='thermal_oronasal' or
                    correction.get('original_name','').strip().upper() not in {'AUX','NEWAIR','NEW AIR'} or
                    correction.get('approved_name','').strip().upper()!='AIRFLOW'):
                raise ValueError('UNREGISTERED_FLOW_OVERRIDE')
            verify_signature(correction['raw_signature'])
            if str(Path(correction['raw_path']).resolve())!=correction['raw_signature']['path']:
                raise ValueError('FLOW_OVERRIDE_PATH_BINDING_MISMATCH')
            proof=(correction['raw_path'],correction['raw_sha256'],digest(correction['raw_signature']))
            if proof not in self.verified_overlay_sources:
                verify_file(correction['raw_path'],correction['raw_sha256'])
                self.verified_overlay_sources.add(proof)
            overlay=np.load(correction['raw_path'],mmap_mode='r',allow_pickle=False)
            if overlay.shape!=(4,round(row['recording_seconds']*FS)) or overlay.dtype!=np.float32:
                raise ValueError('FLOW_OVERRIDE_ARRAY_SCHEMA_CHANGED')
        value = resource, mean, std, overlay
        self.resources[key] = value
        while len(self.resources) > self.max_open:
            _, (old, _, _, old_overlay) = self.resources.popitem(last=False)
            if isinstance(old, h5py.File):
                old.close()
            elif getattr(old, '_mmap', None) is not None:
                old._mmap.close()
            if old_overlay is not None and getattr(old_overlay,'_mmap',None) is not None:
                old_overlay._mmap.close()
        return value

    def batch(self, row, input_starts_seconds):
        resource, mean, std, overlay = self._open(row)
        starts = np.asarray(input_starts_seconds)
        if starts.ndim != 1 or starts.dtype.kind not in 'iu':
            raise ValueError('INTEGER_ABSOLUTE_INPUT_STARTS_REQUIRED')
        local = starts - row['observation_offset']
        if np.any(local < 0) or np.any(local+INPUT_SECONDS > row['signal_seconds']) or np.any(local % 10):
            raise ValueError('INPUT_OUTSIDE_REGISTERED_TRIM_OR_GRID')
        output = np.empty((len(starts), 4, INPUT_SECONDS*FS), np.float32)
        for i, second in enumerate(local):
            a, b = int(second)*FS, (int(second)+INPUT_SECONDS)*FS
            if isinstance(resource, h5py.File):
                values = np.stack([resource[name+'/signal_samples'][a:b] for name in CHANNELS])
            else:
                values = resource[:, a:b]
            if overlay is not None:
                values=np.array(values,dtype=np.float32,copy=True)
                absolute=int(starts[i])*FS
                values[0]=overlay[1,absolute:absolute+INPUT_SECONDS*FS]
            output[i] = ((np.asarray(values, np.float64)-mean)/std).astype(np.float32)
        output[:, 1] = np.clip(output[:, 1]/np.float32(100), 0, 1)
        if not np.isfinite(output).all():
            raise ValueError('NONFINITE_REGISTERED_INPUT')
        return output


class AllWindows:
    """Full eligible TRAIN windows, batched by record with no per-window file hashes."""
    def __init__(self, rows, max_open=64):
        self.rows = [r for r in rows if r.get('status') == 'READY' and r.get('train_eligible')]
        if not self.rows or any(r['analysis_role'] != 'train' or r.get('fitting_prohibited') for r in self.rows):
            raise ValueError('ONLY_ELIGIBLE_TRAIN_PATIENTS_ALLOWED')
        self.person_ids = sorted({r['person_id'] for r in self.rows})
        self.estimated_resident_target_bytes = sum(int(r['recording_seconds'])*4 for r in self.rows)
        self.starts = []
        self.offsets = [0]
        self.class_counts = {task: [0,0] for task in TASKS}
        for row in self.rows:
            registered, _ = inference_plan(row)
            with np.load(row['input_plan_path'], allow_pickle=False) as plan:
                starts = plan['supervised_starts'].copy()
            if (starts.ndim != 1 or starts.dtype.kind not in 'iu' or
                    len(starts) != row['supervised_windows'] or
                    not np.isin(starts,registered).all() or len(np.unique(starts))!=len(starts)):
                raise ValueError('SUPERVISED_WINDOW_INDEX_CHANGED')
            self.starts.append(starts)
            self.offsets.append(self.offsets[-1]+len(starts))
            for task in TASKS:
                self.class_counts[task] = [a+b for a,b in zip(self.class_counts[task],row['class_counts'][task])]
        self.offsets = np.asarray(self.offsets, np.int64)
        self.bank = Bank(max_open)
        # Small int8 labels remain resident after their first verified read.
        # Waveform mappings alone use an LRU. Global window shuffling must not
        # repeatedly hash/decompress a label archive for every sample.
        self.labels = {}
        self.label_signatures = {}
        self.max_open = max_open

    def validate_sources(self):
        """Epoch-boundary identity checks, without rereading entire waveforms."""
        checked={}
        for row in self.rows:
            verify_signature(row['source_hdf_signature'])
            verify_signature(row['signal_signature'])
            if row.get('flow_override') is not None:
                correction=row['flow_override']
                verify_signature(correction['raw_signature'])
            pins=dict(row.get('source_pins',{}))
            pins[row['input_plan_path']]=row['input_plan_sha256']
            pins[row['targets_path']]=row['targets_sha256']
            if row.get('flow_override') is not None:
                pins[correction['raw_path']]=correction['raw_sha256']
            for path,expected in pins.items():
                if path in checked and checked[path]!=expected:
                    raise ValueError('CONFLICTING_DATA_SOURCE_PINS')
                if path not in checked:
                    verify_file(path,expected)
                    checked[path]=expected

    def __len__(self):
        return int(self.offsets[-1])

    def _targets(self, record):
        if record not in self.labels:
            self.labels[record] = development_targets(self.rows[record])
            self.label_signatures[record] = signature(self.rows[record]['targets_path'])
        else:
            verify_signature(self.label_signatures[record])
        return self.labels[record]

    def __getitem__(self, index):
        return self.__getitems__([index])[0]

    def __getitems__(self, indices):
        groups = {}
        for destination, index in enumerate(indices):
            index = int(index)
            if not 0 <= index < len(self):
                raise IndexError(index)
            record = int(np.searchsorted(self.offsets, index, side='right')-1)
            start = self.starts[record][index-self.offsets[record]]
            groups.setdefault(record, []).append((destination, start))
        result = [None]*len(indices)
        for record, requests in groups.items():
            batch = self.bank.batch(self.rows[record], np.asarray([s for _,s in requests], np.int64))
            labels = self._targets(record)
            for i, (destination, start) in enumerate(requests):
                a = int(start)+TARGET_START
                target = {key: value[a:a+TARGET_SECONDS].astype(np.int64) for key,value in labels.items()}
                anchor = binary_anchor(target['event'])
                if not ((target['event']>=0).any() or (target['sleep']>=0).any() or anchor>=0):
                    raise ValueError('NO_COMMON_HEAD_SUPERVISION_IN_REGISTERED_TRAIN_WINDOW')
                result[destination] = dict(x=batch[i], **target, anchor=anchor)
        return result
