"""Read LIG respiration values; no sample rate or continuous SpO2 is invented."""
import csv
from pathlib import Path
import numpy as np

def read_lig_signal(folder,filename):
    root=Path(folder);p=root/filename
    if p.parent!=root or not filename.startswith('signal_') or p.suffix!='.csv':raise ValueError('Expected original signal CSV filename')
    values=np.loadtxt(p,delimiter=',',ndmin=2)
    if values.shape[1]!=1:raise ValueError('Expected exactly one original numerical column')
    with (root/'SpO2_reference.csv').open(encoding='utf8',newline='') as f:rows=[r for r in csv.DictReader(f) if r['Filename']==filename]
    if len(rows)!=1:raise ValueError('Missing or ambiguous scalar SpO2 reference')
    conflict=filename in ('signal_25.csv','signal_50.csv')
    return {'values':values[:,0],'sample_index':np.arange(len(values)),'sampling_hz':None,'time_seconds':None,'reference_spo2_scalar_percent':float(rows[0]['SpO2 value']),'reference_spo2_timeseries':None,'scalar_label_conflict_hold':conflict,'scalar_label_status':'HOLD_DUPLICATE_WAVEFORM_DIFFERENT_REFERENCE' if conflict else 'PUBLISHED_SCALAR_NOT_INDEPENDENTLY_VALIDATED','participant_id':None,'apnea_event_truth':None,'timebase_training_ready':False}
