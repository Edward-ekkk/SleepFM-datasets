"""Portable loader. Explicit setting/scorer is required; no implicit consensus.
Example: load_record('respiration_32hz/SN1_Respiration.npz', setting='manual', scorer_id=1)
Arrays are channel x time, at 32 Hz. Source labels remain separate by expert.
"""
from pathlib import Path
import json
import numpy as np

def load_record(path, *, setting, scorer_id):
    if setting not in {'manual', 'semiauto', 'auto'}:
        raise ValueError('setting must be manual, semiauto, or auto')
    if setting == 'auto':
        if scorer_id is not None:
            raise ValueError('auto has no human scorer; pass scorer_id=None explicitly')
        requested = 0
    else:
        if scorer_id not in range(1, 13):
            raise ValueError('manual/semiauto require an explicit scorer_id from 1 through 12')
        requested = scorer_id
    path = Path(path)
    with np.load(path, allow_pickle=False) as z:
        i = np.flatnonzero(z[setting + '_scorer_ids'] == requested)
        if len(i) != 1:
            raise ValueError('scorer not represented exactly once')
        i = int(i[0]); bits = z[setting + '_event_bits'][i].copy()
        stage = z[setting + '_stage_ids'][i].copy()
        return {'signals': z['signal'].copy(), 'signal_valid': z['signal_valid'].copy(),
                'sampling_hz': int(z['fs']), 'channel_names': z['channel_names'].tolist(),
                'event_bits': bits, 'apnea_hypopnea': (bits & 31) != 0,
                'stage_ids': stage, 'known_stage': stage >= 0, 'sleep': stage > 0,
                'label_valid': z[setting + '_label_valid'][i].copy(),
                'setting': setting, 'scorer_id': scorer_id, 'automatic_is_gold': False,
                'metadata': json.loads(path.with_suffix('.json').read_text(encoding='utf-8'))}
