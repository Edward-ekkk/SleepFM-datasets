"""Synthetic label-free ingestion, clock and numerical parity tests."""
from __future__ import annotations

import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import h5py
import numpy as np

from . import inputs as inp


def fixture(root, seconds=200, quality=None, flow_name='AIRFLOW'):
    path = Path(root) / 'record.hdf5'; rng = np.random.default_rng(123)
    signals = rng.normal(size=(4, seconds * 32)).astype(np.float32)
    signals[1] = np.linspace(90, 100, seconds * 32).astype(np.float32)
    with h5py.File(path, 'w') as hdf:
        info = hdf.create_group('info')
        info.attrs.update(subject_id='new-001', target_fs=32, trim_seconds=900,
                          canonical_channels_json=json.dumps(list(inp.CHANNELS)))
        for i, name in enumerate(inp.CHANNELS):
            channel = hdf.create_group(name); channel.create_dataset('signal_samples', data=signals[i])
            channel.attrs.update(target_fs=32, original_fs=1 if name == 'SpO2' else 128,
                resampling_method='zero_order_hold' if name == 'SpO2' else 'polyphase',
                source_channel_name=flow_name if name == 'Flow' else name, source_channel_index=i)
        if quality is not None: hdf.create_dataset('quality/valid_samples', data=quality)
    return dict(record_id='new-001', canonical_person_id='new:1', hdf_path=str(path),
                recording_seconds=seconds + 1800), signals


class InputTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.root = Path(self.tmp.name)

    def tearDown(self): self.tmp.cleanup()

    def test_unlabelled_hdf_full_context_and_normalization(self):
        spec, signals = fixture(self.root)
        row = inp.prepare_record(spec)
        self.assertFalse(row['source_proof']['HDF_labels_opened'])
        self.assertEqual(row['input_starts'], list(range(900, 1021, 10)))
        dataset = inp.NewPatientDataset(row)
        try:
            self.assertEqual(dataset.numpy_batch([0, 1]).shape, (2, 4, 2560))
            np.testing.assert_array_equal(dataset.intervals[0], [940, 950])
            np.testing.assert_array_equal(dataset.numpy_batch([0])[0, 1], signals[1, :2560] / np.float32(100))
            for i in (0, 2, 3):
                mu, std = inp.robust95(signals[i]); self.assertEqual(row['normalization']['mean'][i], mu)
                np.testing.assert_array_equal(dataset.numpy_batch([0])[0, i], ((signals[i, :2560].astype(np.float64) - mu) / std).astype(np.float32))
        finally: dataset.close()

    def test_existing_signal_bank_numerical_parity(self):
        try: from timebase_window_current_v1.data import SignalBank
        except ModuleNotFoundError: from ..timebase_window_current_v1.data import SignalBank
        spec, _ = fixture(self.root); row = inp.prepare_record(spec)
        # Synthetic comparator only; production rows retain their inference role.
        compare = dict(row, usage_role='train', status='READY', reserved_patient=False, fitting_prohibited=False)
        original, new = SignalBank(1), inp.NewPatientDataset(row)
        try:
            indices = [0, 6, 12, 6, 2]
            np.testing.assert_array_equal(new.numpy_batch(indices), original.batch(compare, np.asarray(row['input_starts'])[indices]))
        finally: original.close(); new.close()

    def test_labels_do_not_change_any_signal_window(self):
        spec, _ = fixture(self.root); first = inp.prepare_record(spec)
        with h5py.File(spec['hdf_path'], 'a') as hdf:
            hdf.create_dataset('labels/sample_labels', data=np.full(6400, -99))
            hdf['info'].attrs['num_respiratory_events'] = 99999
        second = inp.prepare_record(spec)
        self.assertEqual(first['normalization'], second['normalization']); self.assertEqual(first['input_starts'], second['input_starts'])
        self.assertEqual(first['coverage'], second['coverage'])

    def test_full80_qc_not_only_central_target(self):
        quality = np.ones(6400, bool); quality[10 * 32] = False
        spec, _ = fixture(self.root, quality=quality); row = inp.prepare_record(spec)
        self.assertNotIn(900, row['input_starts']); self.assertNotIn(910, row['input_starts'])
        self.assertEqual(row['input_starts'][0], 920)

    def test_nonfinite_in_context_excludes_window(self):
        spec, _ = fixture(self.root)
        with h5py.File(spec['hdf_path'], 'a') as hdf: hdf['Thor/signal_samples'][10 * 32] = np.nan
        row = inp.prepare_record(spec)
        self.assertEqual(row['input_starts'][0], 920)

    def test_declared_mask_must_exist(self):
        spec, _ = fixture(self.root)
        with h5py.File(spec['hdf_path'], 'a') as hdf: hdf['info'].attrs['requires_valid_samples'] = True
        with self.assertRaisesRegex(ValueError, 'QUALITY_MASK_MISSING'): inp.prepare_record(spec)

    def test_recording_clock_mismatch_fails(self):
        spec, _ = fixture(self.root); spec['recording_seconds'] += 1
        with self.assertRaisesRegex(ValueError, 'RECORDING_CLOCK'): inp.prepare_record(spec)

    def test_explicit_clock_inference_is_labelled(self):
        spec, _ = fixture(self.root); spec.pop('recording_seconds')
        with self.assertRaisesRegex(ValueError, 'EXPLICIT_RECORDING_DURATION'): inp.prepare_record(spec)
        spec['allow_hdf_duration_inference'] = True; row = inp.prepare_record(spec)
        self.assertEqual(row['recording_seconds'], 2000)
        self.assertIn('inferred', row['source_proof']['clock_provenance'])

    def test_ambiguous_legacy_flow_needs_proof(self):
        spec, _ = fixture(self.root, flow_name='AUX')
        with self.assertRaisesRegex(ValueError, 'VERIFIED_OVERLAY'): inp.prepare_record(spec)

    def test_registered_alias_preserves_original_but_not_verified_sensor(self):
        spec, _ = fixture(self.root, flow_name='NEW AIR')
        registry = self.root / 'registry.json'
        inp.write(registry, {'records': [dict(record_id=spec['record_id'], canonical_person_id=spec['canonical_person_id'],
                         source=inp.signature(spec['hdf_path']), reference_ahi='must-not-decode')]})
        spec['registered_source_proof'] = dict(path=str(registry), sha256=inp.sha(registry))
        row = inp.prepare_record(spec)
        self.assertTrue(row['source_proof']['flow_alias_ambiguous'])
        self.assertNotEqual(row['source_proof']['flow_sensor_identity'], 'verified_thermal_overlay')
        self.assertEqual(len(row['input_starts']), 13)
        spec['canonical_person_id'] = 'someone:else'
        with self.assertRaisesRegex(ValueError, 'IDENTITY_NOT_BOUND'): inp.prepare_record(spec)

    def test_edf_receipt_binds_actual_hdf_and_spec(self):
        spec, _ = fixture(self.root)
        receipt = self.root / 'edf.json'
        inp.write(receipt, dict(hdf_spec=copy.deepcopy(spec), output_hdf_sha256=inp.sha(spec['hdf_path'])))
        spec['edf_conversion_receipt'] = dict(path=str(receipt), sha256=inp.sha(receipt))
        row = inp.prepare_record(spec)
        self.assertEqual(row['source_proof']['edf_conversion_receipt'], spec['edf_conversion_receipt'])
        spec['role'] = 'changed'
        with self.assertRaisesRegex(ValueError, 'OUTPUT_NOT_BOUND'): inp.prepare_record(spec)

    def test_verified_overlay_and_normalization(self):
        spec, _ = fixture(self.root, flow_name='AUX'); array = np.zeros((4, 2000 * 32), np.float32)
        array[1] = np.sin(np.arange(2000 * 32) / 101).astype(np.float32)
        path = self.root / 'verified.npy'; np.save(path, array)
        spec['flow_override'] = dict(reason='legacy_flow_alias_preempted_verified_thermal_AIRFLOW', raw_channel=1,
            raw_time_origin_seconds=0, observation_offset_seconds=900, sensor_type='thermal_oronasal',
            original_name='AUX', approved_name='AIRFLOW', raw_path=str(path), raw_signature=inp.signature(path), raw_sha256=inp.sha(path))
        row = inp.prepare_record(spec); ds = inp.NewPatientDataset(row)
        try:
            mu, std = inp.robust95(array[1, 900 * 32:1100 * 32])
            expected = ((array[1, 900 * 32:980 * 32].astype(np.float64) - mu) / std).astype(np.float32)
            np.testing.assert_array_equal(ds.numpy_batch([0])[0, 0], expected)
        finally: ds.close()

    def test_existing_cache_only_reused_when_exact(self):
        spec, signal = fixture(self.root); spec['existing_cache_dir'] = str(self.root)
        stamp = inp.signature(spec['hdf_path']); key = inp.digest(['nsrr-binary-window-record-driven-v1', stamp, list(inp.CHANNELS)])
        path = self.root / ('signal_' + key + '.npy'); np.save(path, signal)
        row = inp.prepare_record(spec); self.assertEqual(row['signal_format'], 'memmap')
        changed = signal.copy(); changed[0, 1] += 2; np.save(path, changed)
        with self.assertRaisesRegex(ValueError, 'DOES_NOT_MATCH'): inp.prepare_record(spec)

    def test_modified_source_and_row_are_rejected(self):
        spec, _ = fixture(self.root); row = inp.prepare_record(spec)
        altered = copy.deepcopy(row); altered['normalization']['std'][0] = 2
        with self.assertRaisesRegex(ValueError, 'BOUND_LABEL_FREE'): inp.NewPatientDataset(altered)
        with h5py.File(spec['hdf_path'], 'a') as hdf: hdf['Flow/signal_samples'][0] += 1
        with self.assertRaisesRegex(ValueError, 'SIGNATURE_CHANGED'): inp.NewPatientDataset(row)


if __name__ == '__main__': unittest.main()
