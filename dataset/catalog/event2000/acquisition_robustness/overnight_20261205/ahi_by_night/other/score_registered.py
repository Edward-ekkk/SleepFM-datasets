"""Evaluate frozen window and sleep heads on verified, label-free native input plans."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
OUTPUTS = HERE.parents[1]
DATA = OUTPUTS / 'dataset_acquisition_20261129/SleepFM/dataset'
MODEL = OUTPUTS / 'overnight_20261205_0420/isleeps/model_local'
sys.path.insert(0, str(HERE.parent))
from frozen_night import FrozenNight


def checked(path, expected):
    with path.open('rb') as f:
        assert hashlib.file_digest(f, 'sha256').hexdigest() == expected, path


def main():
    selected = set(sys.argv[1:] or ['UCDDB', 'APNEA_ECG', 'OSASUD', 'PSG_IPA', 'respiration_insomnia'])
    model = FrozenNight(model_root=MODEL)
    folder = HERE / 'private_predictions'
    folder.mkdir(exist_ok=True)
    for sub in ['', 'remaining_v1', 'additional_v1']:
        reg = DATA/'experiment_ready'/sub/'inference_registry.jsonl'
        for line in reg.read_text().splitlines():
            row = json.loads(line)
            ds, rid = row['dataset_id'], row['record_id']
            if ds not in selected:
                continue
            out = folder / (ds+'_'+rid+'.json')
            if out.is_file():
                continue
            sp = DATA / (row.get('signal_path') or row['signal_npz_path'])
            pp = DATA / row['plan_path']
            checked(sp, row.get('signal_sha256') or row['signal_npz_sha256'])
            checked(pp, row['plan_sha256'])
            with np.load(sp, allow_pickle=False) as sig, np.load(pp, allow_pickle=False) as pl:
                x, starts = sig['x'], pl['input_starts_seconds']
                assert x.shape[1] % 32 == 0
                assert len(starts) == row.get('strict_inference_windows', row.get('inference_windows'))
                pt = model.score(x, starts, x.shape[1]//32)
            keys = ('status', 'failure_reasons','original_grade','predicted_ahi','predicted_cluster_count','predicted_sleep_seconds','observed_seconds','coverage_fraction')
            report = {k:pt[k] for k in keys}
            report.update(dataset=ds, record=rid, duration_seconds=x.shape[1]//32, valid_windows=len(starts), plan_sha256=row['plan_sha256'])
            out.write_text(json.dumps(report, allow_nan=False), encoding='utf-8')
        print(sub, Counter(json.loads(f.read_bytes()).get('dataset','insomnia_pressure') for f in folder.glob('*.json')), flush=True)


if __name__ == '__main__':
    main()
