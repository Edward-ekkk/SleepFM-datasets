"""Read stored respiratory force and questionnaire rows without assuming UTC or labels."""
import csv
import datetime
import io
import zipfile
import numpy as np


def read_llamac_respiration(archive, member):
    with zipfile.ZipFile(archive) as z:
        raw = z.read(member)
    table = csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))
    if table.fieldnames != ['Time', 'Force (N)']:
        raise ValueError('Unexpected source columns; do not guess time/value mapping')
    rows = list(table)
    dates = [datetime.datetime.fromisoformat(r['Time']) for r in rows]
    if any(d.tzinfo is not None for d in dates):
        raise ValueError('Timezone-bearing export needs an explicit clock review')
    times = np.asarray(dates, dtype='datetime64[us]')
    values = np.asarray([float(r['Force (N)']) for r in rows])
    return {'member': member, 'local_timestamps': times, 'values': values,
            'relative_seconds': (times - times[0]).astype('timedelta64[us]').astype(np.int64) / 1e6 if times.size else np.array([]),
            'declared_unit': 'N', 'clock_basis': 'stored local datetime without declared timezone',
            'sampling_hz': None, 'nominal_uniform_grid_imposed': False,
            'clinical_respiratory_events': None, 'physical_calibration_verified': False}


def read_llamac_questionnaire(archive, member='answer.csv'):
    with zipfile.ZipFile(archive) as z:
        raw = z.read(member)
    return list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))))
