"""Read CASE native voltages and independent joystick clocks, without interpolation."""
from pathlib import Path
import re
import numpy as np

PHYSIOLOGY_COLUMNS=('daqtime','ecg','bvp','gsr','rsp','skt','emg_zygo','emg_coru','emg_trap')


def read_case_physiology(path):
    if not re.fullmatch(r'sub\d+_DAQ\.txt',Path(path).name):raise ValueError('Expected original CASE DAQ filename')
    data=np.loadtxt(path,ndmin=2)
    if data.shape[1]!=9 or not len(data):raise ValueError('Unexpected raw physiological layout')
    t=data[:,0]
    if not np.isfinite(t).all():raise ValueError('Nonfinite source clock; review before use')
    return {'table':data,'columns':PHYSIOLOGY_COLUMNS,'time_seconds':t,
            'signals':{name:data[:,i] for i,name in enumerate(PHYSIOLOGY_COLUMNS) if i},
            'physical_signal_units':'volts','nominal_sampling_hz':1000,
            'clock_description':'Source LabVIEW experiment clock; not an assumed Unix timestamp',
            'nonmonotonic_clock_requires_review':bool(np.any(np.diff(t)<=0)),
            'interpolated_or_filtered_by_this_reader':False,'clinical_event_labels':None,'timebase_training_ready':False}


def read_case_joystick(path):
    if not re.fullmatch(r'sub\d+_joystick\.txt',Path(path).name):raise ValueError('Expected original CASE joystick filename')
    data=np.loadtxt(path,ndmin=2)
    if data.shape[1]!=3 or not len(data):raise ValueError('Unexpected raw joystick layout')
    if not np.isfinite(data[:,0]).all():raise ValueError('Nonfinite annotation clock')
    return {'table':data,'time_seconds':data[:,0],'valence_raw':data[:,1],'arousal_raw':data[:,2],
            'nominal_sampling_hz':20,'are_clinical_respiration_events':False,
            'same_experiment_clock_by_author_definition':True,'resampling_performed':False}
