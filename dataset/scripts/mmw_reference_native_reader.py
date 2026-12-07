"""Read the paired radar/Mindray export at native source clocks and amplitudes."""
from pathlib import Path
import numpy as np
from scipy.io import loadmat


def read_mmw_reference_pair(radar_path, reference_path):
    radar_path, reference_path = Path(radar_path), Path(reference_path)
    if reference_path.stem != radar_path.stem + '_Mindray':
        raise ValueError('Pair filenames must identify the same subject and condition')
    radar = loadmat(radar_path, simplify_cells=True)
    ref = loadmat(reference_path, simplify_cells=True)
    info = [str(x) for x in np.ravel(radar['MeasurementInfo'])]
    if radar_path.stem != info[0] + '_' + info[2]:
        raise ValueError('Filename and original MeasurementInfo do not agree')
    t = np.ravel(radar['Radar']['t_frame'])
    v = np.ravel(radar['VitalSig'])
    if t.size != v.size:
        raise ValueError('Radar timestamps and VitalSig lengths differ')
    fs = float(radar['Radar']['fs'])
    period = float(radar['T_frame'])
    if fs <= 0 or not np.isclose(fs * period, 1.0):
        raise ValueError('Inconsistent radar sampling metadata')
    signals = {'radar_chest_displacement': {
        'values': v, 'time_seconds': t, 'sampling_hz': fs,
        'time_basis': 'stored Radar.t_frame', 'declared_unit': 'mm',
        'source_is_processed_displacement_not_raw_radar_ADC': True}}
    for name, rate, unit in [('ecg_lead2', 'Fs_ecg', 'mV'),
                             ('ecg_lead3', 'Fs_ecg', 'mV'),
                             ('ecg_leadv1', 'Fs_ecg', 'mV'),
                             ('respiration', 'Fs_resp', 'unitless'),
                             ('pleth', 'Fs_pleth', '%')]:
        values = np.ravel(ref[name])
        sample_rate = float(ref[rate])
        if not np.isfinite(sample_rate) or sample_rate <= 0:
            raise ValueError('Invalid source sampling rate')
        signals[name] = {
            'values': values, 'time_seconds': np.arange(1, values.size + 1) / sample_rate,
            'sampling_hz': sample_rate, 'declared_unit': unit,
            'time_basis': 'nominal 1/fs .. N/fs, matching author PlotVS.m; no stored per-sample reference timestamps',
            'physical_calibration_verified': False}
    return {'measurement_info': info, 'signals': signals,
            'monitor_numerics': {k: ref[k] for k in ('HR', 'RR', 'BPD', 'BPM', 'BPS')},
            'BPM_meaning': 'mean blood pressure, not heart rate',
            'numeric_time_axis': None, 'pleth_is_not_SpO2': True,
            'clinical_respiratory_events': None,
            'cross_device_time_offset_verified': False,
            'scaling_filtering_resampling_applied': False}
