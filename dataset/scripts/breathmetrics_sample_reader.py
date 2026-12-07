"""Read the author's example vector without running feature extraction or simulation."""
from pathlib import Path
import numpy as np
from scipy.io import loadmat


def read_breathmetrics_sample(path):
    d=loadmat(Path(path),simplify_cells=True)
    fields={k for k in d if not k.startswith('__')}
    if fields!={'resp','srate'}:raise ValueError('Unexpected example schema')
    resp=np.asarray(d['resp'],dtype=np.float64);rate=float(d['srate'])
    if resp.ndim!=1 or not resp.size or not np.isfinite(rate) or rate<=0:
        raise ValueError('Invalid sample vector or rate')
    return {'resp':resp,'sampling_hz':rate,'relative_seconds':np.arange(resp.size)/rate,
            'nominal_duration_seconds':resp.size/rate,'time_span_seconds':(resp.size-1)/rate,
            'author_demo_data_type':'humanAirflow','physical_units':None,
            'sensor_model_and_participant_identity_verified':False,
            'independent_sample_timestamps_available':False,
            'manual_breath_annotations':None,'clinical_event_labels':None,
            'reader_filtering_or_simulation_performed':False,'timebase_training_ready':False}
