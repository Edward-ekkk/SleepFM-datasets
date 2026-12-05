"""Check aggregate paired changes and sensitivity to which part of an event is observed."""
from pathlib import Path
import json

import numpy as np


HERE=Path(__file__).resolve().parent
KEYS=('auto_all','denom_only','manual','oracle_observed')


def grade(val):
    return None if val is None else sum(val>=t for t in (5,15,30))


def interval(d):
    d=np.asarray(d,dtype=float)
    if not len(d):return None
    rng=np.random.default_rng(61205)
    draws=d[rng.integers(0,len(d),size=(10000,len(d)))].mean(axis=1)
    return dict(n=len(d),estimate=float(d.mean()),percentile95=np.percentile(draws,[2.5,97.5]).tolist())


def main():
    data=json.loads((HERE/'v3_outputs.private.json').read_bytes())
    fixed=list(sorted(k for k,v in data.items() if v['Pressure']['fixed'] and v['Thermistor']['fixed']))
    assert len(fixed)==249
    out={'nights':len(fixed),'fixed_roster_charge_failure_as_incorrect':True,'seed':61205,'replicates':10000}
    for sensor in ('Pressure','Thermistor'):
        rows=[data[k][sensor] for k in fixed]
        truth=[r['reference_grade'] for r in rows]
        hit={p:np.array([grade(r[p])==g for r,g in zip(rows,truth)],int) for p in KEYS}
        all_success=[r for r in rows if all(r[k] is not None for k in KEYS)]
        counts={}
        for before,after in zip(KEYS,KEYS[1:]):
            counts[before+'_to_'+after]=dict(grade_accuracy_delta=interval(hit[after]-hit[before]),
                    absolute_AHI_error_improvement=interval([abs(r[before]-r['reference'])-abs(r[after]-r['reference']) for r in all_success]))
        counts['auto_to_manual']=dict(grade_accuracy_delta=interval(hit['manual']-hit['auto_all']),
                    absolute_AHI_error_improvement=interval([abs(r['auto_all']-r['reference'])-abs(r['manual']-r['reference']) for r in all_success]))
        counts['observed_reference_grade_depends_on_using_event_midpoint']=sum(grade(r['oracle_observed'])!=grade(r['reference_median_anchor_ahi']) for r in all_success)
        counts['assisted_grade_depends_on_10s_rounding']=sum(grade(r['manual'])!=grade(r['manual_exact_tst']) for r in all_success)
        counts['observed_reference_including_manual_wake_onset_or_mixed_10s_centers']=sum(r['events_observed']-r['events_observed_sleep'] for r in rows)
        counts['source_wrong_orig']=int(np.sum(1-hit['auto_all']))
        counts['source_wrong_manual']=int(np.sum(1-hit['manual']))
        out[sensor]=counts
    path=HERE/'paired_uncertainty.json'
    path.write_text(json.dumps(out,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print('verified paired sensitivity',len(fixed),flush=True)


if __name__=='__main__':main()
