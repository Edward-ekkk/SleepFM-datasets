"""Read AGH belt/camera exports on their own clocks; no automatic cross-device shift."""
from pathlib import Path
import csv
import io
import numpy as np

SCHEMAS={
    'belt':['Time_s','Resistance_kOhm','Filtered','RespiratoryRate_bpm'],
    'rgb':['TimeUnix_s','Elapsed_s','OpticalFlow','OpticalFlow_sd','RespiratoryRate_bpm','IsApnea'],
    'tof':['TimeUnix_s','Elapsed_s','Distance_mm','DistanceFiltered','RespiratoryRate_bpm','IsApnea'],
}


def read_signal(path):
    text=Path(path).read_text('utf-8-sig');header=next(csv.reader(io.StringIO(text)))
    kinds=[k for k,v in SCHEMAS.items() if v==header]
    if len(kinds)!=1:raise ValueError('Unknown source schema; do not guess channel names')
    matrix=np.genfromtxt(io.StringIO(text),delimiter=',',skip_header=1,ndmin=2)
    if matrix.shape[1]!=len(header):raise ValueError('CSV width mismatch')
    cols={name:matrix[:,i] for i,name in enumerate(header)};kind=kinds[0]
    return {'kind':kind,'columns':cols,'source_matrix':matrix,
            'native_time_seconds':cols['Time_s'] if kind=='belt' else cols['TimeUnix_s'],
            'source_relative_time_seconds':cols['Time_s'] if kind=='belt' else cols['Elapsed_s'],
            'raw_belt_resistance_kohm':cols.get('Resistance_kOhm'),
            'raw_tof_distance_mm':cols.get('Distance_mm'),
            'derived_optical_motion':cols.get('OpticalFlow'),
            'device_algorithm_apnea_flag':cols.get('IsApnea'),
            'manual_sleep_event_labels':None,
            'cross_device_alignment_verified':False,
            'clock_note':'Belt relative axis and camera clocks preserved separately; session_start metadata has no explicit timezone.'}


def read_protocol(path,participant_id,modality):
    with Path(path).open(encoding='utf-8-sig',newline='') as f:
        found=[row for row in csv.DictReader(f) if row['participant_id']==participant_id and row['modality']==modality]
    if len(found)!=1:raise ValueError('Expected one derived protocol row')
    return {'source_row':found[0],'label_type':'Derived protocol phases on belt clock; not manual clinical apnea',
            'clinical_event_labels':None}
