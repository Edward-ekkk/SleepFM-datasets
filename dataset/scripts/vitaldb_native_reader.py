"""Preserve VitalDB API numeric clocks and compact waveform time encoding."""
from pathlib import Path
import gzip
import io
import numpy as np


def read_track(path, kind):
    if kind not in ('waveform', 'numeric'):
        raise ValueError('Declare track kind from the official parameter list')
    raw=Path(path).read_bytes()
    text=(gzip.decompress(raw) if raw[:2]==b'\x1f\x8b' else raw).decode('utf-8-sig')
    header=text.splitlines()[0].split(',')
    if len(header)!=2 or header[0]!='Time': raise ValueError('Unexpected CSV header')
    matrix=np.genfromtxt(io.StringIO(text),delimiter=',',skip_header=1,ndmin=2)
    if matrix.shape[1]!=2: raise ValueError('Expected time and value columns')
    source_time=matrix[:,0]; values=matrix[:,1]
    result={'track':header[1],'kind':kind,'source_time_column':source_time,
            'values':values,'valid_value_mask':np.isfinite(values),
            'clinical_sleep_event_labels':None,'independent_device_sync_verified':False}
    if kind=='waveform':
        positions=np.flatnonzero(np.isfinite(source_time))
        if not np.array_equal(positions,[0,1,len(values)-1]):
            raise ValueError('Unrecognized waveform compact clock: do not silently interpolate')
        start,step,end=source_time[positions]
        if start!=0 or step<=0: raise ValueError('Unexpected waveform time metadata')
        axis=start+step*np.arange(len(values),dtype=float)
        result.update(time_seconds=axis,sampling_interval_seconds=float(step),
                      declared_end_seconds=float(end),
                      computed_last_minus_declared_end_seconds=float(axis[-1]-end),
                      time_axis_origin='Reconstructed from API start and interval; original compressed time column retained',
                      native_jitter_recoverable=False)
    else:
        if not np.isfinite(source_time).all(): raise ValueError('Numeric timestamps missing')
        result.update(time_seconds=source_time.copy(),sampling_interval_seconds=None,
                      time_axis_origin='Actual per-row API numeric timestamps; no interpolation or forward fill')
    return result
