"""Reconcile the original UCDDB pilot windows with current event-only labels.

Offline: python ucddb_compare.py
From actual files: python ucddb_compare.py --ucddb ORIGINAL_FOLDER --dataset DATASET_FOLDER
Use PhysioNet v1.0.0 .rec, _respevt.txt and _stage.txt and the project's LFS plans.
No change to current model admission. The original signal QC mask is held fixed.
"""
import argparse
import csv
from collections import Counter
from hashlib import sha256
import io
import json
from pathlib import Path
import re

BASE = Path(__file__).resolve().parent


def seconds(clock):
    h, m, s = map(int, clock.split(':'))
    return h * 3600 + m * 60 + s


def replay(entry, start_time, labels, stage, body):
    import numpy as np
    assert sha256(labels).hexdigest() == entry['event_hash']
    assert sha256(stage).hexdigest() == entry['stage_hash']
    assert sha256(body).hexdigest() == entry['plan_hash']
    n = entry['seconds']
    positive = np.zeros(n, bool)
    pb, uncertain = np.zeros(n, bool), np.zeros(n, bool)
    masked = scored = rollover = 0
    for line in labels.decode('latin1').splitlines():
        if not re.match(r'^\d{2}:\d{2}:\d{2}', line):
            continue
        time = seconds(line[:8])
        rollover += int(time < start_time)
        first = (time - start_time) % 86400
        last = first + int(line[28:36].strip())
        assert 0 <= first < last <= n
        typ = line[10:19].strip()
        if typ in ('PB EVENT', 'POSSIBLE'):
            target = pb if typ == 'PB EVENT' else uncertain
            target[first:last] = True
            masked += 1
        else:
            assert re.fullmatch(r'(?:APNEA|HYP)-[COM]', typ)
            positive[first:last] = True
            scored += 1
    assert scored == entry['stats']['native_events'] and masked == entry['stats']['masked_intervals']
    assert rollover == entry['stats']['midnight_events']
    stages = np.loadtxt(io.BytesIO(stage), dtype=int, ndmin=1)
    # This alignment is only used to replicate the previous pilot filter.
    stage_mask = np.zeros(n, bool)
    ok = np.repeat((stages >= 0) & (stages <= 5), 30)[:n]
    stage_mask[:len(ok)] = ok
    with np.load(io.BytesIO(body), allow_pickle=False) as p:
        x = p['input_starts_seconds'].astype('int64')
        assert np.all((x >= 900) & (x + 80 <= n - 900) & (x % 10 == 0))
        assert (np.diff(x) > 0).all()
        center = x[:, None] + np.arange(40, 50)
        m = ~(pb | uncertain)[center]
        old = m.any(axis=1) & stage_mask[center].any(axis=1)
        new = m.all(axis=1)
        # Here all event boundaries are integer seconds. Five consecutive
        # positive seconds are equivalent to the frozen 160-sample rule.
        y = positive[center]
        hit = np.logical_or.reduce([y[:, j:j + 5].all(axis=1) for j in range(6)])
        assert np.array_equal(p['center_event_all_known'], new)
        assert np.array_equal(p['respiratory_target'], np.where(new, hit.astype(int), -1))
    lost = old & ~new
    a = pb[center].any(axis=1)
    b = uncertain[center].any(axis=1)
    masks = dict(legacy=old, current=new, both=old & new, removed=lost, restored=new & ~old,
                 neither=~old & ~new, positive=new & hit, removed_pb_only=lost & a & ~b,
                 removed_possible_only=lost & ~a & b, removed_both=lost & a & b,
                 all_unknown=~m.any(axis=1), partial_event_labels=m.any(axis=1) & ~new)
    assert all(entry['stats'][k] == int(v.sum()) for k, v in masks.items())
    assert entry['stats']['inference'] == len(x)


def audit(raw=None, dataset=None):
    if not __debug__:
        raise RuntimeError('Enable Python assertions')
    report = json.loads((BASE / 'ucddb_compare.json').read_bytes())
    rows = list(csv.DictReader((BASE / 'candidates.csv').read_text('utf8').splitlines()))
    if raw is not None:
        registry = list(map(json.loads, (dataset / 'experiment_ready/training_ready_v2/registry.jsonl')
                            .read_text(encoding='utf8').splitlines()))
    assert {r['ordinal'] for r in report['rows']} == {i for i, r in enumerate(rows) if r['dataset_id'] == 'UCDDB'}
    total = Counter()
    for r in report['rows']:
        i = r['ordinal']
        cur = r['stats']
        header = r['header']
        assert header['sample_count_matches'] and header['reference_start_matches']
        assert header['hz'] == [8] * 4 and header['labels'] == ['Flow','SpO2','ribcage','abdo']
        assert cur['current'] == int(rows[i]['supervised_windows']) == cur['both'] + cur['restored']
        assert cur['positive'] == int(rows[i]['positive'])
        assert cur['legacy'] == cur['both'] + cur['removed']
        assert cur['inference'] == cur['legacy'] + cur['restored'] + cur['neither']
        assert cur['removed'] == cur['removed_pb_only'] + cur['removed_possible_only'] + cur['removed_both']
        total.update(cur)
        if raw is not None:
            reg = registry[i]
            key = reg['record_id']
            assert reg['dataset_id'] == 'UCDDB' and re.fullmatch(r'ucddb\d{3}', key)
            source = (raw / (key + '.rec')).read_bytes()
            assert sha256(source).hexdigest() == r['edf_hash']
            clock = seconds(source[176:184].decode().replace('.', ':'))
            plan = (dataset / reg['source_plan_path']).resolve()
            assert plan.is_relative_to(dataset.resolve())
            replay(r, clock, (raw / (key + '_respevt.txt')).read_bytes(),
                   (raw / (key + '_stage.txt')).read_bytes(), plan.read_bytes())
    assert dict(total) == report['totals']
    print(total['records'], 'UCDDB plans,', total['legacy'], 'pilot,',
          total['current'], 'event supervision,', total['positive'], 'positive')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--ucddb', type=Path)
    parser.add_argument('--dataset', type=Path)
    args = parser.parse_args()
    if (args.ucddb is None) != (args.dataset is None):
        parser.error('Provide both directories or neither')
    audit(args.ucddb, args.dataset)
