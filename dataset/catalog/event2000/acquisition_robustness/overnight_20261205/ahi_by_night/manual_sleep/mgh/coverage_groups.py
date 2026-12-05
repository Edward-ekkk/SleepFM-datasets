"""Sensitivity to observed sleep coverage, with same-night comparisons."""
from collections import Counter
import json
from pathlib import Path
from time import monotonic, sleep

import numpy as np

HERE=Path(__file__).resolve().parent


def grade(x):return None if x is None else int(np.searchsorted([5,15,30],x,side='right'))


def stats(rows):
    paired=[r for r in rows if r['manual'] is not None and r['auto_all'] is not None]
    out={'n':len(rows),'common_n':len(paired)}
    if not paired:return out
    correct={k:np.array([grade(r[k])==r['reference_grade'] for r in paired],int) for k in ('auto_all','denom_only','manual','oracle_observed')}
    diff=correct['manual']-correct['auto_all']
    # Exchangeable night resampling within the original fixed source roster.
    # Draw counts of -1/0/+1 rather than a dense row-by-replicate matrix.
    ns=np.bincount(diff+1,minlength=3); rng=np.random.default_rng(504215)
    reps=rng.multinomial(len(diff),ns/len(diff),size=10000)
    out.update(correct={k:int(x.sum()) for k,x in correct.items()},auto_to_manual_correctness=dict(corrected=int(ns[2]),worsened=int(ns[0]),
               paired_change_fraction=float(diff.mean()),bootstrap_descriptive_95=list(np.percentile((reps[:,2]-reps[:,0])/len(diff),[2.5,97.5]))),
               source_grade_counts=np.bincount([r['reference_grade'] for r in paired],minlength=4).tolist(),
               event_count_bias_median=float(np.median([r['manual_count']-r['events_observed'] for r in paired])),
               source_sleep_covered_aggregate=sum(r['exact_sleep_observed_s'] for r in rows)/sum(r['full_sleep_s'] for r in rows))
    return out


def main():
    deadline=monotonic()+1200
    while not (HERE/'aggregate.json').is_file() and monotonic()<deadline:sleep(3)
    d=json.loads((HERE/'aggregate.json').read_bytes()); rows=[json.loads(p.read_bytes()) for p in (HERE/'private_diagnostics').glob('*.json')]
    assert len(rows)==d['registered']==993
    out={'all':stats(rows)}
    for s,lo,hi in [('less_50',0,.5),('50_to_under_80',.5,.8),('at_least_80',.8,1.00001)]:
        out[s]=stats([r for r in rows if lo<=r['exact_sleep_observed_s']/r['full_sleep_s']<hi])
    assert sum(out[s]['n'] for s in out if s!='all')==993
    report={'measure':'Exact source-staged sleep seconds inside signal-valid and manual-known 10s centers / source-staged sleep seconds over the whole released recording. The thresholds are descriptive strata, not admission rules. Resample individual nights for descriptive manual minus auto grade correctness.', 'groups':out}
    (HERE/'coverage_groups.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n');print(json.dumps(report),flush=True)


if __name__=='__main__':main()
