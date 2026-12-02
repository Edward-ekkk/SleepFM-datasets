"""Read numeric pediatric9 exports. No forced adult mapping or clock correction.

Native standard stage and infant stage codes are defined in the adapter summary.
Only labels with *_in_signal_mask true belong to available signal bytes.
"""
from pathlib import Path
import numpy as np

def load_channel(path,index,start_seconds=0.,end_seconds=None,physical=True):
 with np.load(Path(path),allow_pickle=False) as z:
  fs=float(z['sampling_hz'][index]);duration=float(z['duration_seconds'])
  end=duration if end_seconds is None else min(float(end_seconds),duration)
  if not 0<=start_seconds<=end:raise ValueError('Invalid relative interval')
  a=int(np.ceil(start_seconds*fs));b=int(np.ceil(end*fs));raw=z[f'signal_{index:02d}'][a:b].copy()
  if physical:
   if not z['calibration_valid_mask'][index]:raise ValueError('Source calibration undefined; request digital values explicitly')
   pmin,pmax,dmin,dmax=z['calibration'][index]
   values=((raw.astype(np.float64)-dmin)*(pmax-pmin)/(dmax-dmin)+pmin)*z['physical_to_display_factor'][index]
  else:values=raw
  return values,np.arange(a,b,dtype=np.float64)/fs

def load_annotations(path,include_unavailable=False):
 with np.load(Path(path),allow_pickle=False) as z:
  m=np.ones_like(z['annotation_in_signal_mask']) if include_unavailable else z['annotation_in_signal_mask']
  return {k:z[k][m].copy() for k in ['annotation_onset_seconds','annotation_duration_seconds','annotation_type_code','annotation_class_code']}

def load_stages(path,include_unavailable=False):
 with np.load(Path(path),allow_pickle=False) as z:
  m=np.ones_like(z['stage_in_signal_mask']) if include_unavailable else z['stage_in_signal_mask']
  return {k:z[k][m].copy() for k in ['stage_epoch_number','stage_onset_seconds','stage_duration_seconds','stage_standard_native_code','stage_infant_native_code']}
