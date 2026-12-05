"""Recount the existing reference-known MESA/MrOS manual-sleep evaluation, without new inference."""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import sys

import numpy as np


def checked(path, expected):
    data=path.read_bytes()
    assert hashlib.sha256(data).hexdigest()==expected, path
    return json.loads(data)


def main():
    root=Path('/home/yimiao/sleep/Baseline/baseline_reproduction/reviews/20261128_manual_sleep_eval_v2/results/timebase/external')
    receipt=checked(root/'RESULT.json','d2cfdf6e89ecf505be4a0b0cbcbf1107949d3bc1341b2dada5129249e92b433a')
    summary=checked(root/'summary.json','ea244fcdeb72b5a86661a19e1285b6c48600e6ebbc8a42b110cf7fa2f3d90c18')
    groups=defaultdict(list); excluded=defaultdict(int)
    files={k:v for k,v in receipt['files'].items() if k.startswith('records/') and k.endswith('.json')}
    assert len(files)==5542
    for key,sha in files.items():
        row=checked(root/key,sha);cohort=row['cohort'];ref=row['official_reference']
        if not ref['available']:
            excluded[cohort]+=1;continue
        prov=row['label_provenance']['provenance']; pred=row['point'];assert pred['status']=='SUCCESS' and pred['manual_sleep_used']
        groups[cohort].append([float(prov['exact_1Hz_sleep_seconds_in_known_windows']),float(prov['full_night_manual_sleep_seconds']),int(pred['original_grade']),int(ref['grade'])])
    out={}
    for cohort,values in groups.items():
        obs,full,pred,ref=np.asarray(values).T; assert (full>0).all() and (obs<=full).all()
        cm=np.zeros((4,4),int);np.add.at(cm,(ref.astype(int),pred.astype(int)),1)
        out[cohort]=dict(n=len(obs),missing_ref=excluded[cohort],manual_correct=int(cm.trace()),manual_cm=cm.tolist(),
                         pooled_sleep_retained=float(obs.sum()/full.sum()),median_sleep_retained=float(np.median(obs/full)),mean_full_sleep_hours=float(np.mean(full)/3600))
    assert sum(r['n'] for r in out.values())==5491 and sum(r['manual_correct'] for r in out.values())==4203
    Path(sys.argv[1]).write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out))


if __name__=='__main__':main()
