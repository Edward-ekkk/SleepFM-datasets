"""Minimal training adapter for the separately prepared iSLEEPS native-label data.

Example (explicit subject split is mandatory):
    ds = ISleepsWindows(catalog, person_ids=['SN3', 'SN4'])
    batch_item = ds[0]  # x[4,2560], event/sleep/onset/offset[10], anchor scalar

PyTorch DataLoader can collate these numpy values without importing torch here.
No existing SHHS/MESA/MrOS campaign file, split, model, or checkpoint is changed.
"""
import bisect
import collections
import json
from pathlib import Path
import numpy as np


def anchor_target(values):
    """Positive for five consecutive positive seconds; unknown remains conservative."""
    values=np.asarray(values)
    possible=values!=0
    for a in range(len(values)-4):
        if np.all(values[a:a+5]==1):return np.int64(1)
    for a in range(len(values)-4):
        if np.all(possible[a:a+5]):return np.int64(-1)
    return np.int64(0)


class ISleepsWindows:
    def __init__(self,catalog,*,person_ids,max_cached_records=4):
        if not person_ids:raise ValueError('An explicit nonempty person split is required')
        selected=set(person_ids)
        self.dataset_root=Path(catalog).resolve().parent.parent
        rows=[json.loads(s) for s in Path(catalog).read_text(encoding='utf-8').splitlines() if s.strip()]
        self.rows=[r for r in rows if r['person_group_id'] in selected and r.get('experiment_ready')]
        missing=selected-{r['person_group_id'] for r in self.rows}
        if missing:raise ValueError('Requested subjects are unavailable or on HOLD: '+','.join(sorted(missing)))
        self.person_ids=sorted(selected);self.cache=collections.OrderedDict();self.max_cached_records=max_cached_records
        self.starts=[];self.cumulative=[0]
        for r in self.rows:
            with np.load(self._path(r),allow_pickle=False) as z:
                starts=z['supervised_window_starts_seconds'].copy()
            self.starts.append(starts);self.cumulative.append(self.cumulative[-1]+len(starts))

    def __len__(self):return self.cumulative[-1]

    def _path(self,row):
        relative=row.get('adapter',{}).get('derived_relative_path')
        candidates=[self.dataset_root/relative] if relative else []
        candidates += [self.dataset_root/'derived/isleeps_combined'/f"{row['record_id']}.npz",Path(row['adapter']['derived_npz'])]
        for p in candidates:
            if p.is_file():return p
        raise FileNotFoundError('Prepared NPZ not present for '+row['record_id'])

    def _load(self,i):
        if i in self.cache:
            x=self.cache.pop(i);self.cache[i]=x;return x
        with np.load(self._path(self.rows[i]),allow_pickle=False) as z:
            payload={k:z[k].copy() for k in ['x','event','sleep','onset','offset','signal_valid_1s']}
        self.cache[i]=payload
        while len(self.cache)>self.max_cached_records:self.cache.popitem(last=False)
        return payload

    def __getitem__(self,index):
        if not 0<=index<len(self):raise IndexError(index)
        i=bisect.bisect_right(self.cumulative,index)-1;start=int(self.starts[i][index-self.cumulative[i]])
        data=self._load(i)
        if not data['signal_valid_1s'][start:start+80].all():raise ValueError('Registered context contains invalid signal')
        out={'x':data['x'][:,start*32:(start+80)*32].copy(),
             'record_id':self.rows[i]['record_id'],'person_id':self.rows[i]['person_group_id'],
             'window_start_seconds':np.int64(start)}
        for key in ['event','sleep','onset','offset']:out[key]=data[key][start+40:start+50].astype(np.int64)
        if out['x'].shape!=(4,2560):raise ValueError('Input contract changed')
        out['anchor']=anchor_target(out['event'])
        return out
