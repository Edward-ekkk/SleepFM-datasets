"""Prepare small exact targets/plans from published files, with no admission.

Run from repository root:
  python -m dataset.experiment_ready.prepare --root dataset

Writes only experiment_ready/plans/*.npz and provisional metadata. It never
writes registry.jsonl, assigns a split, reads private raw files, or changes
normalized source waveforms. Final source-clock and duplicate admission is a
separate hash-bound registry decision. Existing normalized x is used as-is: no
second resampling, robust95 normalization, SpO2 division, or900s trim.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path
import numpy as np

try:
    from .common import (PROTOCOL, PLAN_SCHEMA, CHANNELS, GEOMETRY, FS, ISLEEPS_POSITIVE_NAMES,
                         require, sha, rows, relative_path, raster_positive, strict_starts, make_targets)
except ImportError:
    from common import (PROTOCOL, PLAN_SCHEMA, CHANNELS, GEOMETRY, FS, ISLEEPS_POSITIVE_NAMES,
                        require, sha, rows, relative_path, raster_positive, strict_starts, make_targets)


def candidates(root):
    originals = {r['record_id']: r for r in rows(root / 'catalog/records_UCDDB.jsonl')}
    for row in rows(root / 'catalog/prepared_UCDDB.jsonl'):
        if not row.get('experiment_ready_for_current_four_channel_pilot'):
            continue
        rid = row['record_id']
        yield {'dataset_id': 'UCDDB', 'record_id': rid, 'person_group_id': 'UCDDB:' + rid,
               'signal_npz_path': row['derived_path'], 'signal_npz_sha256': row['derived_sha256'],
               'source_recording_seconds': originals[rid]['duration_seconds'],
               'source_catalog': 'catalog/prepared_UCDDB.jsonl',
               'source_record_catalog': 'catalog/records_UCDDB.jsonl',
               'event_catalog': 'catalog/events_UCDDB.jsonl',
               'normalization_description': row['normalization'],
               'flow_source': 'Flow; source-documented oronasal thermistor; stored8Hz',
               'native_event_scope': 'Legacy native apnea/hypopnea; uncertain/non-AHI intervals masked; not AHI3A',
               'manual_sleep_origin_caveat': 'Stage row i provisionally starts30*i seconds from PSG start; independent origin must be admitted separately'}
    for row in rows(root / 'catalog/records_isleeps_combined.jsonl'):
        if not row.get('experiment_ready'):
            continue
        rid, adapter = row['record_id'], row['adapter']
        require(row.get('person_group_id') == rid, 'CANONICAL_PERSON_REVIEW_REQUIRED:' + rid)
        require(row['four_channel_mapping']['Flow'] == 'Flow Th', 'THERMAL_FLOW_TH_REQUIRED:' + rid)
        yield {'dataset_id': 'isleeps_combined', 'record_id': rid, 'person_group_id': 'iSLEEPS:' + rid,
               'signal_npz_path': adapter.get('derived_relative_path', adapter['derived_npz']),
               'signal_npz_sha256': adapter['derived_sha256'],
               'source_recording_seconds': row['duration_seconds'],
               'source_catalog': 'catalog/records_isleeps_combined.jsonl',
               'source_record_catalog': 'catalog/records_isleeps_combined.jsonl',
               'event_catalog': 'catalog/events_isleeps_combined.jsonl',
               'normalization_description': adapter['normalization'],
               'flow_source': 'Flow Th thermal channel; not the separate Pressure Flow',
               'native_event_scope': 'Six native apnea/hypopnea names; supervision restricted to original known-sleep/non-Body event mask; wake is unknown, not negative',
               'manual_sleep_origin_caveat': 'Existing source-relative XLSX/EDF alignment requires separate source-clock admission'}


def source_rasters(candidate, events, sample_count):
    """Use audited integer endpoints; never re-ceil imprecise Excel floats.

    Source audit obtains relative times from raw Decimal XLSX values and applies
    its source-supported2us near-grid representation tolerance. Its explicit
    start_sample32/end_sample32 are authoritative. Old float catalogs are not
    accepted as an exact target source.
    """
    positive = np.zeros(sample_count, np.uint8)
    uncertain = np.zeros(sample_count, bool)
    changed, clipped = [], []
    for event in events:
        identity = event['event_id']
        require(event['dataset_id'] == candidate['dataset_id'] and event['record_id'] == candidate['record_id'],
                'AUDITED_EVENT_RECORD_ID_MISMATCH')
        require(event.get('source_interval_status') == 'ready', 'SOURCE_INTERVAL_NOT_AUDITED:' + identity)
        is_positive = event['apnea_hypopnea_positive']
        require(isinstance(is_positive, bool) and isinstance(event['uncertain_interval_mask'], bool),
                'EXPLICIT_SOURCE_EVENT_QUALIFICATION_REQUIRED')
        if candidate['dataset_id'] == 'isleeps_combined':
            name = event['event_name'].strip().lower()
            require(is_positive == (name in ISLEEPS_POSITIVE_NAMES), 'SIX_TYPE_SOURCE_MAPPING_CONFLICT:' + identity)
        if is_positive != event['old_catalog_positive']:
            changed.append({'event_id': identity, 'event_name': event['event_name'],
                            'old_positive': event['old_catalog_positive'], 'native_current_window_positive': is_positive})
        a, b = event['start_sample32'], event['end_sample32']
        require(type(a) is int and type(b) is int and b > a, 'AUDITED_32HZ_INTEGER_INTERVAL_REQUIRED:' + identity)
        if a < 0 or b > sample_count:
            clipped.append(identity)
        a, b = max(0, min(sample_count, a)), max(0, min(sample_count, b))
        if is_positive:
            positive[a:b] = 1
        if event['uncertain_interval_mask']:
            uncertain[a:b] = True
    return positive, uncertain, changed, clipped


def prepare_record(root, candidate, events, pins, source_audit):
    path = relative_path(root, candidate['signal_npz_path'])
    require(path.is_file(), 'PUBLISHED_SIGNAL_NPZ_MISSING:' + candidate['record_id'])
    require(sha(path) == candidate['signal_npz_sha256'], 'SOURCE_NPZ_HASH_MISMATCH')
    require(source_audit['dataset_id'] == candidate['dataset_id'] and source_audit['record_id'] == candidate['record_id'],
            'SOURCE_AUDIT_RECORD_MISMATCH')
    require(source_audit['derived_label_verification']['derived_sha256'] == candidate['signal_npz_sha256'],
            'SOURCE_AUDIT_DERIVED_SIGNAL_BINDING_CHANGED')
    with np.load(path, allow_pickle=False) as z:
        x, valid = z['x'], z['signal_valid_1s']
        if candidate['dataset_id'] == 'UCDDB':
            require(int(z['sampling_hz']) == FS and tuple(z['channel_names'].tolist()) == CHANNELS,
                    'UCD_CHANNEL_GEOMETRY_CHANGED')
            means, stds = z['normalization_mean'], z['normalization_std']
            require(means.shape == stds.shape == (4,) and np.isfinite(means).all()
                    and np.isfinite(stds).all() and (stds > 0).all(), 'INVALID_UCD_NORMALIZATION')
            require(means[1] == 0 and stds[1] == 1, 'UCD_SPO2_MOMENTS_CHANGED')
            event_known, sleep = z['y_event'] >= 0, z['y_sleep'].copy()
        else:
            meta = json.loads(str(z['metadata_json']))
            require(meta['fs'] == FS and tuple(meta['channels']) == CHANNELS, 'ISLEEPS_CHANNEL_GEOMETRY_CHANGED')
            require(meta['normalization']['method'] == 'record_robust95_v1'
                    and meta['source_signal_already_trimmed'] is False, 'ISLEEPS_NORMALIZATION_OR_CLOCK_CHANGED')
            event_known, sleep = z['event'] >= 0, z['sleep'].copy()
        starts, joint = strict_starts(valid, x)
        n = x.shape[1] // FS
        require(abs(float(candidate['source_recording_seconds']) - n) < 1.001,
                'SOURCE_RECORD_DURATION_DIFFERS_FROM_DERIVED_CLOCK')
        require(len(starts) > 0, 'NO_STRICT_SIGNAL_WINDOWS')
        require(event_known.shape == sleep.shape == (n,), 'SOURCE_TARGET_CLOCK_CHANGED')
        event_known &= joint
        sleep[~joint] = -1
        raster, uncertain_samples, changed, clipped = source_rasters(candidate, events, x.shape[1])
        require(sum(e['apnea_hypopnea_positive'] for e in events) == source_audit['native_event_positive_count'],
                'SOURCE_EVENT_CATALOG_INCOMPLETE_OR_POSITIVE_COUNT_CHANGED')
        plan = make_targets(starts, raster, event_known, sleep, precise_unknown_samples=uncertain_samples)
    provenance = {'schema': PLAN_SCHEMA, 'protocol': PROTOCOL, 'dataset_id': candidate['dataset_id'],
                  'record_id': candidate['record_id'], 'person_group_id': candidate['person_group_id'],
                  'input_geometry': GEOMETRY, 'signal_npz_sha256': candidate['signal_npz_sha256'],
                  'source_catalog_pins': pins, 'extra_event_clock_offset_applied_seconds': 0,
                  'event_raster': 'source-audited start_sample32:end_sample32 integer half-open bounds; no repeat float quantization',
                  'source_precision_policy': 'Raw-source Decimal relative time; upstream source-supported2us nearest32Hz-grid tolerance; all other endpoints retain source precision',
                  'positive_names_iSLEEPS': sorted(ISLEEPS_POSITIVE_NAMES),
                  'positive_mapping_corrections': changed, 'out_of_record_source_event_ids': clipped,
                  'known_mask': 'published source event>=0 mask AND no source-audited uncertain sample anywhere in center; one-second positives/anchors are not used',
                  'manual_sleep_is_provisional_until_separate_admission': True}
    plan['metadata_json'] = np.array(json.dumps(provenance, sort_keys=True, separators=(',', ':')))
    digest = sha(path)[:12] + '_' + hashlib_value(provenance)[:12]
    out = root / 'experiment_ready/plans' / candidate['dataset_id'] / (candidate['record_id'] + '.' + digest + '.npz')
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        with np.load(out, allow_pickle=False) as old:
            require(set(old.files) == set(plan) and all(np.array_equal(old[k], v) for k, v in plan.items()),
                    'EXISTING_IMMUTABLE_PLAN_DIFFERS')
    else:
        with out.open('xb') as stream:
            np.savez_compressed(stream, **plan)
    target = plan['respiratory_target']
    return dict(candidate, protocol=PROTOCOL, registry_state='PROVISIONAL', canonical_record_id=candidate['record_id'],
                input_geometry=GEOMETRY,
                signal_duration_seconds=n, signal_shape=[4, n * FS], normalized_source_x_reused_without_change=True,
                source_catalog_pins=pins, plan_path=out.relative_to(root).as_posix(), plan_sha256=sha(out),
                inference_windows=len(starts), supervised_windows=int((target >= 0).sum()),
                class_counts=[int((target == k).sum()) for k in (0, 1)], unknown_center_windows=int((target < 0).sum()),
                candidate_manual_sleep_known_center_windows=int(plan['center_manual_sleep_known'].all(axis=1).sum()),
                inference_ready=False, event_training_ready=False, manual_sleep_ahi_ready=False,
                hold_reasons=['await_final_source_clock_and_duplicate_admission'], admission_evidence=[],
                positive_mapping_corrections=changed, out_of_record_source_event_ids=clipped,
                source_event_training_status=source_audit['event_training_status'],
                source_manual_tst_status=source_audit['manual_tst_status'],
                extra_event_clock_offset_applied_seconds=0,
                clinical_ahi3a_equivalence_confirmed=False, split_assignment=None)


def hashlib_value(value):
    import hashlib
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--source-events', default='experiment_ready/evidence/source_events.jsonl',
                        help='Dataset-relative audited events with explicit32Hz integer bounds')
    parser.add_argument('--source-records', default='experiment_ready/evidence/source_records.jsonl',
                        help='Dataset-relative per-record source-clock audit')
    args = parser.parse_args()
    root = args.root.resolve()
    selected = list(candidates(root))
    audits = {(r['dataset_id'], r['record_id']): r for r in rows(relative_path(root, args.source_records))}
    for candidate in selected:
        candidate['legacy_event_catalog'] = candidate['event_catalog']
        candidate['event_catalog'] = args.source_events
        candidate['source_audit_registry'] = args.source_records
    require(len({(r['dataset_id'], r['record_id']) for r in selected}) == len(selected), 'DUPLICATE_CANDIDATE_RECORD')
    by_file, hashes = {}, {}
    for filename in sorted({r['event_catalog'] for r in selected}):
        grouped = defaultdict(list)
        for row in rows(relative_path(root, filename)):
            grouped[(row['dataset_id'], row['record_id'])].append(row)
        by_file[filename] = grouped
    output = []
    for i, row in enumerate(selected, 1):
        files = sorted({row['source_catalog'], row['source_record_catalog'], row['legacy_event_catalog'],
                        row['event_catalog'], row['source_audit_registry']})
        for filename in files:
            if filename not in hashes:
                hashes[filename] = sha(relative_path(root, filename))
        key = (row['dataset_id'], row['record_id'])
        require(key in audits, 'RECORD_NOT_PRESENT_IN_SOURCE_AUDIT:' + row['record_id'])
        result = prepare_record(root, row, by_file[row['event_catalog']][key], {k: hashes[k] for k in files}, audits[key])
        output.append(result)
        if i % 10 == 0 or i == len(selected):
            print(json.dumps({'prepared': i, 'candidates': len(selected), 'record': row['record_id']}), flush=True)
    destination = root / 'experiment_ready/provisional_registry.jsonl'
    destination.write_text(''.join(json.dumps(r, ensure_ascii=True) + '\n' for r in output), encoding='utf-8', newline='\n')
    summary = {'protocol': PROTOCOL, 'state': 'PROVISIONAL_NOT_ADMITTED', 'candidate_records': len(output),
               'counts_by_dataset': {d: sum(r['dataset_id'] == d for r in output) for d in sorted({r['dataset_id'] for r in output})},
               'inference_windows': sum(r['inference_windows'] for r in output),
               'fully_known_center_supervised_windows': sum(r['supervised_windows'] for r in output),
               'unknown_center_windows_excluded_from_event_loss': sum(r['unknown_center_windows'] for r in output),
               'positive_mapping_corrections': sum(len(r['positive_mapping_corrections']) for r in output),
               'waveforms_copied_or_modified': False, 'new_plans_directory': 'experiment_ready/plans',
               'existing_split_modified': False, 'final_registry_written': False,
               'warning': 'iSLEEPS event supervision is restricted to source-known sleep, unlike old CURRENT all-time HDF target distribution; all strict signal windows remain available for inference.',
               'manual_TST_warning': 'Never use the supervised-window count for TST. Manual-sleep fields require separate clock/coverage admission.'}
    (root / 'experiment_ready/provisional_summary.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8', newline='\n')
    print(json.dumps(summary), flush=True)


if __name__ == '__main__':
    main()
