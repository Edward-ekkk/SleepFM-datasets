"""Read published MIMIC-III excerpts; breath marks are not apnea event labels."""
import numpy as np
from scipy.io import loadmat


def load_rrest_mimic(path):
    """Loads the author MAT once (about 1.1 GB of decoded waveforms)."""
    data=loadmat(path,simplify_cells=True)['data']
    return data if isinstance(data,list) else [data]


def read_rrest_mimic_record(data, record_number):
    if not 1 <= record_number <= len(data):
        raise IndexError('record_number uses the original 1-based record numbering')
    source=data[record_number-1];imp=source['ref']['resp_sig']['imp']
    waves={}
    for name,item in [('ECG',source['ekg']),('PPG',source['ppg']),('ImP',imp)]:
        values=np.atleast_1d(item['v']);fs=float(item['fs'])
        waves[name]={'values':values,'sampling_hz':fs,'relative_seconds':np.arange(len(values))/fs}
    ann=source['ref']['ann'];fs=float(imp['fs'])
    converted={}
    for key in ['breath_els','win_start_els','win_end_els']:
        idx=np.atleast_1d(ann[key]).astype(np.int64)
        converted[key]={'source_matlab_1based_samples':idx,'relative_seconds':(idx-1)/fs}
    return {'source_record_number':record_number,'source_provenance':source['fix'],
            'waveforms':waves,'monitor_numerics':source['ref']['params'],
            'numeric_clock_validity':{k: bool(len(np.atleast_1d(v['t']))==len(np.atleast_1d(v['v'])) and np.isfinite(np.atleast_1d(v['t'])).all()) for k,v in source['ref']['params'].items()},
            'manual_breath_annotations':converted,'manual_window_rr':np.atleast_1d(ann['rr']),
            'clinical_apnea_hypopnea_events':None,'model_four_channels':False,
            'notes':'Do not fill missing values, label unmarked periods negative, or count these MIMIC excerpts as an independent cohort.'}
