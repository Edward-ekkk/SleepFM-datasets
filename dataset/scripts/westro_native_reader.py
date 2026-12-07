"""Read a continuous EDF's actual four native signals, with no invented labels.

This reader does not return identifying EDF patient/recording header fields.
It rejects discontinuous EDF+D because uniform timestamps would be incorrect.
"""
from pathlib import Path
import numpy as np


def read_westro_native(path):
    path = Path(path)
    with path.open('rb') as f:
        fixed = f.read(256)
        if fixed[:8].strip() != b'0':
            raise ValueError('Expected EDF version 0')
        ns = int(fixed[252:256]); header_bytes = int(fixed[184:192])
        records = int(fixed[236:244]); seconds = float(fixed[244:252])
        reserved = fixed[192:236].decode('ascii').strip()
        if 'EDF+D' in reserved or records <= 0 or seconds <= 0 or header_bytes != 256 * (ns + 1):
            raise ValueError('Unsupported discontinuous/unknown-length EDF; independent timeline audit required')
        raw_header = f.read(256 * ns)
    at = 0; columns = {}
    for name, width, converter in [('label', 16, str), ('transducer', 80, str), ('unit', 8, str),
                                    ('physical_min', 8, float), ('physical_max', 8, float),
                                    ('digital_min', 8, int), ('digital_max', 8, int),
                                    ('prefilter', 80, str), ('samples_per_record', 8, int), ('reserved', 32, str)]:
        columns[name] = [converter(raw_header[at + i * width:at + (i + 1) * width].decode('ascii').strip()) for i in range(ns)]
        at += ns * width
    lengths = columns['samples_per_record']; record_samples = sum(lengths)
    if any(n <= 0 for n in lengths) or path.stat().st_size != header_bytes + 2 * records * record_samples:
        raise ValueError('EDF byte length does not match complete data records')
    body = np.memmap(path, dtype='<i2', mode='r', offset=header_bytes, shape=(records, record_samples))
    offsets = np.cumsum([0] + lengths)
    signals = {}
    for label in ('Nasal Pressure', 'SpO2', 'Thorax', 'Abdomen'):
        if columns['label'].count(label) != 1:
            raise ValueError('Required native channel missing or ambiguous: ' + label)
        i = columns['label'].index(label)
        meta = {k: v[i] for k, v in columns.items()}
        dm, dx, pm, px = [meta[k] for k in ('digital_min', 'digital_max', 'physical_min', 'physical_max')]
        if dx <= dm or px == pm or not np.isfinite([pm, px]).all():
            raise ValueError('Invalid EDF calibration')
        digital = np.array(body[:, offsets[i]:offsets[i + 1]], dtype='<i2').reshape(-1)
        scale = (px - pm) / (dx - dm)
        physical = (digital.astype(float) - dm) * scale + pm
        fs = lengths[i] / seconds
        signals[label] = {'digital': digital, 'values': physical, 'sampling_hz': fs, 'source_header': meta,
                          'time_seconds': np.arange(digital.size) / fs,
                          'time_basis': 'continuous EDF record clock, relative zero at first sample; no wall-clock alignment attempted'}
    del body
    return {'signals': signals, 'duration_seconds': records * seconds, 'data_records': records,
            'data_record_seconds': seconds, 'all_signal_labels': columns['label'], 'edf_reserved': reserved,
            'annotation_channel_present': any('annotations' in s.lower() for s in columns['label']),
            'clinical_respiratory_events': None, 'sleep_stages': None,
            'resampling_filtering_or_clipping_applied': False}
