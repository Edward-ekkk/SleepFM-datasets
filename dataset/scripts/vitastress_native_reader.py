"""Read original VitaStress CSVs without inventing respiratory labels or time shifts."""
import csv
from datetime import datetime, timezone
from pathlib import Path
import numpy as np


def read_vitastress_csv(path):
    with Path(path).open(encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        names = reader.fieldnames
        rows = list(reader)
    clock = 'timestamp' if 'timestamp' in names else 'date'
    epoch = datetime(1970, 1, 1, tzinfo=timezone.utc)
    ticks = []
    for row in rows:
        dt = datetime.fromisoformat(row[clock])
        if dt.tzinfo is None:
            raise ValueError('Source time lacks timezone; do not infer it.')
        delta = dt - epoch
        ticks.append((delta.days * 86400 + delta.seconds) * 1000000 + delta.microseconds)
    return {'columns': names, 'source_rows': rows,
            'published_utc_microseconds': np.asarray(ticks, dtype=np.int64),
            'time_is_published_not_verified_acquisition_date': True,
            'clinical_respiratory_event_labels': None,
            'model_four_channels': False}
