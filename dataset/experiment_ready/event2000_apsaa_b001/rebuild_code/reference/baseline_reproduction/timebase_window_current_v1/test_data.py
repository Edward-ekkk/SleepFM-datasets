"""Meaningful protocol and isolation regressions; synthetic sources only."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import h5py
import numpy as np

from .data import (SignalBank, WindowDataset, RecordDataset, original_binary_targets,
                   sleep_window_targets, validate_starts, signature, sha, load_record)
from .prepare import (audit_people, prepare_record, write_npz, write,
                      reference_implementations, _metadata_row)


def original_reference(labels, local_starts):
    """Deliberately simple exhaustive oracle, not the prefix-sum implementation."""
    result = []
    for start in local_starts:
        target = labels[int(start) + 1280:int(start) + 1600] > 0
        result.append(any(np.all(target[left:left + 160]) for left in range(161)))
    return np.asarray(result, np.int64)


def fixture(root, *, role='train', overlay=False):
    root = Path(root)
    rng = np.random.default_rng(8)
    signal = rng.normal(size=(4, 120 * 32)).astype(np.float32)
    signal[1] = 93 + rng.normal(size=120 * 32).astype(np.float32)
    signal_path = root / 'signal.npy'
    np.save(signal_path, signal)
    raw_labels = np.zeros(120 * 32, np.int8)
    raw_labels[40 * 32:46 * 32] = 2
    raw_labels[70 * 32:76 * 32] = 1
    hdf_path = root / 'labels.hdf5'
    with h5py.File(hdf_path, 'w') as handle:
        handle.create_dataset('labels/sample_labels', data=raw_labels)
        for channel, values in zip(('Flow', 'SpO2', 'Thor', 'Abdo'), signal):
            handle.create_dataset(channel + '/signal_samples', data=values)
    starts = np.arange(900, 950, 10, dtype=np.int64)
    plan_path = root / 'plan.npz'
    np.savez_compressed(plan_path, input_starts=starts)
    sleep = np.ones(1920, np.int8)
    sleep[960:970] = 0
    current = root / 'sleep.npz'
    prior = root / 'sleep_prior.npz'
    np.savez_compressed(current, sleep=sleep, event=np.full(1920, -1, np.int8))
    np.savez_compressed(prior, sleep=sleep, event=np.ones(1920, np.int8))
    row = dict(record_id='shhs1-synthetic', person_id='shhs:synthetic',
        canonical_person_id='shhs:synthetic', cohort='shhs1', analysis_role=role,
        current_analysis_role=role, usage_role=role, status='READY',
        reserved_patient=False, fitting_prohibited=False,
        recording_seconds=1920, observation_offset=900, signal_seconds=120,
        signal_path=str(signal_path), signal_format='memmap', signal_signature=signature(signal_path),
        source_hdf_signature=signature(hdf_path),
        normalization=dict(mean=[0.2, 0, -0.1, 0.5], std=[2, 1, 3, 4]),
        input_plan_path=str(plan_path), input_plan_sha256=sha(plan_path),
        targets_path=str(current), targets_sha256=sha(current),
        boundary_audit=dict(old_targets_path=str(prior), old_targets_sha256=sha(prior)),
        official_AHI=15, coverage=50 / 1920, covered_seconds=50,
        flow_override=None, flow_identity_equivalence=None)
    if overlay:
        raw = np.zeros((4, 1920 * 32), np.float32)
        raw[1] = np.arange(1920 * 32, dtype=np.float32) / 1000
        raw_path = root / 'overlay.npy'
        np.save(raw_path, raw)
        row['flow_override'] = dict(raw_path=str(raw_path), raw_sha256=sha(raw_path),
            raw_signature=signature(raw_path), raw_channel=1, raw_time_origin_seconds=0,
            observation_offset_seconds=900, sensor_type='thermal_oronasal',
            original_name='AUX', approved_name='AIRFLOW',
            reason='legacy_flow_alias_preempted_verified_thermal_AIRFLOW')
    return row, raw_labels, signal


class WindowTargetTests(unittest.TestCase):
    def test_exact_contiguous_rule_and_boundaries(self):
        for start, length, expected in [(1280, 160, 1), (1440, 160, 1),
                                       (1280, 159, 0), (1279, 160, 0), (1441, 160, 0)]:
            labels = np.zeros(2560, np.int8)
            labels[start:start + length] = 1
            self.assertEqual(original_binary_targets(labels, np.array([900]))[0], expected)

    def test_event_fraction_is_not_contiguous_rule(self):
        labels = np.zeros(2560, np.int8)
        labels[1280:1360] = 1
        labels[1440:1521] = 2
        self.assertEqual(np.count_nonzero(labels), 161)
        self.assertEqual(original_binary_targets(labels, np.array([900]))[0], 0)

    def test_adjacent_event_subtypes_are_continuous(self):
        labels = np.zeros(2560, np.int8)
        labels[1280:1360], labels[1360:1440] = 1, 4
        self.assertEqual(original_binary_targets(labels, np.array([900]))[0], 1)

    def test_random_original_oracle(self):
        rng = np.random.default_rng(42)
        labels = np.repeat(rng.integers(0, 5, 60), rng.integers(1, 200, 60))
        starts = np.arange(0, len(labels) - 2560 + 1, 320)
        expected = original_reference(labels, starts)
        np.testing.assert_array_equal(original_binary_targets(labels, starts // 32 + 900), expected)

    def test_invalid_hdf_labels_fail(self):
        for value in [-1, 5, np.nan, 1.2]:
            labels = np.zeros(2560, float)
            labels[1300] = value
            with self.assertRaises(ValueError):
                original_binary_targets(labels, np.array([900]))

    def test_absolute_to_trimmed_clock(self):
        labels = np.zeros(2880, np.int8)
        labels[1600:1760] = 1
        np.testing.assert_array_equal(original_binary_targets(labels, np.array([900, 910])), [0, 1])

    def test_sleep_unknown_not_wake(self):
        sleep = np.ones(2000, np.int8)
        sleep[945] = -1
        np.testing.assert_array_equal(sleep_window_targets(sleep, np.array([900, 910])), [-1, 1])

    def test_sleep_majority_and_tie(self):
        sleep = np.zeros(2000, np.int8)
        sleep[940:945] = 1
        sleep[950:954] = 1
        np.testing.assert_array_equal(sleep_window_targets(sleep, np.array([900, 910])), [1, 0])

    def test_sleep_uses_absolute_edf_clock(self):
        sleep = np.zeros(2000, np.int8)
        sleep[40:50] = 1
        self.assertEqual(sleep_window_targets(sleep, np.array([900]))[0], 0)

    def test_sleep_invalid_stage_fails(self):
        sleep = np.zeros(2000, np.int8)
        sleep[1] = 2
        with self.assertRaises(ValueError):
            sleep_window_targets(sleep, np.array([900]))


class SourceAndIsolationTests(unittest.TestCase):
    def test_protected_rejected_before_any_io(self):
        row = dict(usage_role='train', reserved_patient=True, fitting_prohibited=True, status='READY')
        with mock.patch('h5py.File', side_effect=AssertionError('Must not open source')):
            with self.assertRaises(ValueError):
                prepare_record(row, '/not-used', original_reference, SignalBank)
            with self.assertRaises(ValueError):
                RecordDataset(row)

    def test_cross_visit_role_leakage(self):
        rows = [dict(canonical_person_id='same', analysis_role=role, usage_role=role,
                     status='READY', reserved_patient=False, fitting_prohibited=False)
                for role in ['train', 'val_select']]
        with self.assertRaisesRegex(ValueError, 'CROSSES'):
            audit_people(rows, dict(rows=[], person_count=0))

    def test_reserved_sibling_visit_is_rejected(self):
        reservation = dict(rows=[dict(canonical_person_id='same')], person_count=1)
        rows = [dict(canonical_person_id='same', analysis_role='train', usage_role='train',
                     status='READY', reserved_patient=False, fitting_prohibited=False)]
        with self.assertRaises(ValueError):
            audit_people(rows, reservation)

    def test_preparation_ignores_dense_resp_and_no_night_filter(self):
        with tempfile.TemporaryDirectory() as temp:
            row, _, _ = fixture(temp)
            prepared = prepare_record(row, Path(temp) / 'out', original_reference, SignalBank)
            self.assertTrue(prepared['eligible'])
            self.assertLess(prepared['coverage'], .9)
            self.assertTrue(prepared['label_audit']['original_resp_helper_exact'])
            self.assertFalse(prepared['label_audit']['new_dense_respiratory_arrays_loaded'])
            self.assertEqual(prepared['reference_grade'], 2)

    def test_missing_ahi_still_trains(self):
        with tempfile.TemporaryDirectory() as temp:
            row, _, _ = fixture(temp)
            row['official_AHI'] = None
            prepared = prepare_record(row, Path(temp) / 'out', original_reference, SignalBank)
            self.assertTrue(prepared['train_eligible'])
            self.assertIsNone(prepared['reference_ahi'])

    def test_changed_sleep_source_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            row, _, _ = fixture(temp)
            prior = Path(row['boundary_audit']['old_targets_path'])
            np.savez_compressed(prior, sleep=np.zeros(1920, np.int8))
            row['boundary_audit']['old_targets_sha256'] = sha(prior)
            with self.assertRaisesRegex(ValueError, 'SLEEP_LABELS_CHANGED'):
                prepare_record(row, Path(temp) / 'out', original_reference, SignalBank)

    def test_no_labels_opened_during_input_only_inference(self):
        with tempfile.TemporaryDirectory() as temp:
            row, _, _ = fixture(temp)
            row.update(window_targets_path='/does/not/exist', window_targets_sha256='0' * 64)
            dataset = RecordDataset(row)
            self.assertEqual(dataset.intervals[0].tolist(), [940, 950])
            self.assertEqual(len(dataset), 5)
            dataset.close()

    def test_signal_normalization_exact(self):
        with tempfile.TemporaryDirectory() as temp:
            row, _, values = fixture(temp)
            bank = SignalBank()
            actual = bank.batch(row, np.array([900]))[0]
            expected = ((values[:, :2560].astype(np.float64) - np.array([.2, 0, -.1, .5])[:, None])
                        / np.array([2, 1, 3, 4])[:, None]).astype(np.float32)
            expected[1] = np.clip(expected[1] / np.float32(100), 0, 1)
            np.testing.assert_array_equal(actual, expected)
            bank.close()

    def test_unsorted_shuffled_windows_are_supported(self):
        with tempfile.TemporaryDirectory() as temp:
            row, _, _ = fixture(temp)
            bank = SignalBank()
            actual = bank.batch(row, np.array([930, 900, 930]))
            np.testing.assert_array_equal(actual[0], actual[2])
            np.testing.assert_array_equal(actual[1], bank.batch(row, np.array([900]))[0])
            bank.close()

    def test_original_plan_requires_ordered_unique_starts(self):
        with tempfile.TemporaryDirectory() as temp:
            row, _, _ = fixture(temp)
            for starts in [np.array([910, 900]), np.array([900, 900]), np.array([901])]:
                with self.assertRaises(ValueError):
                    validate_starts(row, starts)

    def test_overlay_uses_absolute_source_clock(self):
        with tempfile.TemporaryDirectory() as temp:
            row, _, _ = fixture(temp, overlay=True)
            bank = SignalBank()
            actual = bank.batch(row, np.array([910]))[0, 0]
            raw = np.load(row['flow_override']['raw_path'])
            expected = ((raw[1, 910 * 32:990 * 32].astype(np.float64) - .2) / 2).astype(np.float32)
            np.testing.assert_array_equal(actual, expected)
            bank.close()

    def test_source_signature_change_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            row, _, _ = fixture(temp)
            row['signal_signature'] = dict(row['signal_signature'], size=1)
            with self.assertRaisesRegex(ValueError, 'SOURCE_SIGNATURE_CHANGED'):
                SignalBank().batch(row, np.array([900]))

    def test_source_path_substitution_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            row, _, _ = fixture(temp)
            row['signal_path'] = str(Path(temp) / 'different.npy')
            with self.assertRaisesRegex(ValueError, 'PATH_BINDING'):
                SignalBank().batch(row, np.array([900]))

    def test_unknown_sleep_excluded_only_from_sleep_loss(self):
        with tempfile.TemporaryDirectory() as temp:
            row, _, _ = fixture(temp)
            current, prior = Path(row['targets_path']), Path(row['boundary_audit']['old_targets_path'])
            sleep = np.ones(1920, np.int8)
            sleep[945] = -1
            np.savez_compressed(current, sleep=sleep)
            np.savez_compressed(prior, sleep=sleep)
            row['targets_sha256'] = sha(current)
            row['boundary_audit']['old_targets_sha256'] = sha(prior)
            prepared = prepare_record(row, Path(temp) / 'out', original_reference, SignalBank)
            respiratory, sleeping = WindowDataset([prepared], 'respiratory'), WindowDataset([prepared], 'sleep')
            self.assertEqual(len(respiratory), 5)
            self.assertEqual(len(sleeping), 4)
            self.assertEqual(len(RecordDataset(prepared)), 5)

    def test_mixed_population_roles_fail_before_io(self):
        rows = [dict(status='READY', usage_role=role, reserved_patient=False, fitting_prohibited=False)
                for role in ['train', 'val_cal']]
        with self.assertRaisesRegex(ValueError, 'MIXED_FIT_ROLES'):
            WindowDataset(rows, 'respiratory')

    def test_immutable_array_write_rejects_differences(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'targets.npz'
            write_npz(path, y=np.array([1]))
            write_npz(path, y=np.array([1]))
            with self.assertRaises(ValueError):
                write_npz(path, y=np.array([0]))

    def test_metadata_only_does_not_retain_outcomes(self):
        old = dict(record_id='x', canonical_person_id='x', usage_role='cp_calibration',
                   reserved_patient=True, fitting_prohibited=True, official_AHI=30,
                   targets_path='/secret', input_plan_path='/secret-plan')
        row = _metadata_row(old)
        self.assertNotIn('official_AHI', row)
        self.assertNotIn('targets_path', row)
        self.assertFalse(row['source_files_accessed'])


if __name__ == '__main__':
    unittest.main()
