from pathlib import Path
import json
import sys
import numpy as np
from score_registered import FrozenNight, HERE, MODEL


if __name__=='__main__':
    model=FrozenNight(model_root=MODEL)
    for f in sorted((HERE/'private_pressure_inputs').glob('*.npz')):
        if '.building' in f.name:
            continue
        out=HERE/'private_predictions'/('insomnia_pressure_'+f.stem+'.json')
        if out.is_file():
            continue
        with np.load(f,allow_pickle=False) as data:
            x,starts=data['x'],data['starts']
            p=model.score(x,starts,x.shape[1]//32)
        keys=('status','failure_reasons','original_grade','predicted_ahi','predicted_cluster_count','predicted_sleep_seconds','observed_seconds','coverage_fraction')
        out.write_text(json.dumps({k:p[k] for k in keys},allow_nan=False),encoding='utf-8')
    print(len(list((HERE/'private_predictions').glob('insomnia_pressure*.json'))))
