"""Check the internal consistency of published evidence offline. No model access."""
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent


def load(name):
    return json.loads((BASE / name).read_bytes())


def main():
    if not __debug__:
        raise RuntimeError('Keep assertions enabled')
    summary = load('SUMMARY.json')
    assert summary['strict_added'] == summary['current_strict_nights'] == 0
    assert not summary['full_dedup_complete']
    info = load('candidate_audit.json')
    assert summary['hold'] == info['status'] == 'HOLD_FINAL_VALIDATION_PENDING'
    assert info['initial_pass'] + info['prior_repaired'] + info['held'] == 1475
    rows = list(csv.DictReader((BASE / 'candidates.csv').read_text('utf8').splitlines()))
    plans = load('plan_receipts.json')
    assert len(rows) == len(plans) == info['initial_pass'] + info['prior_repaired'] == 1108
    groups = defaultdict(Counter)
    for i, (r, p) in enumerate(zip(rows, plans)):
        assert i == int(r['public_ordinal']) == p['ordinal'] and r['strict_admitted'] == '0'
        assert r['plan_check'] == p['method']
        assert len(bytes.fromhex(p['sha256'])) == 32
        for x, y in [('supervised_windows', 'supervised'), ('positive', 'positive'),
                     ('unknown', 'unknown'), ('nonoverlap_seconds', 'target_seconds'),
                     ('longest_run_seconds', 'uninterrupted_seconds')]:
            assert int(r[x]) == p[y]
        assert p['supervised'] == p['positive'] + int(r['negative']) >= 1440
        assert p['supervised'] * 10 == p['target_seconds']
        assert p['supervised'] >= 4 * p['unknown']
        gap = bool(int(r['continuity_gap_pairs']))
        alert = bool(int(r['historical_alert_pairs']))
        groups[r['dataset_id']].update(records=1, supervised=p['supervised'], positive=p['positive'],
            target_seconds=p['target_seconds'], no_positive=int(not p['positive']),
            no_original_flag=int(not gap and not alert), only_numerical_alert=int(not gap and alert),
            continuity_pending=int(gap))
    assert set(groups) == set(info['by_source'])
    for key, values in list(groups.items()) + [('total', sum(groups.values(), Counter()))]:
        expected = info['summary'] if key == 'total' else info['by_source'][key]
        assert all(expected[k] == n for k, n in values.items())
    assert Counter(t['method'] for t in plans) == info['plan_routes']
    assert sum(int(r['continuity_gap_pairs']) for r in rows) == 56
    assert sum(int(r['historical_alert_pairs']) for r in rows) == 12
    c = load('clinical.json')
    assert c['summary'] == summary['turkish']
    assert len(c['rows']) == sum(r['exact_zero'] > r['best_nonzero'] for r in c['rows']) == 33
    assert not any(r['strict_admitted'] for r in c['rows'])
    assert sum(r['events'] for r in c['rows']) == 4686
    assert sum(r['events'] for r in c['rows'] if not r['refers_to_primary']) == 37
    pulse = load('pulse.json')
    data = pulse['files']
    assert pulse['summary'] == summary['berlin']
    unique = {r['sha256']: r for r in data if r['status'] == 200}
    assert len(set(r['name'] for r in data)) == len(data) == 363
    assert len(unique) == sum(r['status'] == 200 for r in data) == 353
    for r in data:
        rep = unique[r['sha256']]
        assert rep['name'] == r['checked_as']
        assert all(r[k] == rep[k] for k in ('size','sps','first_column','second_column','starts_at_zero'))
        if r['status'] is None:
            assert r['size'] == 275 and not r['sps']
    assert sum(bool(r['first_column'] and r['second_column']) for r in data) == 351
    assert sum(not r['sps'] for r in data) == 11
    assert len(load('attachments.json')) == 5 and len(load('radar.json')['files']) == 12
    print('OK', len(rows), 'plans,', info['summary']['supervised'], 'windows, 33 EDF/XML pairs,',
          len(unique), 'unique OSF hashes. Counted admissions: 0')


if __name__ == '__main__':
    main()
