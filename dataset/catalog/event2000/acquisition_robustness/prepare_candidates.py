"""Freeze the medium-coverage roster using archived measurements and source registries."""
from collections import Counter
from pathlib import Path
import argparse
import hashlib
import json
import tarfile


def digest(path):
    with path.open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


def jsonlines(path):
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('catalog_root', type=Path)
    parser.add_argument('local_payload_root', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--pack-local', type=Path)
    args = parser.parse_args()
    held = args.catalog_root / 'experiment_ready/training_ready_v2/held_records.jsonl'
    medium = [r for r in jsonlines(held) if .70 <= r['signal_window_coverage'] < .80
              and r['rejection_reasons'] == ['SIGNAL_WINDOW_COVERAGE_LT_80PCT']]
    assert len(medium) == len({r['record_key'] for r in medium}) == 17
    files = set()
    for r in medium:
        assert r['unique_supervised_target_seconds'] >= 14400 and r['supervised_windows'] >= 1440
        assert r['known_label_fraction'] >= .8
        registry = args.catalog_root / r['source_registry']
        assert digest(registry) == r['source_registry_sha256']
        assert digest(registry.parent / 'admission.json') == r['source_admission_sha256']
        [source] = [s for s in jsonlines(registry) if (s['dataset_id'], s['record_id']) == (r['dataset_id'], r['record_id'])]
        r['input_geometry'] = source['input_geometry']
        r['signal_path'] = source.get('signal_path', source.get('signal_npz_path'))
        r['native_reader_sha256'] = digest(registry.parent / 'reader.py')
        r['native_common_sha256'] = digest(args.catalog_root / 'experiment_ready/common.py')
        r['signal_qc'] = source.get('source_signal_qc', source.get('additional_signal_quality_review'))
        r['flow_modality'] = source.get('flow_modality', source.get('flow_source'))
        r['native_source_url'] = source.get('source_url')
        r['reference_intervals_path'] = source.get('source_intervals_path', source.get('event_catalog'))
        r['reference_intervals_sha256'] = source.get('source_intervals_sha256', source.get('source_catalog_pins', {}).get(r['reference_intervals_path']))
        r['channels_metadata'] = source.get('channels', source.get('channels_by_segment'))
        r['invalid_samples_per_channel'] = source.get('invalid_samples_per_channel')
        assert source['plan_sha256'] == r['source_plan_sha256']
        assert source.get('signal_sha256', source.get('signal_npz_sha256')) == r['source_signal_sha256']
        if r['dataset_id'] in ['OSASUD', 'isleeps_combined']:
            files.update((r['signal_path'], r['source_plan_path'], r['source_registry'], 'experiment_ready/common.py',
                          r['reference_intervals_path']))
            rel = Path(r['source_registry']).parent
            files.update((rel / name).as_posix() for name in ['admission.json', 'reader.py'])
            files.update(e['path'] for e in source['admission_evidence'])
            files.update(source.get('source_catalog_pins', {}))
    data = {'schema': 'timebase_medium_coverage_external_v1', 'held_records_sha256': digest(held),
            'selection': 'held, only failed signal coverage; [0.70,0.80), >=1440 supervised windows, >=4 h unique center time, >=0.80 known conditional on valid signal',
            'formal_training_registry_modified': False, 'count': len(medium),
            'counts_by_source': dict(Counter(r['dataset_id'] for r in medium)), 'records': medium}
    args.output.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    if args.pack_local:
        with tarfile.open(args.pack_local, 'w') as archive:
            for name in sorted(files):
                path = args.local_payload_root / name
                with path.open('rb') as handle:
                    assert not handle.read(40).startswith(b'version https://git-lfs'), name
                archive.add(path, name, recursive=False)


if __name__ == '__main__':
    main()
