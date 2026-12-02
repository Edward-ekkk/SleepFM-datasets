"""Read explicitly selected, finally admitted source-native TimeBase windows.

No final registry is generated here. Example, after separate admission:
  ds = WindowDataset('dataset/experiment_ready/registry.jsonl',
                     dataset_id='UCDDB', person_ids=['UCDDB:ucddb002'],
                     mode='supervised')
  x, y = ds[0]  # numpy float32[4,2560], int64 scalar; torch DataLoader collates

inference returns x alone and reads no label arrays. metadata(index) provides
the source clock. Manual sleep is accessed only when explicitly requested and
separately admitted. No patient split or training run is implicitly created.
"""
from __future__ import annotations

from collections import OrderedDict
import json
from pathlib import Path
import numpy as np

try:
    from .common import PROTOCOL, PLAN_SCHEMA, GEOMETRY, FS, CONTEXT, TARGET_START, TARGET_SECONDS, TRIM, STRIDE, require, relative_path, rows, sha
except ImportError:
    from common import PROTOCOL, PLAN_SCHEMA, GEOMETRY, FS, CONTEXT, TARGET_START, TARGET_SECONDS, TRIM, STRIDE, require, relative_path, rows, sha


class WindowDataset:
    def __init__(self, registry, *, dataset_id, person_ids, mode, dataset_root=None, max_cached_records=2):
        require(mode in ('supervised', 'inference'), 'EXPLICIT_SUPERVISED_OR_INFERENCE_MODE_REQUIRED')
        require(dataset_id in ('UCDDB', 'isleeps_combined'), 'SUPPORTED_DATASET_REQUIRED')
        require(isinstance(person_ids, (list, tuple)) and len(person_ids) > 0
                and all(isinstance(p, str) and p for p in person_ids)
                and len(person_ids) == len(set(person_ids)), 'EXPLICIT_UNIQUE_PERSON_IDS_REQUIRED')
        require(isinstance(max_cached_records, int) and max_cached_records > 0, 'POSITIVE_CACHE_SIZE_REQUIRED')
        self.root = Path(dataset_root).resolve() if dataset_root is not None else Path(__file__).resolve().parents[1]
        self.mode = mode
        self.max_cached_records = max_cached_records
        self.cache, self.verified = OrderedDict(), {}
        self.person_ids = list(person_ids)
        registry = Path(registry).resolve()
        require(registry.is_relative_to(self.root), 'REGISTRY_OUTSIDE_DATASET_FORBIDDEN')
        registered_path = registry.relative_to(self.root).as_posix()
        admission_path = registry.parent / 'admission.json'
        admission = json.loads(admission_path.read_text(encoding='utf-8'))
        require(admission.get('protocol') == PROTOCOL and admission.get('status') == 'FINAL',
                'FINAL_HASH_BOUND_ADMISSION_REQUIRED')
        expected_registry = admission.get('registry_hashes', {}).get(registered_path)
        require(isinstance(expected_registry, str), 'REGISTRY_PATH_NOT_BOUND_BY_ADMISSION')
        self._verify(registered_path, expected_registry)
        all_rows = rows(registry)
        self.rows = [r for r in all_rows if r.get('dataset_id') == dataset_id and r.get('person_group_id') in person_ids
                     and r.get('canonical_record_id', r.get('record_id')) == r.get('record_id')]
        require(set(person_ids) == {r['person_group_id'] for r in self.rows}, 'SELECTED_PERSON_MISSING_FROM_REGISTRY')
        require(len({r['record_id'] for r in self.rows}) == len(self.rows), 'DUPLICATE_REGISTERED_RECORD')
        self.starts, self.plan_indices, self.targets, self.offsets = [], [], [], [0]
        self.class_counts = [0, 0]
        for row in self.rows:
            require(row.get('protocol') == PROTOCOL and row.get('registry_state') == 'FINAL', 'FINAL_NATIVE_PROTOCOL_REGISTRY_REQUIRED')
            key = 'event_training_ready' if mode == 'supervised' else 'inference_ready'
            require(row.get(key) is True and row.get('inference_ready') is True, 'SELECTED_RECORD_ON_HOLD:' + row['record_id'])
            require(row.get('normalized_source_x_reused_without_change') is True, 'NORMALIZED_SOURCE_REUSE_REQUIRED')
            require(row.get('input_geometry') == GEOMETRY, 'REGISTERED_INPUT_GEOMETRY_CHANGED')
            require(row.get('extra_event_clock_offset_applied_seconds') == 0, 'UNSUPPORTED_UNAPPLIED_CLOCK_CORRECTION')
            proof = row.get('admission_evidence', [])
            require({'source_clock', 'duplicate_screen'} <= {e.get('kind') for e in proof}, 'CLOCK_AND_DUPLICATE_ADMISSION_EVIDENCE_REQUIRED')
            for entry in proof:
                self._verify(entry['path'], entry['sha256'])
            for filename, expected in row['source_catalog_pins'].items():
                self._verify(filename, expected)
            self._verify(row['signal_npz_path'], row['signal_npz_sha256'])
            self._verify(row['plan_path'], row['plan_sha256'])
            with np.load(relative_path(self.root, row['plan_path']), allow_pickle=False) as z:
                provenance = json.loads(str(z['metadata_json']))
                require(provenance['schema'] == PLAN_SCHEMA and provenance['protocol'] == PROTOCOL
                        and provenance['signal_npz_sha256'] == row['signal_npz_sha256']
                        and provenance['dataset_id'] == row['dataset_id']
                        and provenance['person_group_id'] == row['person_group_id']
                        and provenance['input_geometry'] == GEOMETRY
                        and provenance['record_id'] == row['record_id'], 'PLAN_SOURCE_BINDING_CHANGED')
                starts = z['input_starts_seconds'].copy()
                require(starts.ndim == 1 and starts.dtype.kind in 'iu' and len(starts) > 0
                        and np.all(starts >= TRIM) and np.all((starts - TRIM) % STRIDE == 0)
                        and np.all(np.diff(starts) > 0)
                        and np.all(starts + CONTEXT <= row['signal_duration_seconds'] - TRIM), 'PLAN_CLOCK_CHANGED')
                index = np.arange(len(starts), dtype=np.int64)
                target = None
                if mode == 'supervised':
                    target = z['respiratory_target'].copy()
                    known = z['center_event_all_known'].copy()
                    require(target.shape == starts.shape and np.isin(target, (-1, 0, 1)).all()
                            and np.array_equal(known, target >= 0), 'EXACT_TARGET_UNKNOWN_MASK_CHANGED')
                    index = index[target >= 0]
                    require(len(index) > 0, 'NO_KNOWN_CENTERS_FOR_SELECTED_RECORD')
                    target = target[index].astype(np.int64)
                    self.class_counts = [a + int((target == k).sum()) for k, a in enumerate(self.class_counts)]
                self.starts.append(starts[index])
                self.plan_indices.append(index)
                self.targets.append(target)
                self.offsets.append(self.offsets[-1] + len(index))
        self.offsets = np.asarray(self.offsets, np.int64)

    def _verify(self, value, expected):
        path = relative_path(self.root, value)
        require(isinstance(expected, str) and len(expected) == 64, 'EXPECTED_SHA256_REQUIRED')
        stat = path.stat()
        stamp = (stat.st_size, stat.st_mtime_ns)
        cached = self.verified.get(value)
        if cached != (expected, stamp):
            require(sha(path) == expected, 'REGISTERED_SOURCE_HASH_CHANGED:' + value)
            self.verified[value] = expected, stamp

    def __len__(self):
        return int(self.offsets[-1])

    def _index(self, index):
        require(isinstance(index, (int, np.integer)) and not isinstance(index, bool), 'INTEGER_INDEX_REQUIRED')
        if not 0 <= index < len(self):
            raise IndexError(index)
        record = int(np.searchsorted(self.offsets, index, side='right') - 1)
        return record, int(index - self.offsets[record])

    def _load(self, record):
        row = self.rows[record]
        self._verify(row['signal_npz_path'], row['signal_npz_sha256'])
        if record in self.cache:
            value = self.cache.pop(record)
            self.cache[record] = value
            return value
        with np.load(relative_path(self.root, row['signal_npz_path']), allow_pickle=False) as z:
            # Do not read event/sleep arrays even though they share the archive.
            value = {'x': z['x'], 'valid': z['signal_valid_1s']}
        require(value['x'].dtype == np.float32 and list(value['x'].shape) == row['signal_shape']
                and value['valid'].dtype.kind == 'b'
                and value['valid'].shape == (row['signal_duration_seconds'],), 'REGISTERED_SIGNAL_SCHEMA_CHANGED')
        self.cache[record] = value
        while len(self.cache) > self.max_cached_records:
            self.cache.popitem(last=False)
        return value

    def __getitem__(self, index):
        record, local = self._index(index)
        start = int(self.starts[record][local])
        data = self._load(record)
        require(data['valid'][start:start + CONTEXT].all(), 'INVALID_REGISTERED_FULL_CONTEXT')
        x = data['x'][:, start * FS:(start + CONTEXT) * FS].copy()
        require(x.shape == (4, 2560) and np.isfinite(x).all(), 'INVALID_FOUR_CHANNEL_WINDOW')
        if self.mode == 'inference':
            return x
        return x, np.int64(self.targets[record][local])

    def metadata(self, index, *, include_manual_sleep=False):
        record, local = self._index(index)
        row = self.rows[record]
        start = int(self.starts[record][local])
        result = {'protocol': PROTOCOL, 'dataset_id': row['dataset_id'], 'record_id': row['record_id'],
                  'person_group_id': row['person_group_id'], 'window_start_seconds': start,
                  'target_interval_seconds': [start + TARGET_START, start + TARGET_START + TARGET_SECONDS],
                  'manual_sleep_ahi_ready': row.get('manual_sleep_ahi_ready') is True,
                  'clinical_ahi3a_equivalence_confirmed': False, 'selection_mode': self.mode}
        if include_manual_sleep:
            require(row.get('manual_sleep_ahi_ready') is True, 'MANUAL_SLEEP_CLOCK_OR_AHI_REFERENCE_ON_HOLD')
            self._verify(row['plan_path'], row['plan_sha256'])
            with np.load(relative_path(self.root, row['plan_path']), allow_pickle=False) as z:
                pi = self.plan_indices[record][local]
                sleep = z['center_manual_sleep_1s'][pi].copy()
                known = z['center_manual_sleep_known'][pi].copy()
            require(sleep.shape == known.shape == (10,) and np.array_equal(known, sleep >= 0), 'MANUAL_SLEEP_MASK_CHANGED')
            result.update(manual_sleep_1s=sleep, manual_sleep_known_mask=known,
                          manual_sleep_seconds_among_known=int((sleep == 1).sum()),
                          manual_sleep_known_seconds=int(known.sum()))
        return result

    def manual_sleep_coverage(self, record_id):
        """Reference coverage on ALL signal-valid targets, never supervised count.

        This explicitly opens label arrays. Unknown reference seconds remain
        unknown. It does not count events, produce AHI, or silently remove
        unmatched time from an inference event numerator.
        """
        found = [r for r in self.rows if r['record_id'] == record_id]
        require(len(found) == 1, 'SELECTED_RECORD_REQUIRED')
        row = found[0]
        require(row.get('manual_sleep_ahi_ready') is True, 'MANUAL_SLEEP_CLOCK_OR_AHI_REFERENCE_ON_HOLD')
        self._verify(row['plan_path'], row['plan_sha256'])
        with np.load(relative_path(self.root, row['plan_path']), allow_pickle=False) as z:
            starts = z['input_starts_seconds'].copy()
            sleep = z['center_manual_sleep_1s'].copy()
            known = z['center_manual_sleep_known'].copy()
        require(sleep.shape == known.shape == (len(starts), 10) and np.array_equal(known, sleep >= 0), 'MANUAL_SLEEP_COVERAGE_CHANGED')
        return {'record_id': record_id, 'target_intervals_seconds': np.column_stack((starts + 40, starts + 50)),
                'manual_sleep_1s': sleep, 'known_mask': known,
                'observed_signal_target_seconds': int(sleep.size),
                'known_reference_seconds': int(known.sum()), 'unknown_reference_seconds': int((~known).sum()),
                'manual_sleep_seconds_among_known': int((sleep == 1).sum()),
                'TST_on_all_observed_targets_if_fully_known': int((sleep == 1).sum()) if known.all() else None,
                'scope': 'all signal-valid inference target intervals, independent of event supervision; not complete-night TST'}

    def close(self):
        self.cache.clear()
