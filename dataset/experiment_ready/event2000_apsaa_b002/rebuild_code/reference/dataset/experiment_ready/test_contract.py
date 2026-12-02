"""Meaningful synthetic contract tests; no actual patient admission or training."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np

from .common import PROTOCOL, PLAN_SCHEMA, GEOMETRY, raster_positive, exact_binary_targets, make_targets, strict_starts, sha, rows
from .reader import WindowDataset


class ExactTargetTests(unittest.TestCase):
    def test_159_vs_160_and_adjacent_sample_boundary(self):
        for length, expected in [(159, 0), (160, 1)]:
            raster = np.zeros(80 * 32, np.uint8)
            raster[40 * 32 + 1:40 * 32 + 1 + length] = 1
            self.assertEqual(exact_binary_targets(raster, np.array([0]))[0], expected)
        raster = raster_positive([(40 + 1 / 32, 45)], 80 * 32)
        self.assertEqual(int(raster.sum()), 159)
        self.assertEqual(exact_binary_targets(raster, np.array([0]))[0], 0)

    def test_disconnected_positive_sum_is_not_contiguous(self):
        raster = raster_positive([(40, 42.5), (45, 47.5)], 80 * 32)
        self.assertEqual(int(raster.sum()), 160)
        self.assertEqual(exact_binary_targets(raster, np.array([0]))[0], 0)

    def test_context_only_positive_and_half_open_edges(self):
        raster = raster_positive([(0, 40), (50, 80)], 80 * 32)
        self.assertEqual(exact_binary_targets(raster, np.array([0]))[0], 0)
        raster = raster_positive([(-1, 1), (79, 81)], 80 * 32)
        self.assertEqual(int(raster.sum()), 64)

    def test_unknown_entire_center_excluded_even_with_positive_run(self):
        raster = raster_positive([(40, 45)], 80 * 32)
        known = np.ones(80, bool); known[49] = False
        plan = make_targets(np.array([0]), raster, known, np.ones(80, np.int8))
        self.assertEqual(plan['respiratory_target'][0], -1)
        self.assertFalse(plan['center_event_all_known'][0])

    def test_one_uncertain_sample_excludes_entire_center(self):
        raster = raster_positive([(40, 45)], 80 * 32)
        uncertain = np.zeros(80 * 32, bool); uncertain[49 * 32 + 31] = True
        plan = make_targets(np.array([0]), raster, np.ones(80, bool), np.ones(80, np.int8),
                            precise_unknown_samples=uncertain)
        self.assertEqual(plan['respiratory_target'][0], -1)

    def test_signal_validity_is_whole80s_and_label_free(self):
        x = np.ones((4, 1900 * 32), np.float32)
        valid = np.ones(1900, bool); valid[919] = False
        starts, _ = strict_starts(valid, x)
        np.testing.assert_array_equal(starts, [920])
        valid[:] = True; x[0, 918 * 32] = np.nan
        starts, _ = strict_starts(valid, x)
        np.testing.assert_array_equal(starts, [920])


class ReaderTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='synthetic_native_window_')
        self.root = Path(self.temporary.name).resolve()
        plans = self.root / 'experiment_ready/plans'; plans.mkdir(parents=True)
        source = plans / 'synthetic_signal.npz'
        x = np.ones((4, 1900 * 32), np.float32); x[1] = .95
        valid = np.ones(1900, bool)
        np.savez_compressed(source, x=x, signal_valid_1s=valid,
                            event=np.zeros(1900, np.int8), sleep=np.ones(1900, np.int8))
        starts, _ = strict_starts(valid, x)
        known = np.ones(1900, bool); known[965] = False
        sleep = np.ones(1900, np.int8); sleep[965] = -1
        values = make_targets(starts, raster_positive([(940, 945)], x.shape[1]), known, sleep)
        values['metadata_json'] = np.array(json.dumps({'schema': PLAN_SCHEMA, 'protocol': PROTOCOL,
            'record_id': 'synthetic_only', 'dataset_id': 'UCDDB', 'person_group_id': 'UCDDB:synthetic_only',
            'input_geometry': GEOMETRY, 'signal_npz_sha256': sha(source)}))
        plan = plans / 'synthetic_plan.npz'; np.savez_compressed(plan, **values)
        proof = self.root / 'synthetic_evidence.json'; proof.write_text('{"synthetic_only":true}\n', encoding='utf-8')
        self.row = {'dataset_id': 'UCDDB', 'record_id': 'synthetic_only', 'person_group_id': 'UCDDB:synthetic_only',
            'protocol': PROTOCOL, 'registry_state': 'FINAL', 'inference_ready': True,
            'input_geometry': GEOMETRY,
            'event_training_ready': True, 'manual_sleep_ahi_ready': True,
            'normalized_source_x_reused_without_change': True, 'extra_event_clock_offset_applied_seconds': 0,
            'admission_evidence': [{'kind': k, 'path': 'synthetic_evidence.json', 'sha256': sha(proof)}
                                   for k in ('source_clock', 'duplicate_screen')],
            'signal_npz_path': source.relative_to(self.root).as_posix(), 'signal_npz_sha256': sha(source),
            'plan_path': plan.relative_to(self.root).as_posix(), 'plan_sha256': sha(plan),
            'source_catalog_pins': {}, 'signal_shape': list(x.shape), 'signal_duration_seconds': 1900}
        self.registry = self.root / 'synthetic_registry.jsonl'
        self.save_row()

    def tearDown(self):
        self.temporary.cleanup()

    def save_row(self):
        self.registry.write_text(json.dumps(self.row) + '\n', encoding='utf-8')
        self.bind_registry()

    def bind_registry(self):
        (self.registry.parent / 'admission.json').write_text(json.dumps({
            'protocol': PROTOCOL, 'status': 'FINAL',
            'registry_hashes': {self.registry.relative_to(self.root).as_posix(): sha(self.registry)}}), encoding='utf-8')

    def dataset(self, mode):
        return WindowDataset(self.registry, dataset_id='UCDDB', person_ids=['UCDDB:synthetic_only'],
                             mode=mode, dataset_root=self.root)

    def test_supervised_tuple_filters_unknown_but_keeps_negative(self):
        ds = self.dataset('supervised')
        self.assertEqual(len(ds), 2); self.assertEqual(ds.class_counts, [1, 1])
        self.assertEqual(ds[0][0].shape, (4, 2560)); self.assertEqual(ds[0][0].dtype, np.float32)
        self.assertEqual([int(ds[i][1]) for i in range(len(ds))], [1, 0])

    def test_inference_never_accesses_label_arrays(self):
        original = np.load
        forbidden = {'respiratory_target', 'center_event_all_known', 'center_manual_sleep_1s',
                     'center_manual_sleep_known', 'event', 'sleep'}
        class Guard:
            def __init__(self, *args, **kwargs): self.archive = original(*args, **kwargs)
            def __enter__(self): return self
            def __exit__(self, *args): self.archive.close()
            def __getitem__(self, name):
                if name in forbidden: raise AssertionError('Inference opened label:' + name)
                return self.archive[name]
        with patch('numpy.load', Guard):
            ds = self.dataset('inference')
            self.assertEqual(len(ds), 3)
            self.assertEqual(ds[2].shape, (4, 2560))
            self.assertEqual(ds.metadata(2)['target_interval_seconds'], [960, 970])

    def test_manual_sleep_coverage_uses_all_inference_targets(self):
        ds = self.dataset('supervised')
        coverage = ds.manual_sleep_coverage('synthetic_only')
        self.assertEqual(coverage['observed_signal_target_seconds'], 30)
        self.assertEqual(coverage['known_reference_seconds'], 29)
        self.assertIsNone(coverage['TST_on_all_observed_targets_if_fully_known'])
        self.row['manual_sleep_ahi_ready'] = False; self.save_row()
        ds = self.dataset('inference')
        with self.assertRaisesRegex(ValueError, 'MANUAL_SLEEP_CLOCK'):
            ds.metadata(0, include_manual_sleep=True)

    def test_provisional_hold_missing_person_and_tamper_rejected(self):
        self.row['registry_state'] = 'PROVISIONAL'; self.save_row()
        with self.assertRaisesRegex(ValueError, 'FINAL_NATIVE'):
            self.dataset('supervised')
        self.row['registry_state'] = 'FINAL'; self.row['event_training_ready'] = False; self.save_row()
        with self.assertRaisesRegex(ValueError, 'ON_HOLD'):
            self.dataset('supervised')
        self.assertEqual(len(self.dataset('inference')), 3)
        with self.assertRaisesRegex(ValueError, 'EXPLICIT_UNIQUE_PERSON_IDS'):
            WindowDataset(self.registry, dataset_id='UCDDB', person_ids=[], mode='inference', dataset_root=self.root)
        (self.root / 'synthetic_evidence.json').write_text('changed\n', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'SOURCE_HASH_CHANGED'):
            self.dataset('inference')

    def test_alias_does_not_block_selected_canonical_person(self):
        alias = dict(self.row, record_id='synthetic_alias', canonical_record_id='synthetic_only',
                     event_training_ready=False, inference_ready=False)
        self.registry.write_text(json.dumps(self.row) + '\n' + json.dumps(alias) + '\n', encoding='utf-8')
        self.bind_registry()
        ds = self.dataset('supervised')
        self.assertEqual(len(ds.rows), 1)
        self.assertEqual(ds.rows[0]['record_id'], 'synthetic_only')

    def test_registry_edit_without_final_admission_rebinding_rejected(self):
        self.row['person_group_id'] = 'UCDDB:changed'
        self.registry.write_text(json.dumps(self.row) + '\n', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'SOURCE_HASH_CHANGED'):
            self.dataset('supervised')

    def test_rebound_but_wrong_person_geometry_fail_plan_binding(self):
        self.row['input_geometry'] = dict(GEOMETRY, sampling_hz=64); self.save_row()
        with self.assertRaisesRegex(ValueError, 'INPUT_GEOMETRY_CHANGED'):
            self.dataset('supervised')

    def test_rebound_person_must_match_plan_provenance(self):
        self.row['person_group_id'] = 'UCDDB:wrong_person'; self.save_row()
        with self.assertRaisesRegex(ValueError, 'PLAN_SOURCE_BINDING_CHANGED'):
            WindowDataset(self.registry, dataset_id='UCDDB', person_ids=['UCDDB:wrong_person'],
                          mode='supervised', dataset_root=self.root)

    def test_missing_lfs_payload_gives_actionable_error(self):
        pointer = self.root / 'pointer.jsonl'
        pointer.write_text('version https://git-lfs.github.com/spec/v1\noid sha256:' + '0' * 64 + '\nsize 1000\n',
                           encoding='utf-8', newline='\n')
        for function in (rows, sha):
            with self.assertRaisesRegex(ValueError, 'GIT_LFS_PAYLOAD_MISSING: run git lfs pull'):
                function(pointer)


if __name__ == '__main__':
    unittest.main()
