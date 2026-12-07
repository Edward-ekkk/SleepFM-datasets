"""Preserve Stillness device values, UTC timestamps, clock reversals and rails."""
import csv
from pathlib import Path
import numpy as np


def _utc_ns(text):
    text = text.strip()
    if text.endswith('+00:00'): text = text[:-6]
    elif text.endswith('Z'): text = text[:-1]
    else: raise ValueError('Explicit UTC timestamp required; do not guess a timezone')
    return np.datetime64(text, 'ns').astype('int64')


def read_stillness_respiration(path):
    path = Path(path)
    with path.open(encoding='utf-8-sig', newline='') as handle:
        reader = csv.reader(handle, skipinitialspace=True)
        if [x.strip() for x in next(reader)] != ['DateTime', 'Breathing']:
            raise ValueError('Unexpected native respiration columns')
        rows = list(reader)
    if not rows or any(len(row)!=2 for row in rows):
        raise ValueError('Empty or malformed native rows')
    timestamps = np.fromiter((_utc_ns(row[0]) for row in rows), dtype=np.int64)
    values = np.fromiter((int(row[1]) for row in rows), dtype=np.int32)
    return {'timestamp_ns_utc': timestamps, 'values': values,
            'relative_seconds': (timestamps-timestamps[0])/1e9,
            'nominal_sampling_hz': 25.6, 'units': '10-bit arbitrary device units',
            'timebase_training_ready': False, 'clinical_event_labels': None,
            'raw_values_reordered_or_interpolated': False,
            'nonmonotonic_clock_requires_review': bool(np.any(np.diff(timestamps)<=0))}


def read_stillness_summary(path):
    with Path(path).open(encoding='utf-8-sig', newline='') as handle:
        reader = csv.DictReader(handle)
        expected = ['DateTime','SENSOR ID','HR(BPM)','HRC(%)','BELT OFF','LEAD OFF',
                    'MOTION','BODY POSITION','BATTERY(mV)','TEMPERATURE']
        if reader.fieldnames != expected: raise ValueError('Unexpected native summary columns')
        rows = list(reader)
    return {'timestamp_ns_utc': np.fromiter((_utc_ns(r['DateTime']) for r in rows), dtype=np.int64),
            'rows': rows, 'quality_flags_are_device_flags_not_apnea_events': True,
            'summary_flags_propagated_to_waveform': False}
