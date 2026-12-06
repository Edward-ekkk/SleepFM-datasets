"""Read original WoW CSV members without executing bundled pickle files.

Preserves source timestamps, irregularity, column widths and absent values.
This is a partial-signal reader, not a TimeBase four-channel/window adapter.
"""
from datetime import datetime
from pathlib import PurePosixPath
import csv,io,zipfile
import numpy as np

def read_wow_csv(archive,member,require_monotonic=True):
    if PurePosixPath(member).suffix.lower()!='.csv':raise ValueError('Only original CSV members are read; pickle is never deserialized')
    with zipfile.ZipFile(archive) as z:raw=z.read(member)
    lines=[row for row in csv.reader(io.StringIO(raw.decode('utf-8-sig'))) if row and any(s.strip() for s in row)]
    header=None
    if lines and lines[0][0].lstrip().startswith('%'):header=lines.pop(0)
    if not lines:raise ValueError('Empty CSV')
    original_times=[r[0].strip() for r in lines]
    try:
        first=datetime.fromisoformat(original_times[0]);seconds=np.array([(datetime.fromisoformat(t)-first).total_seconds() for t in original_times]);kind='naive_wall_clock_datetime'
    except ValueError:
        seconds=np.array([float(t) for t in original_times]);kind='numeric_seconds_as_header_declared' if header and 'Time (s)' in header[0] else 'numeric_unverified_unit'
    width=max(len(r) for r in lines)-1;values=np.full((len(lines),width),np.nan)
    for i,row in enumerate(lines):
        for j,value in enumerate(row[1:]):
            if value.strip():values[i,j]=float(value)
    breaks=np.where(~np.isfinite(seconds[1:])|~np.isfinite(seconds[:-1])|(np.diff(seconds)<=0))[0]
    if require_monotonic and len(breaks):raise ValueError(f'{len(breaks)} nonincreasing time boundaries; inspect diagnostic mode')
    return {'values':values,'time_seconds':seconds,'time_kind':kind,'original_time_strings':original_times,'header':header,'source_row_widths':sorted(set(len(r) for r in lines)),'nonincreasing_after_row':breaks,'apnea_event_truth':None,'timebase_training_ready':False}
