"""Read native belt force and sparse device respiratory-rate output without filling."""
import csv,re
from pathlib import Path
import numpy as np


def read_sar20_belt(path):
    with Path(path).open(encoding='utf-8-sig',newline='') as f:
        rows=list(csv.reader(f))
    columns=rows[0];groups=[]
    if len(columns)%3:raise ValueError('Unexpected native group width')
    for offset in range(0,len(columns),3):
        match=re.fullmatch(r'Datensatz (\d+):Zeit\(s\)',columns[offset])
        if not match:raise ValueError('Unrecognized time column')
        prefix='Datensatz '+match.group(1)+':'
        if columns[offset:offset+3]!=[prefix+'Zeit(s)',prefix+'Kraft(N)',prefix+'Atmungsrate(bpm)']:
            raise ValueError('Unrecognized native units or columns')
        groups.append((offset,match.group(1)))
    values=[]
    for row in rows[1:]:
        if not row:continue
        if len(row)!=len(columns):raise ValueError('Unexpected row width')
        values.append([float(x) if x.strip() else float('nan') for x in row])
    all_values=np.asarray(values,dtype=float)
    occupied=[(o,g) for o,g in groups if np.isfinite(all_values[:,o:o+3]).any()]
    if len(occupied)!=1:raise ValueError('Multiple nonempty acquisition groups need explicit clock review')
    offset,group=occupied[0];a=all_values[:,offset:offset+3]
    return {'time_seconds':a[:,0],'force_newtons':a[:,1],'device_respiratory_rate_bpm':a[:,2],
            'selected_nonempty_group':group,'empty_group_ids':[g for o,g in groups if g!=group],
            'clinical_event_labels':None,'depth_pair_alignment_verified':False,
            'sparse_rate_values_not_forward_filled':True,'timebase_training_ready':False}
