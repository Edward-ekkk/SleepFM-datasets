"""Compare reference grade distributions without changing any predictions or thresholds."""
import csv
import json
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


def main():
    grades=['Normal','Mild','Moderate','Severe']
    bench=json.loads((HERE/'benchmark_coverage.json').read_bytes())
    with (ROOT/'baseline_reproduction/reviews/20261117_current_metrics_snapshot/AHI_CONFUSION_COUNTS.csv').open() as f:
        for b in bench.values():b['auto_cm']=np.zeros((4,4),int)
        for r in csv.DictReader(f):
            if r['predicted_grade']=='Failed':
                assert int(r['count'])==0;continue
            bench[r['cohort']]['auto_cm'][grades.index(r['reference_grade']),grades.index(r['predicted_grade'])]=int(r['count'])
    prior=HERE.parent/'ahi_external_20261205';ath=json.loads((prior/'athens/summary.json').read_bytes());mgh=json.loads((prior/'mgh_aggregate.json').read_bytes())
    mix={'Athens':np.array(ath['paired_reference_grade_counts']),'MGH':np.array(mgh['groups']['all']['cm']).sum(axis=1)}
    pooled=np.sum([b['auto_cm'] for b in bench.values()],axis=0)
    output={'primary_benchmark':{},'new_centers':{}}
    for cohort,b in bench.items():
        manual=np.array(b['manual_cm']);auto=b['auto_cm'];assert np.array_equal(auto.sum(axis=1),manual.sum(axis=1)) and manual.sum()==b['n']
        output['primary_benchmark'][cohort]={k:v for k,v in b.items() if k not in {'auto_cm','manual_cm'}}
        output['primary_benchmark'][cohort].update(auto_correct=int(auto.trace()),reference_grade_counts=auto.sum(axis=1).tolist())
    for center,w in mix.items():
        recalls=pooled.diagonal()/pooled.sum(axis=1)
        output['new_centers'][center]=dict(reference_grade_counts=w.tolist(),benchmark_automatic_accuracy_reweighted_to_these_grades=float(w@recalls/w.sum()))
    (HERE/'benchmark_comparison.json').write_text(json.dumps(output,indent=2)+'\n')


if __name__=='__main__':main()
