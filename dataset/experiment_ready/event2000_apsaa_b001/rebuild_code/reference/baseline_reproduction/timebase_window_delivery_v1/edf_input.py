"""Optional label-free EDF -> original TimeBase signal HDF adapter.

Signal algebra is copied from the audited original converter, SHA256
b903aaeaf577f19664df8548a1a8d375f8c13bbddd0cd7744c87fa49ed6a1423.
No XML or EDF annotations are read. Channel mapping and thermal-flow identity
are explicitly supplied by the caller; aliases are never guessed. The output
contains no target labels and is consumed by inputs.prepare_record unchanged.
"""
from __future__ import annotations

from fractions import Fraction
import json
import math
import os
from pathlib import Path
import shutil
import uuid

import h5py
import numpy as np
from scipy import signal
import scipy

from . import inputs


SCHEMA = 'original_TimeBase_label_free_EDF_conversion_v1'
ORIGINAL_CONVERTER_SHA256 = 'b903aaeaf577f19664df8548a1a8d375f8c13bbddd0cd7744c87fa49ed6a1423'
FS, TRIM_SECONDS = 32, 900
CHANNELS = ('Flow', 'SpO2', 'Thor', 'Abdo')


def resample_signal(signal_data, original_freq, target_freq=FS, method='polyphase'):
    """Numerically identical to the pinned original converter's function."""
    signal_array = np.asarray(signal_data)
    original_freq, target_freq = float(original_freq), float(target_freq)
    if original_freq <= 0 or target_freq <= 0:
        raise ValueError('Sampling frequencies must be positive')
    if np.isclose(original_freq, target_freq):
        return signal_array
    target_length = int(round(len(signal_array) * target_freq / original_freq))
    if target_length <= 0:
        return np.asarray([], dtype=np.float32)
    if method == 'zero_order_hold':
        source_indices = np.floor(np.arange(target_length, dtype=np.float64) * original_freq / target_freq).astype(np.int64)
        source_indices = np.clip(source_indices, 0, len(signal_array) - 1)
        return signal_array[source_indices].astype(np.float32, copy=False)
    if method != 'polyphase':
        raise ValueError('Unsupported resampling method: ' + str(method))
    ratio = Fraction(target_freq / original_freq).limit_denominator(10000)
    resampled = signal.resample_poly(signal_array, up=ratio.numerator, down=ratio.denominator)
    return resampled.astype(np.float32, copy=False)


def _spec_identity(spec, path):
    record = spec.get('record_id')
    person = spec.get('canonical_person_id')
    inputs.require(isinstance(record, str) and record not in ('', '.', '..')
        and all(c.isalnum() or c in '-_.' for c in record)
        and isinstance(person, str) and person, 'SAFE_RECORD_AND_PERSON_REQUIRED')
    inputs.require(spec.get('kind', 'edf') == 'edf', 'EDF_INPUT_KIND_REQUIRED')
    if 'input_format' in spec:
        inputs.require(spec['input_format'] == 'edf', 'EDF_INPUT_FORMAT_REQUIRED')
    mapping = spec.get('channel_map')
    inputs.require(isinstance(mapping, dict) and set(mapping) == set(CHANNELS), 'EXPLICIT_FOUR_CHANNEL_MAP_REQUIRED')
    indices = []
    for name in CHANNELS:
        item = mapping[name]
        inputs.require(isinstance(item, dict), 'EXPLICIT_CHANNEL_SPEC_REQUIRED:' + name)
        index = item.get('source_index')
        inputs.require(isinstance(index, int) and not isinstance(index, bool) and index >= 0
            and isinstance(item.get('source_name'), str) and bool(item['source_name']),
            'EXPLICIT_CHANNEL_INDEX_AND_NAME_REQUIRED:' + name)
        indices.append(index)
    inputs.require(len(set(indices)) == 4, 'DUPLICATE_SOURCE_CHANNEL_ASSIGNMENT')
    inputs.require(mapping['Flow'].get('sensor_type') == 'thermal_oronasal', 'EXPLICIT_THERMAL_ORONASAL_FLOW_REQUIRED')
    inputs.require(mapping['Flow']['source_name'].strip().upper() not in {'AUX', 'NEWAIR', 'NEW AIR'},
                   'AMBIGUOUS_FLOW_ALIAS_NOT_SUPPORTED')
    inputs.require(mapping['SpO2'].get('units') == 'percent', 'EXPLICIT_PERCENT_SPO2_REQUIRED')
    stamp = inputs.signature(path)
    content = inputs.sha(path)
    if spec.get('edf_sha256') is not None:
        inputs.require(spec['edf_sha256'] == content, 'EDF_EXPECTED_CONTENT_CHANGED')
    with path.open('rb') as stream:
        header = stream.read(256)
    inputs.require(len(header) == 256 and header[:8].strip() == b'0', 'ONLY_STANDARD_EDF_OR_EDF_PLUS_SUPPORTED')
    reserved = header[192:236].strip()
    inputs.require(not reserved.startswith(b'EDF+D'), 'DISCONTINUOUS_EDF_NOT_SUPPORTED')
    inputs.require(not reserved.startswith(b'EDF+') or reserved.startswith(b'EDF+C'), 'UNKNOWN_EDF_PLUS_TIME_AXIS')
    return dict(schema=SCHEMA, input_spec_sha256=inputs.digest(spec), source_edf_signature=stamp,
        source_edf_sha256=content, channel_map=mapping, converter_sha256=inputs.sha(__file__),
        original_converter_sha256=ORIGINAL_CONVERTER_SHA256, target_fs=FS, trim_seconds=TRIM_SECONDS,
        annotations_mode='DO_NOT_READ_ANNOTATIONS', no_new_signal_QC=True)


def _returned_spec(receipt, path):
    value = dict(receipt['hdf_spec'])
    value['edf_conversion_receipt'] = dict(path=str(path), sha256=inputs.sha(path))
    return value


def _existing(identity, destination, receipt_path):
    if not destination.exists() and not receipt_path.exists():
        return None
    inputs.require(destination.is_file() and receipt_path.is_file(), 'PARTIAL_EDF_CONVERSION_REQUIRES_REVIEW_NO_OVERWRITE')
    receipt = inputs.read(receipt_path)
    inputs.require(receipt.get('status') == 'CONVERTED_SIGNAL_ONLY' and receipt.get('identity') == identity
        and receipt.get('output_hdf_sha256') == inputs.sha(destination)
        and Path(receipt['hdf_spec']['hdf_path']).resolve() == destination,
        'EXISTING_EDF_CONVERSION_BINDING_CHANGED_NO_OVERWRITE')
    inputs.verify_signature(receipt['hdf_spec']['original_hdf_signature'])
    return _returned_spec(receipt, receipt_path)


def prepare_edf(spec, output_dir):
    """Write a new signal-only HDF and return an inputs.prepare_record spec.

    Required: kind='edf', edf_path, record_id, canonical_person_id, channel_map.
    Each channel needs source_index and exact source_name. Flow additionally
    needs sensor_type='thermal_oronasal', SpO2 needs units='percent' and a percent
    EDF physical dimension. No unit conversion, new filter or QC is introduced.
    The actual EDF header duration is retained. Alignment more than one 32-Hz
    sample away from it is rejected rather than silently changing the clock.
    Existing output is reused only with an identical immutable receipt/content.
    """
    inputs.require(isinstance(spec, dict), 'EDF_SPEC_REQUIRED')
    try:
        import pyedflib
    except ImportError as error:
        raise RuntimeError('EDF_INPUT_REQUIRES_PYEDFLIB_INSTALLATION_NO_AUTOMATIC_DEPENDENCY_CHANGE') from error
    path = Path(spec['edf_path']).resolve()
    identity = _spec_identity(spec, path)
    folder = Path(output_dir).resolve()
    folder.mkdir(parents=True, exist_ok=True)
    record = spec['record_id']
    destination = (folder / (record + '.signals.h5')).resolve()
    receipt_path = (folder / (record + '.EDF_CONVERSION.json')).resolve()
    inputs.require(destination.parent == folder and receipt_path.parent == folder
                   and path not in (destination, receipt_path), 'CONVERSION_OUTPUT_PATH_ESCAPE')
    lock = folder / (record + '.EDF_CONVERSION.lock')
    try:
        descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError as error:
        raise ValueError('EDF_CONVERSION_ALREADY_ACTIVE_OR_REQUIRES_REVIEW') from error
    os.close(descriptor)
    temporary = folder / (record + '.' + uuid.uuid4().hex + '.pending.h5')
    try:
        existing = _existing(identity, destination, receipt_path)
        if existing is not None:
            return existing
        reader = pyedflib.EdfReader(str(path), annotations_mode=pyedflib.DO_NOT_READ_ANNOTATIONS)
        channels = {}
        try:
            names = [str(name) for name in reader.getSignalLabels()]
            nominal_duration = float(reader.getFileDuration())
            inputs.require(math.isfinite(nominal_duration) and nominal_duration > 1800,
                           'EDF_DURATION_INSUFFICIENT_FOR_ORIGINAL_TRIM')
            if spec.get('recording_seconds') is not None:
                inputs.require(abs(float(spec['recording_seconds']) - nominal_duration) <= 1e-8,
                               'DECLARED_EDF_DURATION_DIFFERS_FROM_HEADER')
            for name in CHANNELS:
                item = spec['channel_map'][name]
                index = item['source_index']
                inputs.require(index < len(names) and names[index] == item['source_name'],
                               'EDF_CHANNEL_INDEX_NAME_MISMATCH:' + name)
                rate = float(reader.getSampleFrequency(index))
                inputs.require(math.isfinite(rate) and rate > 0, 'EDF_FINITE_POSITIVE_CHANNEL_RATE_REQUIRED')
                units = str(reader.getPhysicalDimension(index)).strip()
                if name == 'SpO2':
                    inputs.require(units.casefold() in {'%', 'percent', 'percentage', 'pct'}, 'EDF_SPO2_PERCENT_DIMENSION_REQUIRED')
                data = reader.readSignal(index)
                method = 'zero_order_hold' if name == 'SpO2' else 'polyphase'
                values = np.asarray(resample_signal(data, rate, FS, method), np.float32)
                inputs.require(values.ndim == 1 and len(values) > 0, 'NONEMPTY_ONE_DIMENSIONAL_EDF_SIGNAL_REQUIRED')
                channels[name] = dict(signal_samples=values, source_channel_name=names[index],
                    source_channel_index=index, original_fs=rate, target_fs=FS,
                    resampling_method='none' if np.isclose(rate, FS) else method,
                    physical_dimension=units, source_samples=len(data), resampled_samples=len(values))
        finally:
            reader.close()
        common = min(len(channels[name]['signal_samples']) for name in CHANNELS)
        inputs.require(common > 2 * TRIM_SECONDS * FS, 'INSUFFICIENT_COMMON_CHANNEL_DURATION')
        aligned_duration = common / FS
        inputs.require(abs(aligned_duration - nominal_duration) <= 1 / FS + 1e-9,
                       'EDF_COMMON_CHANNEL_CLOCK_DIFFERS_FROM_HEADER')
        start, end = TRIM_SECONDS * FS, common - TRIM_SECONDS * FS
        for channel in channels.values():
            channel['signal_samples'] = channel['signal_samples'][start:end]
        inputs.verify_signature(identity['source_edf_signature'])
        inputs.require(inputs.sha(path) == identity['source_edf_sha256'], 'EDF_CHANGED_DURING_CONVERSION')
        with h5py.File(temporary, 'x') as hdf:
            info = hdf.create_group('info')
            info.attrs.update(subject_id=record, target_fs=FS, trim_seconds=TRIM_SECONDS,
                canonical_channels_json=json.dumps(list(CHANNELS)), num_selected_channels=4,
                total_duration_sec=(end - start) / FS, nominal_edf_duration_seconds=nominal_duration,
                aligned_edf_duration_seconds=aligned_duration, signal_only=True,
                source_edf_sha256=identity['source_edf_sha256'], original_converter_sha256=ORIGINAL_CONVERTER_SHA256)
            for name, item in channels.items():
                group = hdf.create_group(name)
                group.create_dataset('signal_samples', data=item['signal_samples'], dtype=np.float32,
                                     compression='gzip', compression_opts=4)
                for key in ('source_channel_name', 'source_channel_index', 'original_fs', 'target_fs',
                            'resampling_method', 'physical_dimension'):
                    group.attrs[key] = item[key]
                group.attrs['num_samples'] = end - start
        # Exclusive creation cannot overwrite another output. A crash leaves a
        # partial HDF without its receipt, which is rejected on every retry.
        # This works on restricted Windows hosts that disallow hard links.
        with destination.open('xb') as target, temporary.open('rb') as source:
            shutil.copyfileobj(source, target, 8 * 1024**2)
            target.flush()
            os.fsync(target.fileno())
        temporary.unlink()
        hdf_spec = dict(record_id=record, canonical_person_id=spec['canonical_person_id'],
            input_format='original_timebase_hdf', hdf_path=str(destination), recording_seconds=nominal_duration,
            original_hdf_signature=inputs.signature(destination), cohort=spec.get('cohort', 'new_patient'),
            role=spec.get('role', 'new_patient_inference'))
        receipt = dict(schema=SCHEMA, status='CONVERTED_SIGNAL_ONLY', identity=identity,
            hdf_spec=hdf_spec, output_hdf_sha256=inputs.sha(destination),
            nominal_edf_duration_seconds=nominal_duration, aligned_channel_duration_seconds=aligned_duration,
            common_resampled_samples=common, retained_samples=end - start,
            channel_metadata={name: {key: value for key, value in item.items() if key != 'signal_samples'}
                              for name, item in channels.items()},
            annotation_files_opened=False, EDF_annotations_read=False, target_labels_written=False,
            signal_quality='no additional mask or filtering; downstream finite-four-channel whole80s rule',
            flow_sensor_identity='caller_declared_thermal_oronasal; not inferred from signal',
            dependencies=dict(numpy=np.__version__, scipy=scipy.__version__, pyedflib=pyedflib.__version__))
        inputs.write(receipt_path, receipt, immutable=True)
        return _returned_spec(receipt, receipt_path)
    finally:
        if temporary.exists():
            temporary.unlink()
        lock.unlink()
