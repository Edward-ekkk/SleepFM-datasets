"""Read the author-released Harespod processing stages without inventing physical units."""
from pathlib import Path
import re
import numpy as np


def read_harespod_csv(path):
    return read_harespod_table(path,Path(path).name)


def read_harespod_table(source,name):
    match=re.fullmatch(r'(rsp|spo|spv|hr|prt)_(1reorg|2resam|3filt|5cut)\.csv',name)
    if not match:raise ValueError('Unknown signal/stage: inspect its unit and processing before use')
    kind,stage=match.groups()
    data=np.loadtxt(source,delimiter=',',dtype=[('date','U40'),('value','f8')],ndmin=1)
    clock=data['date'].astype('datetime64[ns]').astype(np.int64);values=data['value']
    normalized=stage=='5cut' or (stage=='3filt' and kind in ['rsp','spo'])
    return {'values':values,'timestamp_ns_naive':clock,'source_timestamp_text':data['date'],
            'relative_seconds':(clock-clock[0])/1e9,'signal_type':kind,'processing_stage':stage,
            'normalized_by_author':normalized,'respiration_or_pleth_resampled_filtered':stage in ['3filt','5cut'] and kind in ['rsp','spo'],
            'units':('author-normalized relative units' if normalized else 'source scale after author resampling; calibration unverified' if stage=='2resam'
                     else {'spv':'device-reported SpO2 percent','hr':'device heart rate bpm','prt':'device pulse rate bpm'}.get(kind,'unestablished')),
            'resampling_details_for_2resam_numeric_rates_unverified':stage=='2resam' and kind in ['spv','hr','prt'],
            'normalized_spv_must_not_be_used_as_percent_SpO2':kind=='spv' and normalized,
            'timezone_established':False,'timezone_shift_applied':False,'clinical_event_labels':None,
            'timebase_training_ready':False}


def read_harespod_markers(path):
    return parse_harespod_markers(Path(path).read_text('utf-8-sig'))


def parse_harespod_markers(text):
    markers=[]
    for line in text.splitlines():
        match=re.match(r"\s*(t\d+)\s*=\s*'([^']+)'",line)
        if match:
            markers.append({'id':match[1],'source_timestamp_text':match[2],
                            'timestamp_ns_naive':int(np.datetime64(match[2],'ns').astype(np.int64))})
    if not markers:raise ValueError('No explicit altitude timing markers found')
    return {'markers':markers,'are_clinical_respiration_events':False,
            'timezone_established':False,'timezone_shift_applied':False}
