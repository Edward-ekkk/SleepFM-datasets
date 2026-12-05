"""Prespecified pressure-only <1 second rail-mask sensitivity, from original EDF.

No model predictions or outcome-dependent selection enter this exporter.
All individual identifiers and waveforms stay in the private source workspace.
"""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import pyedflib

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'reading'))
import audit_coverage as a


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(4 * 1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def write(path, value):
    a.commit(Path(path), value)


def band(row, prior):
    ref = prior[row['record_id']]['Pressure']
    return min(3, int(4 * ref['exact_sleep_observed_s'] / ref['full_sleep_s']))


def select(scope):
    roster_path = a.BASE / 'overnight_20261205_0420/athens/roster.json'
    assert sha(roster_path) == a.ROSTER
    rows = a.load(roster_path)['records']
    prior = a.load(a.MANUAL / 'v3_outputs.private.json')
    chosen = [r for r in rows if all(prior[r['record_id']][s]['fixed'] for s in ('Pressure', 'Thermistor'))]
    assert len(chosen) == 249
    versions = Counter(r['native_adapter'] for r in chosen)
    dominant, count = versions.most_common(1)[0]
    assert count == 243
    ordered = sorted(chosen, key=lambda r: r['record_id'])
    sample = [next(r for r in ordered if r['native_adapter'] == dominant and band(r, prior) == b) for b in range(4)]
    sample.extend(r for r in ordered if r['native_adapter'] != dominant)
    assert len(sample) == 10
    first = {r['record_id'] for r in sample}
    chosen = sample if scope == 'sample' else sample + [r for r in ordered if r['record_id'] not in first]
    root = a.BASE / 'staging/dataset/experiment_ready'
    regs = {r['record_id']: r for batch in {r['batch'] for r in rows}
            for r in map(json.loads, (root / batch / 'registry.jsonl').read_bytes().splitlines())}
    return [(r, regs[r['record_id']], prior[r['record_id']]['Pressure']) for r in chosen]


def export(task):
    row, reg, prior = task
    rid = row['record_id']
    dest = HERE / 'private' / rid
    receipt_path = dest / 'receipt.json'
    script_sha = sha(Path(__file__))
    if receipt_path.exists():
        receipt = a.load(receipt_path)
        assert receipt['exporter_sha256'] == script_sha
        for name, digest in receipt['output_sha256'].items():
            assert sha(dest / name) == digest
        return receipt
    dest.mkdir(parents=True, exist_ok=True)
    folder, meta = a.get_native(row, reg, 'Pressure', a.BASE / 'overnight_20261205_0420/athens/paired', sorted((a.BASE / 'qc').glob('PSG_AUDIO*')))
    expo = a.load(a.NATIVE / 'run/receipts' / rid / 'Pressure.exposure.json')
    assert a.member_sha(reg['source_files']) == row['source_members_sha256']
    assert sha(folder / 'native_validation.json') == expo['native_validation_sha256']
    assert sha(folder / 'signal_valid32.npy') == expo['native_mask_sha256']
    old_signal = np.load(folder / 'signal_samples32.npy', mmap_mode='r')
    old_valid = np.load(folder / 'signal_valid32.npy', mmap_mode='r')
    signal = np.array(old_signal)
    valid = np.array(old_valid)
    rml, = [x for x in reg['source_files'] if x['source_path'].lower().endswith('.rml')]
    rbytes = a.source_path(rml).read_bytes()
    assert hashlib.sha256(rbytes).hexdigest() == rml['sha256']
    root = a.ET.fromstring(rbytes)
    session, = root.findall('.//{*}Session')
    origin = datetime.fromisoformat(session.findtext('{*}RecordingStart'))
    duration = int(session.findtext('{*}Duration'))
    assert old_signal.shape == old_valid.shape == (4, duration * 32)
    config = {int(e.get('EdfSignal')): e.findtext('{*}Label') for e in root.findall('.//{*}ChannelConfig/{*}Channels/{*}Channel')}
    failures = {}
    for e in root.findall('.//{*}ScoringData/{*}Events/{*}Event'):
        if e.get('Type') == 'ChannelFail':
            index = int(e.find('{*}ChannelFail').get('EdfSignal'))
            start = Decimal(e.get('Start'))
            failures.setdefault(index, []).append((start, start + Decimal(e.get('Duration'))))
    segments = session.findall('{*}Segments/{*}Segment')
    edfs = sorted((f for f in reg['source_files'] if f['source_path'].lower().endswith('.edf')), key=lambda f: f['source_path'])
    assert len(edfs) == len(segments) == len(meta['segments'])
    counts = Counter(edf_segments=len(edfs))
    binding = []
    for edf, segment, segment_proof, channels in zip(edfs, segments, meta['segments'], meta['channels_by_segment']):
        path = a.source_path(edf)
        assert path.stat().st_size == edf['bytes']
        header, nr, record_sec, fields, sizes, raw_mem = a.edf_layout(path)
        start = datetime.fromisoformat(segment.findtext('{*}StartTime'))
        assert datetime.strptime(header[168:184].decode(), '%d.%m.%y%H.%M.%S') == start
        offset = (start - origin).total_seconds()
        length = nr * record_sec
        assert offset.is_integer() and int(length) == length == int(segment.findtext('{*}Duration'))
        offset, length = int(offset), int(length)
        assert (offset, length) == (segment_proof['offset_seconds'], segment_proof['duration_seconds'])
        proof = channels[0]
        i = proof['source_index']
        assert config[i] == 'CanFlow' and fields[0][i] == 'Flow Patient' and fields[1][i].lower() == 'pressure'
        rate = sizes[i] / record_sec
        assert rate == proof['native_fs_hz'] == 100
        bounds = np.cumsum([0] + sizes)
        raw = np.asarray(raw_mem[:, bounds[i]:bounds[i + 1]]).reshape(-1)
        digital_hash = hashlib.sha256(np.asarray(raw, dtype='<i2').tobytes()).hexdigest()
        assert digital_hash == proof['digital_int16_sha256']
        pl, ph, dl, dh = (float(fields[j][i]) for j in (3, 4, 5, 6))
        phys = (raw.astype(np.float64) - dl) * (ph - pl) / (dh - dl) + pl
        with pyedflib.EdfReader(str(path)) as independent:
            for loc in (0, len(raw) // 2, max(0, len(raw) - 64)):
                width = min(64, len(raw) - loc)
                np.testing.assert_allclose(independent.readSignal(i, loc, width), phys[loc:loc + width], rtol=1e-10, atol=1e-10)
        flags = a.source_gate(i, offset, len(raw), Decimal(100), failures)
        numeric = (raw != dl) & (raw != dh)
        old_good = numeric & flags
        old_y, old_mask, _ = a.resample(phys, old_good, rate, length * 32, oxygen=False)
        where = slice(offset * 32, (offset + length) * 32)
        assert np.array_equal(old_y, old_signal[0, where])
        assert np.array_equal(old_mask, old_valid[0, where])
        long_rail = a.long_true(raw == dl, 100) | a.long_true(raw == dh, 100)
        new_good = ~long_rail & flags
        assert np.all(~old_good | new_good)
        new_y, new_mask, _ = a.resample(phys, new_good, rate, length * 32, oxygen=False)
        assert np.array_equal(new_y, old_y)
        assert np.all(~old_mask | new_mask)
        signal[0, where] = new_y
        valid[0, where] = new_mask
        counts['native_pressure_samples_verified'] += len(raw)
        counts['native_short_rail_samples'] += int((~numeric & ~long_rail).sum())
        counts['native_long_rail_samples'] += int(long_rail.sum())
        counts['pressure32_mask_points_restored'] += int((new_mask & ~old_mask).sum())
        binding.append(dict(source_sha256=edf['sha256'], digital_pressure_sha256=digital_hash, offset_seconds=offset, duration_seconds=length))
    assert np.array_equal(signal, old_signal)
    assert np.array_equal(valid[1:], old_valid[1:])
    assert np.all(~old_valid | valid)
    starts = np.arange(900, duration - 900 - 80 + 1, 10)
    old_plan = a.contexts(old_valid.reshape(4, duration, 32).all(2), starts, 80).all(0)
    new_plan = a.contexts(valid.reshape(4, duration, 32).all(2), starts, 80).all(0)
    old_starts, new_starts = starts[old_plan], starts[new_plan]
    with np.load(a.MANUAL / 'private_v3' / (rid + '_Pressure.npz')) as prior_grid:
        assert np.array_equal(old_starts, prior_grid['starts'])
    known, sleep = a.stage_clock(root, duration)
    weights = a.weighted_intervals(sleep, starts + 40, 10) * (a.weighted_intervals(known, starts + 40, 10) == 10)
    old_sleep = int(weights[old_plan].sum())
    new_sleep = int(weights[new_plan].sum())
    assert old_sleep == prior['exact_sleep_observed_s']
    counts.update(source_manual_sleep_s=int(sleep.sum()), frozen_sleep_s=old_sleep,
                  alternative_sleep_s=new_sleep, frozen_windows=len(old_starts),
                  alternative_windows=len(new_starts), extra_windows=len(new_starts) - len(old_starts))
    payloads = {'signal_samples32.npy': signal, 'signal_valid32.npy': valid,
                'starts_frozen.npy': old_starts, 'starts_short_rail.npy': new_starts}
    for name, array in payloads.items():
        np.save(dest / name, array, allow_pickle=False)
    receipt = dict(record_id=rid, status='pass', exporter_sha256=script_sha,
                   source_members_sha256=row['source_members_sha256'], source_binding=binding,
                   old_native_directory=str(folder), source_native_folder=str(folder),
                   normalized_statistics_source=dict(physical=str(folder / 'signal_samples32.npy'), valid_mask=str(folder / 'signal_valid32.npy'), trim_each_end_seconds=900),
                   output_paths={name: str(dest / name) for name in payloads},
                   old_signal_sha256=sha(folder / 'signal_samples32.npy'),
                   old_valid_sha256=sha(folder / 'signal_valid32.npy'), old_native_validation_sha256=sha(folder / 'native_validation.json'),
                   output_sha256={name: sha(dest / name) for name in payloads},
                   policy=dict(rail_duration_cutoff_seconds=1.0, tolerated='same-endpoint runs strictly shorter than 1 second',
                               rejected='same-endpoint runs of at least 1 second', original_device_flags_preserved=True,
                               original_resampling_edges_preserved=True, companion_channels_identical=True,
                               physical_values_identical=True, old_valid_subset_of_alternative=True,
                               model_context_seconds=80, trim_each_end_seconds=900,
                               normalization='Not performed here; caller must retain original frozen-view normalization parameters.'),
                   counts=dict(counts), completed_utc=datetime.now(timezone.utc).isoformat())
    write(receipt_path, receipt)
    return receipt


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--scope', choices=('sample', 'full'), default='sample')
    parser.add_argument('--workers', type=int, default=4)
    args = parser.parse_args()
    assert 1 <= args.workers <= 4
    tasks = select(args.scope)
    results = []
    with ProcessPoolExecutor(args.workers) as pool:
        for receipt in pool.map(export, tasks):
            results.append(receipt)
            if len(results) % 10 == 0:
                print('completed', len(results), 'of', len(tasks), flush=True)
    total = sum((Counter(r['counts']) for r in results), Counter())
    summary = dict(status='pass', scope=args.scope, nights=len(results), policy=results[0]['policy'],
                   exporter_sha256=sha(Path(__file__)), counts=dict(total),
                   frozen_sleep_coverage=total['frozen_sleep_s'] / total['source_manual_sleep_s'],
                   alternative_sleep_coverage=total['alternative_sleep_s'] / total['source_manual_sleep_s'],
                   no_predictions_or_outcome_dependent_selection=True,
                   completed_utc=datetime.now(timezone.utc).isoformat())
    write(HERE / (args.scope + '_summary.json'), summary)
    write(HERE / (args.scope + '_ready.private.json'), dict(scope=args.scope, records=[dict(record_id=r['record_id'], directory=str(HERE / 'private' / r['record_id']), receipt_sha256=sha(HERE / 'private' / r['record_id'] / 'receipt.json')) for r in results]))
    print(json.dumps(summary, indent=2), flush=True)


if __name__ == '__main__':
    main()
