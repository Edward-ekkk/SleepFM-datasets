"""Export aggregate fixed-roster quality-policy comparisons, never private IDs."""
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import numpy as np

B = Path('/mnt/data2/home_yimiao_store/sleep_public_event2000_20261130')
ROOT = B/'ahi_attribution_20261205'
sys.path[:0] = [str(B/'ahi_manual_20261205'), str(B/'ahi_external_20261205')]
from diagnostics import grade


def load(path):
    return json.loads(Path(path).read_bytes())


def write(path, obj):
    path.write_text(json.dumps(obj, indent=2, allow_nan=False)+'\n')


def metrics(rows, mode, key):
    cm = np.zeros((4, 4), int)
    err = []
    for r in rows:
        a = r[mode]
        if a[key] is not None:
            cm[a['reference_grade'], grade(a[key])] += 1
            err.append(a[key]-a['reference'])
    return dict(n=len(rows), valid=int(cm.sum()), correct=int(cm.trace()),
                accuracy=cm.trace()/len(rows) if rows else None, confusion=cm.tolist(),
                mean_absolute_error=float(np.mean(np.abs(err))) if err else None,
                mean_signed_error=float(np.mean(err)) if err else None)


def summarize(rows):
    n = len(rows)
    rng = np.random.default_rng(20261205)
    summary = dict(n=n, stages={})
    for key in ['auto_all', 'manual', 'oracle_observed']:
        a, b = metrics(rows, 'original', key), metrics(rows, 'alternative', key)
        left = np.array([grade(r['original'][key]) == r['original']['reference_grade'] for r in rows])
        right = np.array([grade(r['alternative'][key]) == r['alternative']['reference_grade'] for r in rows])
        d = right.astype(float)-left
        bootstrap = np.array([d[rng.integers(n, size=n)].mean() for _ in range(4000)]) if n else []
        summary['stages'][key] = dict(original=a, alternative=b, corrected=int((~left & right).sum()),
              worsened=int((left & ~right).sum()), accuracy_change_points=float(100*d.mean()) if n else None,
              paired_night_bootstrap_95_percentile_points=(100*np.quantile(bootstrap,[.025,.975])).tolist() if n else None)
    full = sum(r['original']['full_sleep_s'] for r in rows)
    summary['coverage'] = {mode:dict(exact_manual_sleep_seconds=sum(r[mode]['exact_sleep_observed_s'] for r in rows),
        ratio=sum(r[mode]['exact_sleep_observed_s'] for r in rows)/full if full else None,
        observed_centers=sum(r[mode]['qc_observed_s'] for r in rows)/10,
        manual_events_observed=sum(r[mode]['events_observed'] for r in rows),
        model_events_on_manual_sleep=sum(r[mode]['manual_count'] for r in rows)) for mode in ('original','alternative')}
    summary['coverage']['source_manual_sleep_seconds'] = full
    summary['technical_checks'] = dict(common_respiratory_decisions_changed=sum(r['common_respiratory_decisions_changed'] for r in rows),
        common_sleep_decisions_changed=sum(r['common_sleep_decisions_changed'] for r in rows),
        max_original_replay_probability_difference=max((r['original_replay_max_probability_difference'] for r in rows),default=None),
        independent_original_replay_grade_mismatches=sum(not r['replay_grade_identical'] for r in rows),
        independent_original_replay_count_mismatches=sum(not r['replay_event_count_identical'] for r in rows),
        independent_original_replay_sleep_mismatches=sum(not r['replay_sleep_seconds_identical'] for r in rows),
        independent_original_replay_respiratory_window_decision_changes=sum(r['replay_respiratory_decisions_changed'] for r in rows),
        independent_original_replay_sleep_window_decision_changes=sum(r['replay_sleep_decisions_changed'] for r in rows))
    summary['reference_grade_counts'] = dict(Counter(str(r['original']['reference_grade']) for r in rows))
    return summary


def main():
    root = ROOT/'quality_sensitivity'
    completed = {p.stem:load(p) for p in (root/'predictions_private').glob('*.json')}
    previous = load(B/'ahi_manual_20261205/athens/v3_outputs.private.json')
    fixed = [rid for rid,v in previous.items() if all(v[k]['fixed'] for k in ('Pressure','Thermistor'))]
    assert len(fixed)==249 and set(completed)<=set(fixed)
    sample = load(root/'sample_ready.private.json')
    sample_ids = [r['record_id'] for r in sample['records']]
    out = dict(schema='predeclared_short_pressure_rail_sensitivity_v1',
        updated_utc=datetime.now(timezone.utc).isoformat(),
        fixed_expected_nights=249, completed_nights=len(completed), full_roster_complete=len(completed)==249,
        policy='Allow pressure ADC endpoint runs strictly shorter than 1 s. Preserve all device flags, other channels, edge masks, 80 s context requirement and original normalization. Original window predictions reused bit-for-bit; only added contexts are inferred.',
        sample_definition='Ten prespecified adapter/coverage audit nights, not representative of center prevalence.',
        prespecified_10=summarize([completed[rid] for rid in sample_ids if rid in completed]),
        completed_subset=summarize(list(completed.values())),
        full_roster=summarize([completed[rid] for rid in fixed]) if len(completed)==249 else None,
        warning='Completed-subset accuracy is not full-roster accuracy; diagnostic true-label results are not model performance. No training-admission rule or frozen parameter changed.',
        protocol_sha256=hashlib.sha256((ROOT/'protocol.json').read_bytes()).hexdigest(),
        inference_identity=load(root/'inference_identity.json'))
    write(root/'aggregate.json',out)
    print(json.dumps({'complete':out['full_roster_complete'],'n':out['completed_nights'],
                      'sample_original':out['prespecified_10']['stages']['auto_all']['original']['correct'],
                      'sample_alternative':out['prespecified_10']['stages']['auto_all']['alternative']['correct']}))


if __name__=='__main__':
    main()
