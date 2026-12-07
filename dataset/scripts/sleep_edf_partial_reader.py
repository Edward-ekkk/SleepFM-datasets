"""Native Sleep-EDF respiration and manual stages, without fabricated apnea labels."""
from pathlib import Path
import numpy as np
import pyedflib


def read_sleep_edf_partial(psg,hypnogram):
    psg=Path(psg);hypnogram=Path(hypnogram)
    if psg.name[:6]!=hypnogram.name[:6]:raise ValueError('PSG/hypnogram recording identifiers differ')
    with pyedflib.EdfReader(str(psg)) as r:
        labels=r.getSignalLabels()
        if 'Resp oro-nasal' not in labels:raise ValueError('No original oro-nasal respiration channel')
        i=labels.index('Resp oro-nasal');values=r.readSignal(i);hz=r.getSampleFrequency(i)
        start=r.getStartdatetime();duration=r.file_duration;unit=r.getPhysicalDimension(i)
    with pyedflib.EdfReader(str(hypnogram)) as r:
        offset=(r.getStartdatetime()-start).total_seconds()
        if offset!=0:raise ValueError('Unverified PSG/hypnogram start offset')
        onset,length,text=r.readAnnotations()
    # Keep raw source annotations, including unknown epochs extending past PSG end.
    raw=[{'onset':float(a),'duration':float(b),'label':str(c)} for a,b,c in zip(onset,length,text)]
    return {'respiration':values,'sampling_hz':hz,'time_seconds':np.arange(len(values))/hz,
            'physical_unit':unit,'start_datetime':start.isoformat(),'record_duration_seconds':duration,
            'manual_sleep_stage_annotations':raw,'annotation_start_offset_seconds':offset,
            'apnea_event_truth':None,'timebase_training_ready':False}
