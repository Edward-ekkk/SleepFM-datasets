"""CPU-only replay of 249 paired Athens nights and 993 MGH nights."""
import argparse
import json
from pathlib import Path
from time import monotonic

import numpy as np

from window_attribution import DEFAULT_RELEASE, analyze_arrays, load_frozen_release, sha, summarize

BASE = Path('/mnt/data2/home_yimiao_store/sleep_public_event2000_20261130')
MODES = ('Pressure', 'Thermistor')
POS = {'resp_centralapnea', 'resp_obstructiveapnea', 'resp_mixedapnea', 'resp_hypopnea'}


def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix+'.tmp')
    tmp.write_text(json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False)+'\n')
    tmp.replace(path)


def load(path):
    return json.loads(path.read_bytes())


def common_arguments(z, mode):
    if mode == 'athens':
        return [z[k] for k in ('starts', 'resp', 'sleep', 'manual_s', 'known_s', 'onsets', 'ends', 'duration', 'ref_tst')]
    return [z[k] for k in ('starts', 'rprob', 'sprob', 'sleep', 'known', 'onsets', 'ends', 'duration', 'full_sleep')]


def athens(args, decode, target_fn, identity):
    prev = args.base/'ahi_manual_20261205/athens'
    native = args.base/'overnight_20261205_0420/athens_native/run'
    old = load(prev/'v3_outputs.private.json')
    jobs = []
    for file in sorted((prev/'private_v3').glob('*_Pressure.npz')):
        with np.load(file) as z:
            if not bool(z['fixed']): continue
        jobs.append(file.name[:-len('_Pressure.npz')])
    assert len(jobs) == 249
    all_rows = {m: [] for m in MODES}
    for ix, rid in enumerate(jobs[:args.limit], 1):
        label_file = native/'private'/rid/'labels.npz'
        scope = load(native/'receipts'/rid/'scope.json')
        assert sha(label_file) == scope['private_labels_sha256']
        with np.load(label_file) as lab:
            available, labels = lab['starts'], lab['targets']
        for mode in MODES:
            file = prev/'private_v3'/(rid+'_'+mode+'.npz')
            with np.load(file) as z:
                assert bool(z['fixed'])
                index = np.searchsorted(available, z['starts'])
                assert np.array_equal(available[index], z['starts'])
                row = analyze_arrays(*common_arguments(z, 'athens'), labels[index], decode=decode, target_fn=target_fn)
                assert row['automatic_replay']['count'] == int(z['auto_count'])
                assert row['automatic_replay']['sleep_seconds'] == float(z['auto_tst'])
                assert row['grade']['automatic'] == int(z['auto_grade'])
            prior = old[rid][mode]
            assert row['original_manual_replay']['count'] == prior['manual_count']
            assert row['original_manual_replay']['sleep_seconds'] == prior['manual_sleep_s']
            assert np.isclose(row['ahi']['manual_sleep_previous'], prior['manual'])
            row['binding'] = dict(cache_sha256=sha(file), registered_label_sha256=sha(label_file),
                                  source_members_sha256=scope['source_members_sha256'],
                                  previous_manual_diagnostic_sha256=sha(prev/'v3_outputs.private.json'))
            row['record_id'], row['view'] = rid, mode
            write(args.output/'private/athens'/(rid+'_'+mode+'.json'), row)
            all_rows[mode].append(row)
        if ix % 25 == 0 or ix == min(len(jobs), args.limit):
            print('Athens', ix, flush=True)
    result = dict(dataset='Athens PSG-Audio', expected_paired_nights=249,
                  frozen=identity, views={m: summarize(rows) for m, rows in all_rows.items()})
    if args.limit >= 249:
        assert [result['views'][m]['readouts']['automatic']['correct'] for m in MODES] == [168, 171]
        assert [result['views'][m]['readouts']['manual_sleep_previous']['correct'] for m in MODES] == [164, 172]
    write(args.output/'athens_aggregate.json', result)


def mgh(args, decode, target_fn, identity):
    prev = args.base/'ahi_manual_20261205/mgh'
    ds = args.base/'staging/dataset'
    old = {r['rid']: r for r in map(json.loads, (args.base/'ahi_external_20261205/mgh/mgh_records.private.jsonl').read_bytes().splitlines())}
    jobs = []
    for batch in sorted((ds/'experiment_ready').glob('event2000_physionet_b*')):
        for r in map(json.loads, (batch/'inference_registry.jsonl').read_bytes().splitlines()):
            jobs.append((r, batch/'source_intervals/PHYSIONET_2018'/(r['record_id']+'.jsonl')))
    assert len(jobs) == len(old) == 993
    all_rows = []
    for ix, (reg, event_file) in enumerate(jobs[:args.limit], 1):
        rid = reg['record_id']
        file = prev/'private'/(rid+'.npz')
        plan_file = ds/reg['plan_path']
        assert sha(plan_file) == reg['plan_sha256']
        assert sha(event_file) == reg['source_intervals_sha256']
        events = [json.loads(line) for line in event_file.read_bytes().splitlines() if line.strip()]
        pairs = np.array(sorted((e['onset_sample200']/200, e['end_sample200']/200) for e in events if e['native_type'] in POS), float).reshape(-1, 2)
        with np.load(plan_file) as plan, np.load(file) as z:
            assert np.array_equal(z['starts'], plan['input_starts_seconds'])
            assert np.array_equal(z['onsets'], pairs[:, 0]) and np.array_equal(z['ends'], pairs[:, 1])
            row = analyze_arrays(*common_arguments(z, 'mgh'), plan['v0_respiratory_target'], decode=decode,
                                 target_fn=target_fn, reference_ahi=old[rid]['ref']['ahi'])
        baseline = old[rid]
        prior = load(prev/'private_diagnostics'/(rid+'.json'))
        assert row['automatic_replay']['count'] == baseline['pred']['predicted_event_count']
        assert row['automatic_replay']['sleep_seconds'] == baseline['pred']['predicted_sleep_seconds']
        assert row['grade']['automatic'] == baseline['pred']['original_grade']
        assert row['original_manual_replay']['count'] == prior['manual_count']
        assert row['original_manual_replay']['sleep_seconds'] == prior['manual_sleep_s']
        assert np.isclose(row['ahi']['manual_sleep_previous'], prior['manual'])
        row['binding'] = dict(cache_sha256=sha(file), registered_plan_sha256=sha(plan_file),
                              source_intervals_sha256=sha(event_file), source_files_sha256=reg['source_file_sha256'])
        row['record_id'], row['view'] = rid, 'Airflow'
        write(args.output/'private/mgh'/(rid+'.json'), row)
        all_rows.append(row)
        if ix % 100 == 0 or ix == min(len(jobs), args.limit):
            print('MGH', ix, flush=True)
    result = dict(dataset='MGH PhysioNet 2018', expected_nights=993, frozen=identity, all=summarize(all_rows))
    subgroup = [r for r in all_rows if r['reference_grade'] == 2 and r['grade']['automatic'] == r['grade']['manual_sleep_previous'] == 3]
    result['previous_185_persistently_upclassified'] = summarize(subgroup)
    if args.limit >= 993:
        assert result['all']['readouts']['automatic']['correct'] == 503
        assert result['all']['readouts']['manual_sleep_previous']['correct'] == 555
        assert len(subgroup) == 185
    write(args.output/'mgh_aggregate.json', result)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--base', type=Path, default=BASE)
    p.add_argument('--output', type=Path, default=BASE/'ahi_attribution_20261205/window_oracle')
    p.add_argument('--release', type=Path, default=DEFAULT_RELEASE)
    p.add_argument('--dataset', choices=['athens', 'mgh', 'both'], default='both')
    p.add_argument('--limit', type=int, default=1000000)
    args = p.parse_args()
    decode, target_fn, identity = load_frozen_release(args.release)
    t0 = monotonic()
    for name, fn in [('athens', athens), ('mgh', mgh)]:
        if args.dataset in ('both', name): fn(args, decode, target_fn, identity)
    write(args.output/'run_receipt.json', dict(status='complete', dataset=args.dataset, limit=args.limit,
          seconds=monotonic()-t0, script_sha256=sha(__file__),
          core_sha256=sha(Path(__file__).with_name('window_attribution.py')), frozen=identity))


if __name__ == '__main__': main()
