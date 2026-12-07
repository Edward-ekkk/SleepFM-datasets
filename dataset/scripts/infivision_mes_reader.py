"""Read the documented 256-float EIT frame layout without image reconstruction."""
from pathlib import Path
import numpy as np


def read_mes(path,declared_frame_rate_hz=20.0,byte_order='<'):
    raw=Path(path).read_bytes()
    if byte_order not in ('<','>'):raise ValueError('Choose explicit byte order')
    if not raw or len(raw)%(256*4):raise ValueError('Incomplete 256-float frame; do not silently crop')
    if not np.isfinite(declared_frame_rate_hz) or declared_frame_rate_hz<=0:raise ValueError('Invalid declared frame rate')
    frames=np.frombuffer(raw,dtype=byte_order+'f4').reshape(-1,256)
    return {'source_frames_float32':frames,'measured_voltage_fields':frames[:,:208],
            'injection_current_fields':frames[:,208:224],
            'injection_voltage_fields':frames[:,224:240],
            'reserved_fields':frames[:,240:256],
            'nominal_seconds':np.arange(1,len(frames)+1,dtype=float)/declared_frame_rate_hz,
            'declared_frame_rate_hz':float(declared_frame_rate_hz),
            'source_timestamps_present':False,'byte_order_used':byte_order,
            'byte_order_basis':'Author MATLAB fread uses native endian on the illustrated Windows setup; source file has no endian header',
            'physical_calibration_verified':False,
            'nominal_clock_note':'Rate comes from publisher metadata and demo, not from timestamps in this file',
            'airflow':None,'SpO2':None,'manual_sleep_event_labels':None,
            'EIT_measurement_fields_are_not_PSG_channels':True}
