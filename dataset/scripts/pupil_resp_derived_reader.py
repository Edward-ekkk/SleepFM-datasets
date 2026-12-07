"""Read author-derived pupil/respiratory-phase arrays without inventing airflow."""
from pathlib import Path
import numpy as np
from scipy.io import loadmat


def read_derived_experiment(path):
    data = loadmat(Path(path), simplify_cells=True)['exp1']
    result = {}
    for route in ('nose', 'mouth'):
        source = data[route]
        fields = {k: np.asarray(source[k]).reshape(-1) for k in
                  ('pupilSize', 'respPhase', 'subject', 'pupilSizemm', 'time')}
        if len({len(fields[k]) for k in ('pupilSize', 'respPhase', 'subject')}) != 1:
            raise ValueError('Derived phase/pupil/subject arrays do not match')
        if len(fields['pupilSizemm']) != len(fields['time']):
            raise ValueError('Separate pupil-mm/time arrays do not match')
        result[route] = {
            'source_arrays': fields,
            'derived_phase_degrees': fields['respPhase'],
            'derived_subject_ids': fields['subject'],
            'phase_time_seconds': None,
            'phase_time_alignment_verified': False,
            'separate_pupil_time_seconds': fields['time'],
            'measured_respiration_waveform': None,
            'clinical_sleep_events': None,
        }
    return result
