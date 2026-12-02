"""Label-free original TimeBase HDF inputs for new patients and frozen tests.

Supported input: the original four-channel 32-Hz HDF format, already trimmed
by 900 seconds at both ends, with explicit metadata identifying the recording
clock. This adapter does not read labels, staging, event counts or annotations.
Raw EDF conversion is a separate, explicitly mapped signal-only adapter; its
receipt is bound here when supplied. No annotation-based converter is invoked.
"""
from __future__ import annotations

import hashlib
from functools import lru_cache
import json
import math
import os
from pathlib import Path

import h5py
import numpy as np

SCHEMA = 'original_TimeBase_label_free_HDF_input_v1'
FS, INPUT_SECONDS, STRIDE_SECONDS, TRIM_SECONDS = 32, 80, 10, 900
CHANNELS = ('Flow', 'SpO2', 'Thor', 'Abdo')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def sha(path):
    value = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(8 * 1024**2), b''):
            value.update(block)
    return value.hexdigest()


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def signature(path):
    path = Path(path).resolve(); stat = path.stat()
    return dict(path=str(path), size=stat.st_size, mtime_ns=stat.st_mtime_ns)


def verify_signature(value):
    require(isinstance(value, dict) and signature(value['path']) == value, 'SIGNAL_SOURCE_SIGNATURE_CHANGED')


def write(path, value, immutable=False):
    path = Path(path)
    if immutable and path.exists():
        require(read(path) == value, 'IMMUTABLE_INPUT_ARTIFACT_CHANGED:' + str(path)); return
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + f'.{os.getpid()}.pending')
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    os.replace(temporary, path)


def _text(value):
    return value.decode() if isinstance(value, bytes) else str(value)


def robust95(values):
    values = np.asarray(values, np.float64)
    require(np.isfinite(values).all(), 'NONFINITE_NORMALIZATION_INPUT')
    if not len(values): return 0., 1.
    if len(values) == 1: return float(values[0]), 1.
    keep = max(2, int(math.floor(.95 * len(values))))
    order = np.argsort(np.abs(values - values.mean()), kind='stable')
    selected = values[order[:keep]]
    return float(selected.mean()), max(float(selected.std(ddof=1)), 1e-6)


def input_plan(recording_seconds, retained_samples, valid_samples):
    duration = float(recording_seconds)
    require(math.isfinite(duration) and duration > 1800
            and abs(retained_samples / FS - (duration - 1800)) <= 1 / FS + 1e-9,
            'ORIGINAL_HDF_TO_RECORDING_CLOCK_REQUIRED')
    valid = np.asarray(valid_samples)
    require(valid.dtype.kind == 'b' and valid.shape == (retained_samples,), 'SAMPLE_VALIDITY_SHAPE_CHANGED')
    seconds = retained_samples // FS
    good = valid[:seconds * FS].reshape(-1, FS).all(axis=1)
    possible = np.arange(0, seconds - INPUT_SECONDS + 1, STRIDE_SECONDS, dtype=np.int64)
    prefix = np.r_[0, np.cumsum(~good, dtype=np.int64)]
    starts = possible[prefix[possible + INPUT_SECONDS] == prefix[possible]] + TRIM_SECONDS
    intervals = np.column_stack((starts + 40, starts + 50))
    return starts, intervals


@lru_cache(maxsize=8)
def _registered_sources(path, expected_sha, size, mtime_ns):
    # A registry is metadata only; decode identity/source fields once per frozen
    # version rather than rescan thousands of records for every HDF window.
    require(sha(path) == expected_sha, 'REGISTERED_FLOW_PROVENANCE_CHANGED')
    from .evaluation import metadata_rows
    rows = metadata_rows(path, fields={'record_id', 'canonical_person_id', 'source', 'source_hdf_signature'})
    require(len({r['record_id'] for r in rows}) == len(rows), 'UNIQUE_REGISTERED_SOURCE_RECORDS_REQUIRED')
    return {r['record_id']: r for r in rows}


def _overlay(spec, hdf_flow_name, duration):
    correction = spec.get('flow_override')
    if correction is None:
        if hdf_flow_name.strip().upper() in {'AUX', 'NEWAIR', 'NEW AIR'}:
            proof = spec.get('registered_source_proof')
            require(isinstance(proof, dict), 'AMBIGUOUS_LEGACY_FLOW_REQUIRES_VERIFIED_OVERLAY_OR_REGISTERED_SOURCE')
            require(sha(proof['path']) == proof['sha256'], 'REGISTERED_FLOW_PROVENANCE_CHANGED')
            stamp = signature(proof['path'])
            selected = _registered_sources(stamp['path'], proof['sha256'], stamp['size'], stamp['mtime_ns']).get(spec['record_id'], {})
            require(selected.get('canonical_person_id') == spec['canonical_person_id']
                    and (selected.get('source') or selected.get('source_hdf_signature')) == signature(spec['hdf_path']),
                    'REGISTERED_LEGACY_FLOW_IDENTITY_NOT_BOUND')
        return None
    require(correction.get('reason') == 'legacy_flow_alias_preempted_verified_thermal_AIRFLOW'
            and correction.get('raw_channel') == 1 and correction.get('raw_time_origin_seconds') == 0
            and correction.get('observation_offset_seconds') == 900
            and correction.get('sensor_type') == 'thermal_oronasal'
            and correction.get('original_name', '').strip().upper() == hdf_flow_name.strip().upper()
            and hdf_flow_name.strip().upper() in {'AUX', 'NEWAIR', 'NEW AIR'}
            and correction.get('approved_name', '').strip().upper() == 'AIRFLOW',
            'VERIFIED_FLOW_OVERLAY_CONTRACT_REQUIRED')
    verify_signature(correction['raw_signature'])
    require(Path(correction['raw_path']).resolve() == Path(correction['raw_signature']['path']).resolve(),
            'FLOW_OVERLAY_PATH_MISMATCH')
    require(isinstance(correction.get('raw_sha256'), str) and sha(correction['raw_path']) == correction['raw_sha256'],
            'VERIFIED_FLOW_OVERLAY_CONTENT_REQUIRED')
    array = np.load(correction['raw_path'], mmap_mode='r', allow_pickle=False)
    require(array.dtype == np.float32 and array.shape == (4, round(duration * FS)), 'FLOW_OVERLAY_SCHEMA_CHANGED')
    return array


def prepare_record(spec, output_path=None):
    """Return a self-bound signal row; never open any HDF label dataset.

    Required spec fields: record_id, canonical_person_id, hdf_path. Supply
    recording_seconds from original acquisition metadata, or explicitly set
    allow_hdf_duration_inference=true to use retained samples/32+1800. The
    latter is identified as the HDF's aligned recording clock, not an audited
    original EDF duration. An optional original_hdf_signature binds registered
    sources; existing_cache_dir may reuse an exact existing NPY cache. No
    full-size signal array or resampled cache is written.
    """
    require(isinstance(spec, dict), 'INPUT_SPEC_REQUIRED')
    record, person = spec.get('record_id'), spec.get('canonical_person_id')
    require(isinstance(record, str) and record and all(ch.isalnum() or ch in '-_.' for ch in record)
            and isinstance(person, str) and person, 'SAFE_RECORD_AND_CANONICAL_PERSON_ID_REQUIRED')
    path = Path(spec['hdf_path']).resolve(); stamp = signature(path)
    if spec.get('original_hdf_signature') is not None:
        require(stamp == spec['original_hdf_signature'], 'REGISTERED_HDF_SOURCE_CHANGED')
    require(spec.get('input_format', 'original_timebase_hdf') == 'original_timebase_hdf', 'SUPPORTED_PREPROCESSED_HDF_REQUIRED')
    conversion = spec.get('edf_conversion_receipt')
    if conversion is not None:
        require(sha(conversion['path']) == conversion['sha256'], 'EDF_CONVERSION_RECEIPT_CHANGED')
        evidence = read(conversion['path'])
        require(evidence.get('output_hdf_sha256') == sha(path)
                and evidence.get('hdf_spec') == {k: v for k, v in spec.items() if k != 'edf_conversion_receipt'},
                'EDF_CONVERSION_OUTPUT_NOT_BOUND')
    raw_overlay, cached = None, None
    try:
        with h5py.File(path, 'r') as hdf:
            require('info' in hdf, 'ORIGINAL_HDF_INFO_REQUIRED')
            info = hdf['info'].attrs
            require(_text(info['subject_id']) == record and float(info['target_fs']) == FS
                    and float(info['trim_seconds']) == TRIM_SECONDS
                    and json.loads(_text(info['canonical_channels_json'])) == list(CHANNELS),
                    'ORIGINAL_HDF_IDENTITY_RATE_CHANNELS_OR_TRIM_CHANGED')
            counts = [hdf[name + '/signal_samples'].shape for name in CHANNELS]
            require(all(len(shape) == 1 and shape == counts[0] for shape in counts), 'ALIGNED_FOUR_CHANNEL_ARRAYS_REQUIRED')
            n = counts[0][0]
            duration = spec.get('recording_seconds')
            if duration is None:
                require(spec.get('allow_hdf_duration_inference') is True, 'EXPLICIT_RECORDING_DURATION_REQUIRED')
                duration, clock = n / FS + 1800., 'HDF_aligned_recording_clock_inferred_from_registered_trim'
            else:
                duration, clock = float(duration), 'caller_declared_original_acquisition_clock'
            require(math.isfinite(duration) and abs(n / FS - (duration - 1800)) <= 1 / FS + 1e-9,
                    'ORIGINAL_HDF_TO_RECORDING_CLOCK_REQUIRED')
            quality = hdf.get('quality/valid_samples')
            mandatory = bool(hdf.attrs.get('requires_valid_samples', False)) or bool(info.get('requires_valid_samples', False))
            if quality is None:
                require(not mandatory, 'DECLARED_HDF_QUALITY_MASK_MISSING')
                valid = np.ones(n, bool)
            else:
                require(quality.shape == (n,) and quality.dtype.kind == 'b', 'HDF_QUALITY_MASK_SCHEMA_CHANGED')
                valid = quality[:]
            channel_metadata, values, stored = [], [], []
            flow_name = _text(hdf['Flow'].attrs['source_channel_name'])
            raw_overlay = _overlay(spec, flow_name, duration)
            for i, name in enumerate(CHANNELS):
                channel = hdf[name]; attrs = channel.attrs
                require(float(attrs['target_fs']) == FS, 'CHANNEL_SAMPLING_RATE_CHANGED')
                method = _text(attrs.get('resampling_method', ''))
                original_rate = float(attrs.get('original_fs', attrs.get('source_fs', FS)))
                acceptable = method == ('zero_order_hold' if name == 'SpO2' else 'polyphase')
                acceptable |= method == 'none' and math.isclose(original_rate, FS)
                require(acceptable, 'ORIGINAL_RESAMPLING_CONTRACT_REQUIRED:' + name)
                x = np.asarray(channel['signal_samples'][:], np.float32)
                stored.append(x)
                if i == 0 and raw_overlay is not None:
                    x = np.asarray(raw_overlay[1, 900 * FS:900 * FS + n], np.float32)
                valid &= np.isfinite(x)
                values.append(x)
                channel_metadata.append(dict(canonical_name=name, source_channel_name=_text(attrs['source_channel_name']),
                    source_channel_index=int(attrs['source_channel_index']), original_fs=original_rate,
                    target_fs=FS, resampling_method=method))
            starts, intervals = input_plan(duration, n, valid)
            require(len(starts) > 0, 'NO_ORIGINAL_VALID_80_SECOND_WINDOWS')
            moments = [robust95(values[i][valid]) if i != 1 else (0., 1.) for i in range(4)]
            normalization = dict(mean=[v[0] for v in moments], std=[v[1] for v in moments],
                                 method='original_record_robust95;SpO2_div100_clip')
            signal_path, signal_format = path, 'hdf5'
            directory = spec.get('existing_cache_dir')
            if directory:
                key = digest(['nsrr-binary-window-record-driven-v1', stamp, list(CHANNELS)])
                candidate = Path(directory) / ('signal_' + key + '.npy')
                if candidate.is_file():
                    cached = np.load(candidate, mmap_mode='r', allow_pickle=False)
                    require(cached.shape == (4, n) and cached.dtype == np.float32
                            and all(np.array_equal(cached[i], stored[i], equal_nan=True) for i in range(4)),
                            'EXISTING_TIMEBASE_CACHE_DOES_NOT_MATCH_HDF')
                    signal_path, signal_format = candidate.resolve(), 'memmap'
        verify_signature(stamp)
        observed = len(starts) * 10
        row = dict(schema=SCHEMA, status='READY_SIGNAL_ONLY', record_id=record, canonical_person_id=person,
            cohort=spec.get('cohort', 'new_patient'), role=spec.get('role', 'new_patient_inference'),
            source_hdf_signature=stamp, signal_path=str(signal_path), signal_format=signal_format,
            signal_signature=signature(signal_path), signal_seconds=n / FS, recording_seconds=duration,
            observation_offset=900, sampling_rate=32, channel_names=list(CHANNELS),
            channel_metadata=channel_metadata, normalization=normalization, input_starts=starts.tolist(),
            input_windows=len(starts), flow_override=spec.get('flow_override'),
            source_proof=dict(input_spec_sha256=digest(spec), clock_provenance=clock,
                HDF_labels_opened=False, stage_or_event_annotations_opened=False, signal_arrays_written=False,
                original_whole80s_QC=True, quality_mask_present=quality is not None,
                valid_signal_samples=int(valid.sum()), total_retained_samples=n,
                edf_conversion_receipt=conversion,
                registered_source_proof=spec.get('registered_source_proof'),
                flow_alias_ambiguous=flow_name.strip().upper() in {'AUX', 'NEWAIR', 'NEW AIR'},
                flow_sensor_identity='verified_thermal_overlay' if raw_overlay is not None else 'registered_HDF_channel_name_only_not_independently_verified',
                matched_existing_cache=signal_format == 'memmap'),
            coverage=dict(observed_seconds=observed, recording_seconds=duration,
                fraction=observed / duration, unobserved_seconds=duration - observed,
                coverage_filter_applied=False, sleep_time_imputed=False))
        row['input_row_sha256'] = digest(row)
        if output_path is not None: write(output_path, row, immutable=True)
        return row
    finally:
        for value in (raw_overlay, cached):
            if value is not None and getattr(value, '_mmap', None) is not None: value._mmap.close()


def verify_row(row):
    copied = dict(row); expected = copied.pop('input_row_sha256', None)
    require(row.get('schema') == SCHEMA and row.get('status') == 'READY_SIGNAL_ONLY'
            and expected == digest(copied), 'BOUND_LABEL_FREE_INPUT_ROW_REQUIRED')
    require(row.get('source_proof', {}).get('HDF_labels_opened') is False
            and row.get('source_proof', {}).get('stage_or_event_annotations_opened') is False,
            'LABEL_FREE_INPUT_PROVENANCE_REQUIRED')
    verify_signature(row['source_hdf_signature']); verify_signature(row['signal_signature'])
    require(Path(row['signal_path']).resolve() == Path(row['signal_signature']['path']).resolve(), 'SIGNAL_PATH_CHANGED')
    correction = row.get('flow_override')
    if correction is not None: verify_signature(correction['raw_signature'])
    conversion = row['source_proof'].get('edf_conversion_receipt')
    if conversion is not None:
        require(sha(conversion['path']) == conversion['sha256'], 'EDF_CONVERSION_RECEIPT_CHANGED')
    registered = row['source_proof'].get('registered_source_proof')
    if registered is not None:
        require(sha(registered['path']) == registered['sha256'], 'REGISTERED_FLOW_PROVENANCE_CHANGED')


class NewPatientDataset:
    """Read-only inference windows, with no training-role or label machinery."""
    def __init__(self, row):
        verify_row(row)
        self.row = json.loads(json.dumps(row)); self.input_starts = np.asarray(row['input_starts'], np.int64)
        require(self.input_starts.ndim == 1 and len(self.input_starts) > 0
                and np.all(self.input_starts >= 900) and np.all((self.input_starts - 900) % 10 == 0)
                and np.all(np.diff(self.input_starts) > 0)
                and np.all(self.input_starts + 80 <= row['recording_seconds'] - 900 + 1 / 32 + 1e-9),
                'ORDERED_ORIGINAL_INPUT_STARTS_REQUIRED')
        self.target_starts = self.input_starts + 40
        self.intervals = np.column_stack((self.target_starts, self.target_starts + 10))
        self.mean = np.asarray(row['normalization']['mean'], np.float64)[None, :, None]
        self.std = np.asarray(row['normalization']['std'], np.float64)[None, :, None]
        require(self.mean.shape == self.std.shape == (1, 4, 1) and np.isfinite(self.mean).all()
                and np.isfinite(self.std).all() and np.all(self.std > 0)
                and self.mean[0, 1, 0] == 0 and self.std[0, 1, 0] == 1, 'ORIGINAL_NORMALIZATION_REQUIRED')
        self.resource = self.overlay = None; self.pid = None

    def __len__(self): return len(self.input_starts)

    def _open(self):
        if self.pid != os.getpid(): self.close(); self.pid = os.getpid()
        if self.resource is not None: return
        verify_row(self.row)
        if self.row['signal_format'] == 'hdf5': self.resource = h5py.File(self.row['signal_path'], 'r')
        elif self.row['signal_format'] == 'memmap': self.resource = np.load(self.row['signal_path'], mmap_mode='r', allow_pickle=False)
        else: raise ValueError('UNKNOWN_SIGNAL_FORMAT')
        correction = self.row.get('flow_override')
        if correction: self.overlay = np.load(correction['raw_path'], mmap_mode='r', allow_pickle=False)

    def numpy_batch(self, indices):
        index = np.asarray(indices, np.int64)
        require(index.ndim == 1 and np.all(index >= 0) and np.all(index < len(self)), 'WINDOW_INDEX_OUT_OF_RANGE')
        if not len(index): return np.empty((0, 4, 2560), np.float32)
        self._open(); absolute = self.input_starts[index]; lefts = (absolute - 900) * 32
        raw = np.empty((len(index), 4, 2560), np.float32)
        if isinstance(self.resource, h5py.File):
            # One bounded contiguous HDF read per channel for sequential batches;
            # avoid repeatedly decompressing the same overlapping 80s windows.
            order = np.argsort(lefts, kind='stable'); groups = []; group = []
            for destination in order:
                if group and (lefts[destination] - lefts[group[-1]] > 2560 or lefts[destination] - lefts[group[0]] > 32 * 3600):
                    groups.append(group); group = []
                group.append(int(destination))
            if group: groups.append(group)
            for group in groups:
                begin, end = int(lefts[group[0]]), int(lefts[group[-1]]) + 2560
                span = np.stack([self.resource[name + '/signal_samples'][begin:end] for name in CHANNELS]).astype(np.float32)
                for destination in group:
                    offset = int(lefts[destination]) - begin
                    raw[destination] = span[:, offset:offset + 2560]
        else:
            for i, left in enumerate(lefts): raw[i] = self.resource[:, left:left + 2560]
        if self.overlay is not None:
            for i, start in enumerate(absolute): raw[i, 0] = self.overlay[1, start * 32:start * 32 + 2560]
        output = ((raw.astype(np.float64) - self.mean) / self.std).astype(np.float32)
        output[:, 1] = np.clip(output[:, 1] / np.float32(100), 0, 1)
        require(np.isfinite(output).all(), 'NONFINITE_INFERENCE_WINDOW')
        return output

    def __getitem__(self, index): return self.__getitems__([index])[0]

    def __getitems__(self, indices):
        import torch
        return [torch.from_numpy(value) for value in self.numpy_batch(indices)]

    def close(self):
        for value in (self.resource, self.overlay):
            if isinstance(value, h5py.File): value.close()
            elif value is not None and getattr(value, '_mmap', None) is not None: value._mmap.close()
        self.resource = self.overlay = None

    def __getstate__(self):
        state = dict(self.__dict__); state.update(resource=None, overlay=None, pid=None); return state
