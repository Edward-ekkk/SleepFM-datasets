"""Join source-clock and duplicate evidence into explicit experiment registries.

This never changes signals, labels, existing splits, or model parameters.
Only canonical records satisfying both independent audits are admitted.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import numpy as np

try:
    from .common import PROTOCOL, require, rows, sha, relative_path
except ImportError:
    from common import PROTOCOL, require, rows, sha, relative_path


def keyed(items):
    result = {}
    for item in items:
        key = item['dataset_id'], item['record_id']
        require(key not in result, 'DUPLICATE_AUDIT_RECORD:' + str(key))
        result[key] = item
    return result


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n',
                    encoding='utf-8', newline='\n')


def write_rows(path, value):
    path.write_text(''.join(json.dumps(r, ensure_ascii=False, allow_nan=False) + '\n' for r in value),
                    encoding='utf-8', newline='\n')


def finalize(root):
    folder = root / 'experiment_ready'
    source_path = 'experiment_ready/evidence/source_records.jsonl'
    duplicate_path = 'experiment_ready/evidence/mesa_mros_duplicate_screen.json'
    quality_path = 'experiment_ready/evidence/new_candidate_signal_review.json'
    sources = keyed(rows(root / source_path))
    quality_records = keyed(json.loads((root / quality_path).read_text(encoding='utf-8'))['records'])
    require(set(quality_records) <= set(sources), 'UNKNOWN_SOURCE_QUALITY_REVIEW_RECORD')
    provisional = keyed(rows(folder / 'provisional_registry.jsonl'))
    duplicate_audit = json.loads((root / duplicate_path).read_text(encoding='utf-8'))
    require(duplicate_audit.get('status') == 'completed', 'COMPLETED_DUPLICATE_AUDIT_REQUIRED')
    duplicates = keyed(duplicate_audit['per_new_record'])
    require(len(sources) == 125 and set(sources) == set(duplicates), 'ALL125_SOURCE_AND_DUPLICATE_DECISIONS_REQUIRED')
    require(set(provisional) <= set(sources), 'UNREVIEWED_PROVISIONAL_RECORD')
    evidence = [{'kind': 'source_clock', 'path': source_path, 'sha256': sha(root / source_path)},
                {'kind': 'duplicate_screen', 'path': duplicate_path, 'sha256': sha(root / duplicate_path)},
                {'kind': 'additional_source_signal_quality', 'path': quality_path, 'sha256': sha(root / quality_path)}]
    verified_catalogs = {}
    final = []
    for key, source in sources.items():
        duplicate = duplicates[key]
        canonical = source['canonical_record_id']
        quality = quality_records.get(key)
        if quality:
            require(quality['source_edf_sha256'] == source['source_signal_sha256'],
                    'SOURCE_QUALITY_REVIEW_RAW_BINDING_MISMATCH')
        quality_hold = bool(quality and quality.get('current_release_admission_recommendation')
                            != 'PASS_SOURCE_SIGNAL_QUALITY_REVIEW')
        require(duplicate.get('canonical_record_id') == canonical,
                'SOURCE_AND_DUPLICATE_CANONICAL_ID_MISMATCH:' + str(key))
        prefix = 'iSLEEPS' if key[0] == 'isleeps_combined' else key[0]
        person = prefix + ':' + canonical
        row = dict(provisional.get(key, {}))
        if row:
            require(row['protocol'] == PROTOCOL and row['registry_state'] == 'PROVISIONAL', 'EXPECTED_UNADMITTED_PROVISIONAL_PLAN')
            require(row['person_group_id'] == person, 'SOURCE_PERSON_GROUP_MISMATCH')
            require(sha(relative_path(root, row['signal_npz_path'])) == row['signal_npz_sha256'], 'SOURCE_NPZ_CHANGED')
            require(sha(relative_path(root, row['plan_path'])) == row['plan_sha256'], 'PLAN_CHANGED')
            for path, expected in row['source_catalog_pins'].items():
                source_file = relative_path(root, path)
                stamp = (source_file.stat().st_size, source_file.stat().st_mtime_ns)
                if verified_catalogs.get(path) != (expected, stamp):
                    require(sha(source_file) == expected, 'PREPARED_SOURCE_CATALOG_CHANGED:' + path)
                    verified_catalogs[path] = expected, stamp
            with np.load(relative_path(root, row['plan_path']), allow_pickle=False) as plan:
                metadata = json.loads(str(plan['metadata_json']))
                require(metadata['source_catalog_pins'] == row['source_catalog_pins']
                        and metadata['dataset_id'] == key[0] and metadata['record_id'] == key[1]
                        and metadata['person_group_id'] == person, 'PLAN_PROVENANCE_BINDING_CHANGED')
            derived = source.get('derived_label_verification', {})
            require(derived.get('derived_sha256') == row['signal_npz_sha256'], 'SOURCE_AUDIT_DERIVED_BINDING_MISMATCH')
        alias = canonical != key[1] or source.get('duplicate_alias') is True
        dedup_ok = (duplicate.get('admission') == 'PASS'
                    and duplicate.get('exact_file_screen_complete') is True
                    and duplicate.get('signal_screen_complete') is True
                    and duplicate.get('verified_existing_overlap') is False
                    and duplicate.get('unresolved_candidate') is False)
        inference = bool(row and not alias and not quality_hold and source.get('four_channel_ready') is True and dedup_ok
                         and row.get('inference_windows', 0) > 0)
        event = bool(inference and source.get('event_clock_ready') is True
                     and source.get('event_training_ready_recommendation') is True
                     and row.get('supervised_windows', 0) > 0)
        manual = bool(event and source.get('sleep_clock_ready') is True
                      and source.get('manual_sleep_ahi_ready_recommendation') is True)
        reasons = []
        if alias:
            reasons.append('duplicate_alias_of_' + canonical)
        if source.get('four_channel_ready') is not True:
            reasons.extend(source.get('exclusion_reasons') or ['four_channel_source_not_ready'])
        if not row:
            reasons.append('no_valid_prepared_four_channel_plan')
        if quality_hold:
            reasons.append('source_signal_quality_pending')
        if not dedup_ok:
            reasons.append('cross_source_review_' + str(duplicate.get('admission', 'MISSING')))
            reasons.extend(duplicate.get('hold_reasons', []))
        if source.get('event_clock_ready') is not True:
            reasons.append('event_clock_not_ready')
        if row and row.get('supervised_windows', 0) == 0:
            reasons.append('no_fully_known_event_target_windows')
        row.update(dataset_id=key[0], record_id=key[1], canonical_record_id=canonical,
                   person_group_id=person, protocol=PROTOCOL, registry_state='FINAL',
                   inference_ready=inference, event_training_ready=event,
                   manual_sleep_ahi_ready=manual, admission_evidence=evidence,
                   hold_reasons=sorted(set(reasons)), source_limitations=source.get('limitations', []),
                   source_event_definition=source.get('source_event_definition'),
                   duplicate_screen_limitations=duplicate.get('limitations', []),
                   duplicate_screen_decision_reason=duplicate.get('decision_reason'),
                   additional_signal_quality_review={
                       'recommendation': quality.get('current_release_admission_recommendation'),
                       'reason': quality.get('current_release_reason_zh'),
                       'evidence': quality_path} if quality else duplicate.get('source_signal_qc_review'),
                   clinical_ahi3a_equivalence_confirmed=False,
                   whole_night_official_AHI_verified=False, split_assignment=None)
        if row.get('plan_path'):
            with np.load(relative_path(root, row['plan_path']), allow_pickle=False) as plan:
                y = plan['respiratory_target']
                sleep = plan['center_manual_sleep_1s']
                known = plan['center_manual_sleep_known']
                require(len(y) == row['inference_windows'] and int((y >= 0).sum()) == row['supervised_windows'], 'PLAN_COUNTS_CHANGED')
                require([int((y == i).sum()) for i in (0, 1)] == row['class_counts'], 'PLAN_CLASS_COUNTS_CHANGED')
                require(sleep.shape == known.shape == (len(y), 10) and np.array_equal(known, sleep >= 0), 'MANUAL_MASK_CHANGED')
                row['manual_sleep_reference_on_all_signal_valid_targets'] = {
                    'admitted': manual, 'observed_target_seconds': int(sleep.size),
                    'known_seconds': int(known.sum()) if manual else None,
                    'unknown_seconds': int((~known).sum()) if manual else None,
                    'sleep_seconds_among_known': int((sleep == 1).sum()) if manual else None,
                    'TST_if_fully_known_seconds': int((sleep == 1).sum()) if manual and known.all() else None,
                    'scope': 'all signal-valid target intervals; never supervised-window count or whole-night official TST'}
        final.append(row)

    ready = [r for r in final if r['event_training_ready']]
    inference = [r for r in final if r['inference_ready']]
    excluded = [r for r in final if not r['event_training_ready']]
    require(ready, 'NO_RECORDS_PASSED_FINAL_ADMISSION')
    registries = {'registry.jsonl': ready, 'inference_registry.jsonl': inference,
                  'all_records.jsonl': final, 'excluded_records.jsonl': excluded}
    for name, data in registries.items():
        write_rows(folder / name, data)
    payload_paths = {r[k] for r in inference for k in ('signal_npz_path', 'plan_path')}
    payload_paths.update({'experiment_ready/evidence/source_events.jsonl',
                          'experiment_ready/evidence/source_stages.jsonl'})
    payloads = []
    for rel in sorted(payload_paths):
        p = relative_path(root, rel)
        payloads.append({'path': rel, 'bytes': p.stat().st_size, 'sha256': sha(p),
                         'role': 'signal' if rel.startswith('derived/') else 'plan' if '/plans/' in rel else 'source_annotations'})
    write_rows(folder / 'payloads.jsonl', payloads)
    counts = {name: len(data) for name, data in registries.items()}
    counts.update(manual_sleep_reference_records=sum(r['manual_sleep_ahi_ready'] for r in ready),
                  manual_sleep_fully_known_observed_records=sum(
                      r['manual_sleep_ahi_ready'] and r['manual_sleep_reference_on_all_signal_valid_targets']['TST_if_fully_known_seconds'] is not None for r in ready),
                  manual_sleep_partially_known_observed_records=sum(
                      r['manual_sleep_ahi_ready'] and r['manual_sleep_reference_on_all_signal_valid_targets']['TST_if_fully_known_seconds'] is None for r in ready),
                  event_supervised_windows=sum(r['supervised_windows'] for r in ready),
                  signal_only_inference_windows=sum(r['inference_windows'] for r in inference),
                  class_counts=[sum(r['class_counts'][i] for r in ready) for i in (0, 1)])
    counts['by_dataset'] = {}
    for cohort in sorted({r['dataset_id'] for r in final}):
        admitted = [r for r in ready if r['dataset_id'] == cohort]
        counts['by_dataset'][cohort] = {
            'event_ready_records': len(admitted),
            'excluded_records': sum(r['dataset_id'] == cohort for r in excluded),
            'supervised_windows': sum(r['supervised_windows'] for r in admitted),
            'class_counts': [sum(r['class_counts'][i] for r in admitted) for i in (0, 1)]}
    admission = {'schema': 'native_current_window_admission_v1', 'protocol': PROTOCOL, 'status': 'FINAL',
                 'registry_hashes': {'experiment_ready/' + name: sha(folder / name) for name in registries},
                 'payload_manifest_path': 'experiment_ready/payloads.jsonl',
                 'payload_manifest_sha256': sha(folder / 'payloads.jsonl'),
                 'counts': counts, 'admission_evidence': evidence,
                 'clinical_ahi3a_equivalence_confirmed': False, 'whole_night_official_AHI_verified': False,
                 'existing_frozen_splits_changed': False, 'training_started': False,
                 'scope': 'Source-native respiratory-window experiment with CURRENT TimeBase tensor/target geometry. Separately admitted manual sleep applies only to matched known observation intervals.'}
    write_json(folder / 'admission.json', admission)
    lines = ['# 已通过验收的实验记录', '', '协议：`native_current_window_v1`。本表仅包含可由新读取器直接返回当前TimeBase四导输入与标量事件标签的记录。',
             '', '事件定义保留来源原生标准，未声称与AHI3A等价；下表“手工睡眠”仅指已知有效观察区间，不能当作完整整夜TST或官方AHI。', '',
             '| 来源 | 记录 | 人组 | 监督窗 | 阴性 / 阳性 | 信号有效推理窗 | 手工睡眠参考 |',
             '|---|---|---|---:|---:|---:|---|']
    for r in ready:
        reference = r['manual_sleep_reference_on_all_signal_valid_targets']
        if not r['manual_sleep_ahi_ready']:
            manual = 'HOLD：起点未证实'
        elif reference['unknown_seconds']:
            manual = f"部分已知；{reference['unknown_seconds']}秒未知，观察区间TST不可用"
        else:
            manual = '所有有效目标区间已知；仅该范围TST可核算'
        lines.append(f"| {r['dataset_id']} | {r['record_id']} | `{r['person_group_id']}` | {r['supervised_windows']} | {r['class_counts'][0]} / {r['class_counts'][1]} | {r['inference_windows']} | {manual} |")
    lines += ['', f'合计：{len(ready)}条记录，{counts["event_supervised_windows"]}个完整已知中心的监督窗口。', '',
              '读取时必须显式选择人组；相邻窗口、同人资料和重复别名不得跨训练/验证拆分。未准入记录及原因见 [excluded_records.jsonl](excluded_records.jsonl)，完整证据绑定见 [admission.json](admission.json)。', '']
    (folder / 'READY_RECORDS.md').write_text('\n'.join(lines), encoding='utf-8', newline='\n')
    print(json.dumps(counts, ensure_ascii=False))
    return admission


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset-root', type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    finalize(args.dataset_root.resolve())
