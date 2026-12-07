"""Read native DriveDB multiplexed 16-bit WFDB frames without averaging channels."""
from pathlib import Path
import re
import numpy as np


def read_drivedb_native(stem):
    stem=Path(stem)
    lines=[l.split() for l in stem.with_suffix('.hea').read_text('ascii').splitlines() if l.strip() and not l.startswith('#')]
    head=lines[0]; count=int(head[1]); frame_hz=float(head[2]); frames=int(head[3]); channels=lines[1:]
    if len(channels)!=count or len({c[0] for c in channels})!=1:
        raise ValueError('Unexpected WFDB channel layout')
    descriptors=[]
    for c in channels:
        fmt=re.fullmatch(r'16(?:x(\d+))?',c[1])
        gain=re.fullmatch(r'([0-9.eE+-]+)(?:\((-?\d+)\))?(?:/(\S+))?',c[2])
        if not fmt or not gain or len(c)<9: raise ValueError('Unsupported source header')
        spf=int(fmt.group(1) or 1); g=float(gain.group(1)); baseline=int(gain.group(2) or c[4])
        if g<=0 or not np.isfinite(g):raise ValueError('Invalid gain')
        descriptors.append((c,spf,g,baseline,gain.group(3)))
    src=(stem.parent/channels[0][0]).resolve();src.relative_to(stem.parent.resolve())
    width=sum(d[1] for d in descriptors)
    if src.stat().st_size!=frames*width*2:raise ValueError('Incomplete or unexpected multiplexed body')
    raw=np.memmap(src,mode='r',dtype='<i2',shape=(frames,width)); offset=0; signals=[]
    for c,spf,g,baseline,unit in descriptors:
        digital=np.array(raw[:,offset:offset+spf]).reshape(-1);offset+=spf
        checksum=int(digital.sum(dtype=np.int64)) & 65535
        if checksum!=(int(c[6])&65535) or int(digital[0])!=int(c[5]):
            raise ValueError('Native checksum/initial value mismatch')
        values=(digital.astype(float)-baseline)/g;values[digital==-32768]=np.nan
        hz=frame_hz*spf
        signals.append({'name':' '.join(c[8:]),'digital':digital,'values':values,
                        'sampling_hz':hz,'relative_seconds':np.arange(digital.size)/hz,
                        'explicit_unit':unit,'gain':g,'baseline':baseline,'samples_per_frame':spf,
                        'checksum_mod65536':checksum,'checksum_pass':True})
    return {'record':stem.name,'frame_hz':frame_hz,'frames':frames,'duration_seconds':frames/frame_hz,
            'signals':signals,'clock_scope':'Nominal WFDB sample clock; no independent acquisition timestamps',
            'clinical_event_labels':None,'sleep_stages':None,'timebase_training_ready':False}
