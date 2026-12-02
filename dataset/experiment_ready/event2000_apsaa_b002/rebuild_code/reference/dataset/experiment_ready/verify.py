"""Verify the experiment registries and real payloads after selective LFS pull."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import numpy as np

try:
    from .common import PROTOCOL, rows, sha, require, relative_path, strict_starts
    from .reader import WindowDataset
except ImportError:
    from common import PROTOCOL, rows, sha, require, relative_path, strict_starts
    from reader import WindowDataset


def verify(root):
    root = Path(root).resolve()
    folder = root / 'experiment_ready'
    admission = json.loads((folder / 'admission.json').read_text(encoding='utf-8'))
    require(admission['protocol'] == PROTOCOL and admission['status'] == 'FINAL', 'FINAL_ADMISSION_REQUIRED')
    checked = {}

    def check(path, expected):
        if path not in checked:
            checked[path] = sha(relative_path(root, path))
        require(checked[path] == expected, 'SHA256_MISMATCH:' + path)

    for rel, expected in admission['registry_hashes'].items():
        check(rel, expected)
    for proof in admission['admission_evidence']:
        check(proof['path'], proof['sha256'])
    require(admission['payload_manifest_path'] == 'experiment_ready/payloads.jsonl', 'EXPECTED_PAYLOAD_MANIFEST_REQUIRED')
    check(admission['payload_manifest_path'], admission['payload_manifest_sha256'])
    payloads = rows(folder / 'payloads.jsonl')
    require(payloads and len({r['path'] for r in payloads}) == len(payloads), 'UNIQUE_NONEMPTY_PAYLOAD_MANIFEST_REQUIRED')
    for item in payloads:
        check(item['path'], item['sha256'])
        require(relative_path(root, item['path']).stat().st_size == item['bytes'], 'PAYLOAD_SIZE_CHANGED')
    registry = rows(folder / 'registry.jsonl')
    inference = rows(folder / 'inference_registry.jsonl')
    all_rows = rows(folder / 'all_records.jsonl')
    excluded = rows(folder / 'excluded_records.jsonl')
    mappings = {}
    for name, data in [('registry.jsonl', registry), ('inference_registry.jsonl', inference),
                       ('all_records.jsonl', all_rows), ('excluded_records.jsonl', excluded)]:
        mapping = {(r['dataset_id'], r['record_id']): r for r in data}
        require(len(mapping) == len(data) == admission['counts'][name], 'REGISTRY_RECORD_COUNT_OR_UNIQUENESS_CHANGED:' + name)
        require(all(r['registry_state'] == 'FINAL' and r['protocol'] == PROTOCOL
                    and all(type(r[k]) is bool for k in ('event_training_ready', 'inference_ready', 'manual_sleep_ahi_ready'))
                    for r in data), 'FINAL_TYPED_REGISTRY_REQUIRED')
        mappings[name] = mapping
    all_map = mappings['all_records.jsonl']
    require(mappings['registry.jsonl'] == {k: r for k, r in all_map.items() if r['event_training_ready']}, 'EVENT_READY_SUBSET_CHANGED')
    require(mappings['inference_registry.jsonl'] == {k: r for k, r in all_map.items() if r['inference_ready']}, 'INFERENCE_READY_SUBSET_CHANGED')
    require(mappings['excluded_records.jsonl'] == {k: r for k, r in all_map.items() if not r['event_training_ready']}, 'EXCLUDED_COMPLEMENT_CHANGED')
    require(registry and all(r['event_training_ready'] is True for r in registry), 'READY_EVENT_REGISTRY_REQUIRED')
    require(all(r['record_id'] == r['canonical_record_id'] for r in inference), 'DUPLICATE_ALIAS_IN_INFERENCE_REGISTRY')
    windows, supervised, classes = 0, 0, [0, 0]
    for row in inference:
        require(row['registry_state'] == 'FINAL' and row['inference_ready'] is True, 'UNADMITTED_INFERENCE_RECORD')
        for rel, expected in row['source_catalog_pins'].items():
            check(rel, expected)
        check(row['signal_npz_path'], row['signal_npz_sha256'])
        check(row['plan_path'], row['plan_sha256'])
        with np.load(relative_path(root, row['signal_npz_path']), allow_pickle=False) as source:
            expected_starts, _ = strict_starts(source['signal_valid_1s'], source['x'])
        with np.load(relative_path(root, row['plan_path']), allow_pickle=False) as plan:
            require(np.array_equal(expected_starts, plan['input_starts_seconds']), 'SIGNAL_ONLY_WINDOW_PLAN_CHANGED')
            target = plan['respiratory_target']
            require(np.isin(target, (-1, 0, 1)).all() and np.array_equal(target >= 0, plan['center_event_all_known']), 'UNKNOWN_LABEL_MASK_CHANGED')
            require(int((target >= 0).sum()) == row['supervised_windows'], 'SUPERVISION_COUNT_CHANGED')
            require([int((target == i).sum()) for i in (0, 1)] == row['class_counts'], 'CLASS_COUNTS_CHANGED')
            windows += len(target)
            if row['event_training_ready']:
                supervised += int((target >= 0).sum())
                classes = [classes[i] + int((target == i).sum()) for i in (0, 1)]
    require(windows == admission['counts']['signal_only_inference_windows']
            and supervised == admission['counts']['event_supervised_windows']
            and classes == admission['counts']['class_counts'], 'ADMISSION_TOTALS_CHANGED')
    # The production constructor is the authoritative geometry/provenance check.
    # Exercise both modes without consuming labels through the inference path.
    for name, data, mode in [('registry.jsonl', registry, 'supervised'),
                             ('inference_registry.jsonl', inference, 'inference')]:
        for cohort in sorted({r['dataset_id'] for r in data}):
            selected = [r['person_group_id'] for r in data if r['dataset_id'] == cohort]
            ds = WindowDataset(folder / name, dataset_id=cohort, person_ids=selected,
                               mode=mode, dataset_root=root)
            ds.close()
    result = {'status': 'PASSED', 'protocol': PROTOCOL, 'event_ready_records': len(registry),
              'inference_ready_records': len(inference), 'files_hashed': len(checked),
              'signal_only_inference_windows': windows, 'known_event_windows': supervised,
              'class_counts': classes, 'no_training_or_split_changes': True}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset-root', type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    verify(args.dataset_root)
