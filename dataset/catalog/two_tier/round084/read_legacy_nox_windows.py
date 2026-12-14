"""Count positive-only Nox PG targets using the public frozen TimeBase window code.

Usage: python read_legacy_nox_windows.py nox_legacy_public.json REPO/dataset summary.json
Reads public native bytes in memory. Only aggregate results are written to disk.
"""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'round083'))
from read_legacy_nox import LEADS, download, list_folder
from read_legacy_nox_events import TICKS, get_manual, read_blocks, selected


REFERENCE = {
    'experiment_ready/common.py': 'c1e455001e530b3150d2fe094ecf2b483537e9a4345843125a7f70279869fb89',
    'experiment_ready/additional_v1/build_sources.py': 'f71f78de6b31c48360b992ddb8c5d07a9ab94586cc18cfd1128a2782e3623a13',
    'experiment_ready/remaining_v1/build_sources.py': '05f2c1cbf8fa2fb9f64dfd60a40bb8ba9d748107fb71c8cbb1bf55b8cd44873e',
}
GRID_TICKS = TICKS // 32
CHANNEL_FILES = (LEADS[0], LEADS[3], LEADS[1], LEADS[2])
POSITIVE_TYPES = {'apnea-central', 'apnea-mixed', 'apnea-obstructive', 'apnea', 'hypopnea'}


def pinned_helpers(dataset):
    for path, expected in REFERENCE.items():
        data = (dataset / path).read_bytes().replace(b'\r\n', b'\n')
        if sha256(data).hexdigest() != expected:
            raise ValueError(f'TimeBase module differs from locked release: {path}')
    sys.path.insert(0, str(dataset.resolve()))
    from experiment_ready import common
    from experiment_ready.additional_v1.build_sources import normalization
    from experiment_ready.remaining_v1.build_sources import resample
    return common, normalization, resample


def revisions(raw):
    """One separate manual-positive set per non-deleted revision, including empty ones."""
    db = sqlite3.connect(':memory:')
    try:
        db.deserialize(raw)
        db.execute('pragma query_only=1')
        groups = {key: set() for key, in db.execute(
            'select id from scoring_revision where coalesce(is_deleted,0)=0')}
        rows = db.execute("""
            select distinct r.id, lower(m.type), m.starts_at, m.ends_at
            from scoring_revision r
            join scoring_revision_to_key l on l.revision_id=r.id
            join scoring_key k on k.id=l.key_id
            join scoring_marker m on m.key_id=k.id
            where coalesce(r.is_deleted,0)=0 and lower(k.type)='manual'
              and coalesce(m.is_deleted,0)=0 and m.ends_at>m.starts_at
        """)
        for rid, event, start, end in rows:
            if event in POSITIVE_TYPES:
                groups[rid].add((event, int(start), int(end)))
        return list(groups.values())
    finally:
        db.close()


def on_grid(blocks, anchor, samples, oxygen, resample):
    """Resample each continuous block separately and place it on the database clock."""
    grid = np.full(samples, np.nan, dtype=np.float32)
    valid = np.zeros(samples, dtype=bool)
    prior_end = 0
    for block in sorted(blocks, key=lambda item: item['start']):
        rate = block['hz']
        values = block['values']
        offset_ticks = block['start'] - anchor
        first = max(0, -(-offset_ticks // GRID_TICKS))
        # Choose a generous upper bound then clip using the native sample index.
        stop = min(samples, first + int(np.ceil(len(values) * 32 / rate)) + 1)
        if first >= stop:
            continue
        if first < prior_end:
            raise ValueError('Overlapping native blocks require separate adjudication')
        indices = np.arange(first, stop, dtype=np.int64)
        elapsed_ticks = indices * GRID_TICKS - offset_ticks
        if oxygen:
            # Use the measured native rate; do not silently round it to 3 Hz.
            index = np.floor(elapsed_ticks.astype(np.float64) * rate / TICKS).astype(np.int64)
            inside = (index >= 0) & (index < len(values))
            dest = indices[inside]
            physical = values[index[inside]]
            grid[dest] = physical
            valid[dest] = np.isfinite(physical) & (physical > 0) & (physical <= 100)
        else:
            if rate not in (20, 200):
                raise ValueError('Unexpected respiratory rate in frozen input')
            good = np.isfinite(values)
            rails = np.array([-32768, 32767]) * block['scale'] + block['offset']
            good &= (values != rails[0]) & (values != rails[1])
            size = len(values) * 32 // int(rate)
            wave, ok, _ = resample(values, good, rate, size)
            # Respiratory FIR produces a 32 Hz block-local grid. Linear fractional
            # delay places it on the DB grid; both bracketing samples must be valid.
            left, remainder = np.divmod(elapsed_ticks, GRID_TICKS)
            right = left + (remainder != 0)
            inside = (left >= 0) & (right < len(wave))
            dest, lo, hi = indices[inside], left[inside], right[inside]
            fraction = remainder[inside] / GRID_TICKS
            grid[dest] = wave[lo] * (1 - fraction) + wave[hi] * fraction
            valid[dest] = ok[lo] & ok[hi] & np.isfinite(grid[dest])
        if len(dest):
            prior_end = int(dest[-1]) + 1
    return grid, valid


def checked_original(files, name, expected):
    data = download(files[name])
    if sha256(data).hexdigest() != expected:
        raise ValueError(f'Source checksum mismatch: {name}')
    return data


def known_positive_targets(events, anchor, samples, starts, common):
    # Raster index i is covered iff start <= anchor+i*(1/32 s) < end.
    # Integer ticks avoid rounding an event across a 32 Hz grid boundary.
    known = np.zeros(samples, dtype=bool)
    for _, start, end in events:
        left = max(0, -(-(start - anchor) // GRID_TICKS))
        right = min(samples, -(-(end - anchor) // GRID_TICKS))
        if right > left:
            known[left:right] = True
    n_seconds = samples // common.FS
    plan = common.make_targets(starts, known, known.reshape(n_seconds, common.FS).all(axis=1),
                               np.full(n_seconds, -1, dtype=np.int8), precise_unknown_samples=~known)
    labels = plan['respiratory_target']
    if not np.isin(labels, (-1, 1)).all():
        raise AssertionError('Unscored samples became a negative label')
    return frozenset(starts[labels == 1].tolist())


def review(row, helpers):
    common, normalize, resample = helpers
    files = list_folder(row['provider_url'])[2]
    db = checked_original(files, 'data.ndb', row['scoring_db']['sha256'])
    (anchor, end), manual, _ = get_manual(db)
    groups = revisions(db)
    if set(manual) != set.union(*groups):
        raise ValueError('Some manual respiratory labels are outside the mapped revisions or vocabulary')
    samples = ((end - anchor) // TICKS) * common.FS

    def read_channel(name):
        source = row['native_leads'][name]
        if source['format'] != 'Int16':
            raise ValueError('Unconfirmed digital-range assumption')
        raw = checked_original(files, name, source['sha256'])
        return on_grid(read_blocks(raw), anchor, samples, name == 'spo2.ndf', resample)

    with ThreadPoolExecutor(max_workers=2) as pool:
        channels = list(pool.map(read_channel, CHANNEL_FILES))
    wave = np.stack([x for x, _ in channels])
    valid = np.stack([v for _, v in channels])
    del channels
    norm, valid_seconds, _ = normalize(wave, valid)
    starts, _ = common.strict_starts(valid_seconds, norm)
    if not np.all(np.isfinite(norm[:, starts[:1] * 32])):
        raise ValueError('Context index is invalid')
    grids = []
    counts = Counter()
    by_labels = {}
    for events in groups:
        key = frozenset(events)
        if key not in by_labels:
            by_labels[key] = known_positive_targets(events, anchor, samples, starts, common)
        positive = by_labels[key]
        grids.append(positive)
        counts[len(events), len(positive)] += 1
    return {
        'source_group': row['label'], 'provider_url': row['provider_url'],
        'database_sha256': row['scoring_db']['sha256'], 'manual_intervals_across_revisions': len(set(manual)),
        'signal_valid_contexts_before_label_filter': len(starts),
        'revisions': [{'unique_manual_intervals': n, 'positive_10s_targets': pos, 'number_of_revisions': num}
                      for (n, pos), num in sorted(counts.items())],
        'positive_target_positions_in_any_single_revision_deduplicated': len(frozenset.union(*grids)),
        'positive_target_positions_in_every_non_deleted_revision': len(frozenset.intersection(*grids)),
        'whole_night_eligible': False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source_receipt', type=Path)
    parser.add_argument('dataset_root', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    helpers = pinned_helpers(args.dataset_root)
    records = selected(json.loads(args.source_receipt.read_bytes()))
    summary = {
        'scope': 'positive-only window counts in three deduplicated recording groups, with separate scoring revisions',
        'reference_modules_sha256_lf': REFERENCE, 'target_geometry': helpers[0].GEOMETRY,
        'grid_origin': 'scoring database RecordingStart for each recording group, including multi-session files; no per-night reset or gap filling',
        'signal_qc': 'four finite channels; oxygen in (0,100] zero-order held; respiratory Int16 endpoints excluded, pinned polyphase FIR mask with two-second edge guard per block; fractional block start aligned to DB grid with both bracketing samples valid; no independent Nox artifact annotations applied',
        'source_normalization': 'pinned record_robust95_v1 over jointly valid, retained samples; oxygen fraction; pinned strict_starts',
        'label_scope': 'manual apnea/hypopnea from the same non-deleted revision; positive only when all 320 central sample times are known positive; every other center remains unknown',
        'cross_revision_union_scope': 'union of target positions that independently pass at least one revision; never sum revisions or join events across them to create a new label',
        'excluded_uses': ['whole-night negatives', 'AHI', 'specificity', 'independent record admission'],
        'recording_groups': [review(r, helpers) for r in records],
    }
    args.output.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n', encoding='utf8')


if __name__ == '__main__':
    main()
