"""Read released GUARDIAN phase 1 arrays without changing their clocks or values."""
import io
import re
from pathlib import Path
import numpy as np
from scipy.io import loadmat

SIGNAL_RATES = {
    'radar_i': 'fs_radar', 'radar_q': 'fs_radar',
    'tfm_ecg1': 'fs_ecg', 'tfm_ecg2': 'fs_ecg',
    'tfm_bp': 'fs_bp', 'tfm_icg': 'fs_icg',
    'tfm_intervention': 'fs_intervention', 'tfm_z0': 'fs_z0',
}
SOURCE_UNITS = {'radar_i': 'mV', 'radar_q': 'mV', 'tfm_ecg1': 'mV',
                'tfm_ecg2': 'mV', 'tfm_bp': 'mmHg', 'tfm_icg': 'ohm/s',
                'tfm_intervention': 'V', 'tfm_z0': 'ohm'}


def read_clinical_radar_bytes(body, filename):
    d = loadmat(io.BytesIO(body), simplify_cells=True)
    info = [str(x) for x in np.asarray(d['measurement_info']).ravel()]
    name = re.fullmatch(r'(GDN\d{4})_\d+_(\w+)\.mat', Path(filename).name)
    if not name or len(info) != 3 or info[1:] != [name[2], name[1]]:
        raise ValueError('Filename and measurement_info disagree')
    channels = {}
    for key, rate_key in SIGNAL_RATES.items():
        values = np.asarray(d[key], dtype=np.float64)
        rate = float(d[rate_key])
        if values.ndim != 1 or not values.size or not np.isfinite(rate) or rate <= 0:
            raise ValueError(f'Invalid native shape or sample rate: {key}')
        channels[key] = {
            'values': values, 'sampling_hz': rate,
            'units_as_documented_by_author': SOURCE_UNITS[key],
            'relative_seconds': np.arange(values.size, dtype=np.float64) / rate,
            'nominal_duration_seconds': values.size / rate,
        }
    time = np.asarray(d['tfm_param_time'], dtype=np.float64).reshape(-1)
    source_parameters = d['tfm_param']
    if isinstance(source_parameters, dict):
        parameters = {k: np.asarray(v, dtype=np.float64).reshape(-1)
                      for k, v in source_parameters.items()}
        if any(v.size != time.size for v in parameters.values()):
            raise ValueError('Parameter values and their own time vector disagree')
    elif np.asarray(source_parameters).size == 0 and time.size == 0:
        parameters = {}
    else:
        raise ValueError('Unexpected native parameter structure')
    return {
        'channels': channels, 'measurement_info': info,
        'parameters': parameters, 'parameter_relative_seconds': time,
        'parameter_clock_is_beat_to_beat': True,
        'author_synchronization_and_resampling_already_applied': True,
        'independent_hardware_timestamps_available': False,
        'reader_resampling_trimming_padding_performed': False,
        'physical_calibration_independently_verified': False,
        'intervention_is_analog_protocol_button_not_clinical_event_label': True,
        'clinical_event_labels': None, 'timebase_training_ready': False,
    }


def read_clinical_radar(path):
    path = Path(path)
    return read_clinical_radar_bytes(path.read_bytes(), path.name)
