"""Adapt the second recorded airflow against identical subject and other raw channels."""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

import numpy as np
from scipy.io import loadmat
from scipy.ndimage import maximum_filter1d
from scipy.signal import resample_poly

HERE = Path(__file__).resolve().parent
ACQ = HERE.parents[1]/'dataset_acquisition_20261129'
DATA = ACQ/'SleepFM/dataset'
sys.path.insert(0, str(DATA))
from experiment_ready.additional_v1.build_sources import normalization
from experiment_ready.common import strict_starts


def main():
    records = [json.loads(s) for s in (ACQ/'qc/respiration_insomnia/subject_signal_label_qc.jsonl').open()]
    source = ACQ/'raw/respiration_insomnia/PressureFlow.rar'
    source_hash = next(json.loads(l)['sha256'] for l in (ACQ/'catalog/core_respiration_insomnia.jsonl').open()
                       if json.loads(l)['file_name']=='PressureFlow.rar')
    with source.open('rb') as f:
        assert hashlib.file_digest(f,'sha256').hexdigest()==source_hash
    grouped = defaultdict(list)
    for r in records:
        grouped[r['signals']['PressureFlow']['mat_member']].append(r)
    dest = HERE/'private_pressure_inputs'
    dest.mkdir(exist_ok=True)
    native = ACQ/'qc/additional_v1/native/respiration_insomnia'
    for index,(member, rows) in enumerate(grouped.items()):
        if all((dest/(r['subject_id']+'.npz')).exists() for r in rows):
            continue
        # Some exported MATLAB groups exceed 1 GB uncompressed.
        temp = dest/('pressure_member_'+str(index)+'.mat')
        with temp.open('wb') as stream:
            subprocess.run([shutil.which('tar'),'-xOf',str(source),member], stdout=stream, check=True)
        structs = loadmat(temp,simplify_cells=True)
        for r in rows:
            sid = r['subject_id']
            out = dest/(sid+'.npz')
            if out.is_file():
                continue
            p = r['signals']['PressureFlow']
            wave = np.asarray(structs[p['mat_group']][p['mat_subject_key']]).ravel().astype(np.float32)
            assert len(wave)==p['samples'] and p['sampling_hz']==256 and p['duration_s']>=1800
            bad = ~np.isfinite(wave) | (np.abs(wave)>=999.99)
            converted = resample_poly(np.where(bad,0,wave),1,8)
            valid = (maximum_filter1d(bad.astype(np.uint8),size=161,mode='constant',cval=1)[::8][:len(converted)]==0) & np.isfinite(converted)
            x=np.load(native/(sid+'.npy')); masks=np.load(native/(sid+'.valid.npy'))
            assert x.shape==masks.shape and x.shape[1]<=len(valid)<x.shape[1]+32
            x[0]=converted[:x.shape[1]]
            masks[0]=valid[:x.shape[1]]
            y, valid1, _ = normalization(x,masks)
            starts,_=strict_starts(valid1,y)
            tmp=out.with_suffix('.building.npz')
            np.savez_compressed(tmp,x=y,starts=starts,source_sha256=source_hash)
            tmp.replace(out)
        del structs
        temp.unlink()
        print(member,len(rows),flush=True)


if __name__=='__main__':
    main()
