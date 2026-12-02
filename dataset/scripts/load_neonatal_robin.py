"""Read relative-time native-rate Robin arrays without importing EDF libraries.

Channel names/units and event code meanings are in the prepared manifest and
neonatal_robin_adapter_summary.json. Labels are pediatric; no sleep or AHI truth.
"""
from pathlib import Path
import numpy as np

def load_channel(npz_path, channel_index, start_seconds=0., end_seconds=None):
 """Return physical values and exact author-clock sample times for one channel."""
 with np.load(Path(npz_path), allow_pickle=False) as z:
  if int(z['author_time_scale_factor']) != 10:
   raise ValueError('Expected explicitly corrected Robin author timebase')
  fs=float(z['author_sampling_hz'][channel_index]);duration=float(z['author_duration_seconds'])
  stop=duration if end_seconds is None else min(duration,float(end_seconds))
  if not 0<=start_seconds<=stop:raise ValueError('Invalid relative time interval')
  a=int(np.ceil(start_seconds*fs));b=int(np.ceil(stop*fs))
  raw=z[f'signal_{channel_index:02d}'][a:b].astype(np.float64)
  pmin,pmax,dmin,dmax=z['calibration'][channel_index]
  values=(raw-dmin)*(pmax-pmin)/(dmax-dmin)+pmin
  return values,np.arange(a,b,dtype=np.float64)/fs

def load_labels(npz_path):
 """Return copies of numeric relative labels; -1 in event_mask means unknown."""
 names=['annotation_onset_seconds','annotation_duration_seconds','annotation_type_code',
        'analysis_interval_seconds','analysis_mask_1hz','movement_quality_exclusion_mask_1hz','event_mask_1hz','spo2_valid_mask_1hz','four_channel_valid_mask_1hz']
 with np.load(Path(npz_path),allow_pickle=False) as z:return {name:z[name].copy() for name in names}
