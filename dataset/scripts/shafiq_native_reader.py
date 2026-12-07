"""Read the released chest-motion MAT arrays without inventing clinical events."""
import io
import zipfile
import numpy as np
from scipy.io import loadmat


def read_shafiq_trial(archive, member):
    with zipfile.ZipFile(archive) as z:
        raw = z.read(member)  # Complete member read also verifies its ZIP CRC.
    data = loadmat(io.BytesIO(raw))
    mp = np.asarray(data['mp36_s'])
    vc = np.asarray(data['vicon_s'])
    if mp.ndim != 2 or mp.shape[0] != 4 or vc.ndim != 2 or vc.shape[0] == 0:
        raise ValueError('Unexpected source array shape; do not guess channel order')
    if mp.shape[1] != vc.shape[1]:
        raise ValueError('Unequal source array lengths; independent sync review needed')
    expected = ('ofst', 's_pos', 'e_pos') if 'hold' in member.lower() else ('ofst',)
    documented = {k: data[k] for k in ('ofst', 's_pos', 'e_pos') if k in data}
    return {
        'member': member, 'mp36_s': mp, 'vicon_s': vc,
        'signals': {'hand_switch': mp[0], 'sternal_effort_belt': mp[1],
                    'ecg_lead_II': mp[2], 'nasal_thermal': mp[3]},
        'sampling_hz': 100.0,
        'relative_time_seconds': np.arange(mp.shape[1], dtype=float) / 100.0,
        'time_basis': 'nominal 100 Hz, first stored sample set to relative zero; no recorded time vector',
        'original_offset_available': 'ofst' in data,
        'documented_native_fields': documented,
        'missing_documented_fields': [k for k in expected if k not in data],
        'vicon_documented_60_row_layout_matches': vc.shape[0] == 60,
        'vicon_row_labels': None,  # Preserve exceptional layouts; do not silently apply marker mapping.
        'physical_calibration_verified': False,
        'clinical_respiratory_events': None,
        'present_variables': sorted(k for k in data if not k.startswith('__')),
    }
