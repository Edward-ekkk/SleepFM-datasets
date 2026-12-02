"""Synthetic EDF roundtrip and pinned-original preprocessing parity tests."""
import ast
import contextlib
from fractions import Fraction
import io
import logging
from pathlib import Path
import shutil
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import h5py
import numpy as np
import pyedflib
from scipy import signal

from . import edf_input as e
from . import inputs


def original_functions():
    candidates = [Path(__file__).resolve().parents[1] / 'reviews/20261112_large_project_cleanup_v1/sleepfm/source_snapshot/sah/src2/data_processing/edf_2_hdf5_continuous_adjusted.py',
                  Path('/home/yimiao/sleep/sah/src2/data_processing/edf_2_hdf5_continuous_adjusted.py')]
    source = next((p for p in candidates if p.exists()), None)
    if source is None:
        raise AssertionError('PINNED_ORIGINAL_EDF_CONVERTER_REQUIRED_FOR_PARITY_TEST')
    if inputs.sha(source) != e.ORIGINAL_CONVERTER_SHA256:
        raise AssertionError('ORIGINAL_EDF_CONVERTER_SHA_CHANGED')
    tree = ast.parse(source.read_text(encoding='utf-8'))
    selected = ast.Module(body=[node for node in tree.body if isinstance(node, ast.FunctionDef)
                               and node.name in {'resample_signal', 'read_and_process_edf'}], type_ignores=[])
    namespace = dict(np=np, Fraction=Fraction, signal=signal, pyedflib=pyedflib,
                     ChannelRule=object, CANONICAL_CHANNELS=e.CHANNELS, TRIM_SECONDS=900,
                     LOGGER=logging.getLogger('edf-synthetic-parity'),
                     read_xml=lambda _: [], create_labels=lambda n, _events, _fs: np.zeros(n, np.uint8),
                     filter_events_by_sample_interval=lambda *args: [])
    exec(compile(ast.fix_missing_locations(selected), str(source), 'exec'), namespace)
    return namespace


class EdfInputTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.temp.name)
        cls.path = cls.root / 'synthetic.edf'
        cls.labels = ('AIRFLOW', 'SpO2', 'THOR RES', 'ABDO RES')
        cls.rates = (125, 1, 32, 10)
        signals = []
        headers = []
        for index, (name, rate) in enumerate(zip(cls.labels, cls.rates)):
            time = np.arange(1900 * rate) / rate
            values = 97 + 2 * np.sin(time / 17) if index == 1 else np.sin(time / (3 + index)) * .8
            signals.append(values)
            headers.append(pyedflib.highlevel.make_signal_header(name, dimension='%' if index == 1 else 'mV',
                sample_frequency=rate, physical_min=0 if index == 1 else -2, physical_max=100 if index == 1 else 2))
        pyedflib.highlevel.write_edf(str(cls.path), signals, headers, file_type=pyedflib.FILETYPE_EDFPLUS)
        cls.original = original_functions()

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def spec(self):
        mapping = {name: dict(source_index=i, source_name=self.labels[i]) for i, name in enumerate(e.CHANNELS)}
        mapping['Flow']['sensor_type'] = 'thermal_oronasal'
        mapping['SpO2']['units'] = 'percent'
        return dict(kind='edf', edf_path=str(self.path), record_id='synthetic-patient',
                    canonical_person_id='new-patient-1', channel_map=mapping)

    def output(self):
        return self.root / self._testMethodName

    def test_resampling_exact_original_parity_across_rates_and_dtypes(self):
        rng = np.random.default_rng(42)
        for rate in (1., 10., 16., 32., 31.999999, 62.5, 125., 256.):
            for dtype in (np.float64, np.float32):
                values = rng.normal(size=677).astype(dtype)
                for method in ('polyphase', 'zero_order_hold'):
                    expected = self.original['resample_signal'](values, rate, 32, method)
                    actual = e.resample_signal(values, rate, 32, method)
                    np.testing.assert_array_equal(actual, expected)
                    self.assertEqual(actual.dtype, expected.dtype)

    def test_synthetic_edf_full_signal_path_bit_equal_to_original(self):
        spec = self.spec()
        ns = dict(self.original)
        def matches(labels, rules):
            return {name: SimpleNamespace(source_name=labels[i], source_index=i, configured_alias=labels[i],
                duplicate_count=1, alias_priority=0) for i, name in enumerate(e.CHANNELS)}
        self.original['resolve_channel_matches'] = matches
        # Function globals are the original exec namespace; XML handling is a
        # synthetic empty stub, never an actual annotation read.
        rules = {name: SimpleNamespace(aliases=[self.labels[i]]) for i, name in enumerate(e.CHANNELS)}
        with contextlib.redirect_stdout(io.StringIO()):
            expected, _, _ = self.original['read_and_process_edf'](str(self.path), 'NO_XML_USED', rules, 32)
        before = inputs.sha(self.path)
        converted = e.prepare_edf(spec, self.output())
        with h5py.File(converted['hdf_path'], 'r') as hdf:
            self.assertEqual(set(hdf), {'info', *e.CHANNELS})
            for name in e.CHANNELS:
                np.testing.assert_array_equal(hdf[name + '/signal_samples'][:], expected[name]['signal_samples'])
        self.assertEqual(inputs.sha(self.path), before)
        receipt = inputs.read(converted['edf_conversion_receipt']['path'])
        self.assertFalse(receipt['EDF_annotations_read'])
        self.assertFalse(receipt['target_labels_written'])
        self.assertEqual(receipt['nominal_edf_duration_seconds'], 1900.)
        self.assertEqual(receipt['aligned_channel_duration_seconds'], 1900.)

    def test_roundtrip_is_directly_accepted_by_label_free_hdf_adapter(self):
        converted = e.prepare_edf(self.spec(), self.output())
        row = inputs.prepare_record(converted)
        self.assertEqual(row['input_starts'], [900, 910, 920])
        self.assertEqual(row['recording_seconds'], 1900.)
        self.assertEqual(row['signal_seconds'], 100.)
        self.assertFalse(row['source_proof']['HDF_labels_opened'])
        self.assertFalse(row['source_proof']['quality_mask_present'])

    def test_edf_reader_is_requested_not_to_read_annotations(self):
        actual = pyedflib.EdfReader
        with patch.object(pyedflib, 'EdfReader', wraps=actual) as reader:
            e.prepare_edf(self.spec(), self.output())
        self.assertEqual(reader.call_args.kwargs['annotations_mode'], pyedflib.DO_NOT_READ_ANNOTATIONS)

    def test_identical_request_reuses_only_hash_bound_output(self):
        spec = self.spec()
        first = e.prepare_edf(spec, self.output())
        stamp = inputs.signature(first['hdf_path'])
        second = e.prepare_edf(spec, self.output())
        self.assertEqual(first, second)
        self.assertEqual(stamp, inputs.signature(second['hdf_path']))
        with h5py.File(first['hdf_path'], 'r+') as hdf:
            hdf['Flow/signal_samples'][0] += 1
        changed = inputs.sha(first['hdf_path'])
        with self.assertRaisesRegex(ValueError, 'NO_OVERWRITE'):
            e.prepare_edf(spec, self.output())
        self.assertEqual(inputs.sha(first['hdf_path']), changed)

    def test_existing_unbound_hdf_is_never_overwritten(self):
        directory = self.output(); directory.mkdir()
        output = directory / 'synthetic-patient.signals.h5'
        output.write_bytes(b'untouched-existing-artifact')
        with self.assertRaisesRegex(ValueError, 'NO_OVERWRITE'):
            e.prepare_edf(self.spec(), directory)
        self.assertEqual(output.read_bytes(), b'untouched-existing-artifact')

    def test_discontinuous_edf_is_rejected_before_opening_reader(self):
        path = self.root / 'discontinuous.edf'
        shutil.copyfile(self.path, path)
        with path.open('r+b') as stream:
            stream.seek(192); stream.write(b'EDF+D')
        spec = self.spec(); spec['edf_path'] = str(path)
        with patch.object(pyedflib, 'EdfReader') as reader:
            with self.assertRaisesRegex(ValueError, 'DISCONTINUOUS'):
                e.prepare_edf(spec, self.output())
            reader.assert_not_called()

    def test_channels_and_sensor_declarations_are_not_guessed(self):
        for update, reason in [('duplicate', 'DUPLICATE'), ('flow', 'THERMAL'), ('percent', 'PERCENT')]:
            spec = self.spec()
            if update == 'duplicate': spec['channel_map']['Thor']['source_index'] = 0
            elif update == 'flow': spec['channel_map']['Flow']['sensor_type'] = 'nasal_pressure'
            else: spec['channel_map']['SpO2']['units'] = 'fraction'
            with self.assertRaisesRegex(ValueError, reason):
                e.prepare_edf(spec, self.output())
        spec = self.spec(); spec['channel_map']['Flow']['source_name'] = 'AUX'
        with self.assertRaisesRegex(ValueError, 'AMBIGUOUS_FLOW'):
            e.prepare_edf(spec, self.output())

    def test_wrong_source_index_name_is_rejected(self):
        spec = self.spec(); spec['channel_map']['Abdo']['source_name'] = 'something-else'
        with self.assertRaisesRegex(ValueError, 'INDEX_NAME_MISMATCH'):
            e.prepare_edf(spec, self.output())
        self.assertFalse((self.output() / 'synthetic-patient.signals.h5').exists())

    def test_percent_header_and_acquisition_clock_are_verified(self):
        real_reader = pyedflib.EdfReader
        class Proxy:
            def __init__(self, *args, **kwargs): self.reader = real_reader(*args, **kwargs)
            def __getattr__(self, name): return getattr(self.reader, name)
            def getPhysicalDimension(self, index): return 'fraction' if index == 1 else 'mV'
        with patch.object(pyedflib, 'EdfReader', Proxy):
            with self.assertRaisesRegex(ValueError, 'PERCENT_DIMENSION'):
                e.prepare_edf(self.spec(), self.output())
        spec = self.spec(); spec['recording_seconds'] = 2000.
        with self.assertRaisesRegex(ValueError, 'DURATION_DIFFERS'):
            e.prepare_edf(spec, self.output())


if __name__ == '__main__':
    unittest.main()
