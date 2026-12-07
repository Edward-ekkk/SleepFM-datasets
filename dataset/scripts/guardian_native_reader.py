"""Preserve each GUARDIAN file's own sample rate and measured thermal respiratory trace."""
import csv,io,re
from pathlib import Path
import numpy as np
from scipy.io import loadmat

SIGNALS=('ecg_lead2','ecg_lead3','pcg_audio','radar_I','radar_Q','respiration')

def read_guardian_bytes(body,filename):
    d=loadmat(io.BytesIO(body),simplify_cells=True);fs=float(d['Fs'])
    if not np.isfinite(fs) or fs<=0:raise ValueError('Invalid source sampling rate')
    signals={k:np.asarray(d[k],dtype=float) for k in SIGNALS}
    if any(v.ndim!=1 or not len(v) for v in signals.values()):raise ValueError('Unexpected native array shape')
    if len({v.size for k,v in signals.items() if k!='pcg_audio'})!=1:raise ValueError('Core synchronously recorded arrays have unequal lengths')
    n=signals['respiration'].size
    info=[str(x) for x in np.asarray(d['measurement_info']).ravel()]
    expected=re.fullmatch(r'DATASET_(\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2})_(Person \d+)\.mat',Path(filename).name)
    if not expected or info!=list(expected.groups()):raise ValueError('Filename and original measurement_info disagree')
    return {'signals':signals,'sampling_hz':fs,'samples':n,'relative_seconds':np.arange(n)/fs,
            'nominal_duration_seconds':n/fs,'measurement_info':info,'date_timezone_established':False,
            'channel_sample_counts':{k:len(v) for k,v in signals.items()},
            'pcg_alignment_requires_review':len(signals['pcg_audio'])!=n,
            'pcg_relative_seconds':np.arange(len(signals['pcg_audio']))/fs,
            'different_length_channels_not_trimmed_or_padded':True,
            'independent_sample_clock_available':False,'respiration_sensor':'Passive temperature-based airflow sensor at nose, per source paper',
            'respiration_physical_units_and_flow_calibration_verified':False,'author_processed_and_cropped_release':True,
            'reader_resampling_performed':False,'clinical_event_labels':None,'timebase_training_ready':False}

def read_guardian(path):return read_guardian_bytes(Path(path).read_bytes(),Path(path).name)

def read_guardian_ecg_peaks(body):
    rows=list(csv.reader(io.StringIO(body.decode('utf8')),delimiter=';'))
    if len(rows[0])!=2 or not re.fullmatch(r'm[12]a[123]',rows[0][0]) or not re.fullmatch(r't[123]',rows[0][1]) or any(len(r)!=2 for r in rows[1:]):raise ValueError('Unexpected original ECG label layout')
    values=np.asarray([[float(x) if x else np.nan for x in r] for r in rows[1:]],dtype=float)
    return {'source_sample_positions':values,'source_column_headers':rows[0],'labels_are_R_peak_and_T_wave_end':True,
            'index_base_independently_verified':False,'respiratory_events':None}
