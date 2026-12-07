"""Read OSV's released SpO2 channel, with its WFDB scale and nominal time axis."""
try:
    from .drivedb_native_reader import read_drivedb_native
except ImportError:
    from drivedb_native_reader import read_drivedb_native

def read_osv(stem):
    r=read_drivedb_native(stem)
    if len(r['signals'])!=1 or r['signals'][0]['name']!='SpO2' or r['signals'][0]['explicit_unit']!='%' or r['frame_hz']!=1:
        raise ValueError('Unexpected OSV channel/unit/rate')
    r.update(release_is_downsampled_to1Hz=True,original_acquisition_clock_available=False,
             paper_reports_artifact_replacement=True,artifact_replacement_mask_available=False,
             full_PSG_channels_present=False,
             digital_extrema_are_WFDB_conversion_range_not_evidence_of_sensor_clipping=True)
    return r
