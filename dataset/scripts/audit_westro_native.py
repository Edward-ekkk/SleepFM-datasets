"""Audit actual EDF bodies against an independent pyEDFlib decoder."""
import hashlib
import json
import numpy as np
import pyedflib
from stage_two_tier_payloads import REPO, dump, sha
from westro_native_reader import read_westro_native


def main():
    out = REPO / 'dataset/catalog/two_tier/round014'
    manifest = json.loads((out / 'WESTRO_EDF_download_manifest.json').read_text('utf8'))
    path = REPO / manifest['cache_path']
    assert sha(path) == manifest['sha256'] and path.stat().st_size == manifest['bytes']
    r = read_westro_native(path); rows = {}; combined = hashlib.sha256()
    with pyedflib.EdfReader(str(path)) as independent:
        assert independent.file_duration == r['duration_seconds']
        for label, signal in r['signals'].items():
            i = independent.getSignalLabels().index(label)
            direct = independent.readSignal(i, digital=True)
            assert np.array_equal(direct, signal['digital'])
            physical = independent.readSignal(i)
            error = float(np.max(np.abs(physical - signal['values'])))
            assert np.allclose(physical, signal['values'], rtol=1e-10, atol=1e-10)
            v = signal['values']; d = signal['digital']; fs = signal['sampling_hz']; h = signal['source_header']
            boundaries = np.r_[0, np.flatnonzero(d[1:] != d[:-1]) + 1, d.size]
            runs = np.diff(boundaries); longest = int(np.argmax(runs))
            long = np.flatnonzero(runs / fs >= 10)
            record = {
                'sampling_hz': fs, 'samples': int(d.size), 'sample_duration_seconds': d.size / fs,
                'finite_fraction': float(np.isfinite(v).mean()), 'min': float(np.min(v)), 'max': float(np.max(v)),
                'raw_digital_min': int(d.min()), 'raw_digital_max': int(d.max()),
                'digital_min_rail_fraction': float((d == h['digital_min']).mean()),
                'digital_max_rail_fraction': float((d == h['digital_max']).mean()),
                'outside_declared_digital_range_samples': int(((d < h['digital_min']) | (d > h['digital_max'])).sum()),
                'longest_exact_constant_span_seconds': (int(runs[longest]) - 1) / fs,
                'longest_exact_constant_start_seconds': int(boundaries[longest]) / fs,
                'constant_runs_at_least_10_seconds_count': int(long.size),
                'constant_runs_at_least_10_seconds_total_sample_duration': float(runs[long].sum() / fs),
                'constant_runs_are_not_certified_artifacts_or_apnea': True,
                'source_header': h, 'digital_array_sha256': hashlib.sha256(d.tobytes()).hexdigest(),
                'independent_pyedflib_all_digital_samples_exact_match': True,
                'max_physical_difference': error}
            if label == 'SpO2':
                record['outside_0_to_100_fraction'] = float(((v < 0) | (v > 100)).mean())
                record['below_50_fraction_not_clinical_label'] = float((v < 50).mean())
            rows[label] = record
            combined.update(label.encode()); combined.update(str(fs).encode()); combined.update(d.tobytes())
    matches = []
    for p in (REPO / 'dataset/partially_compatible').glob('*/PAYLOADS.json'):
        for f in json.loads(p.read_text('utf8')).get('files', []):
            if f.get('sha256') == manifest['sha256']:
                matches.append(f['path'])
    report = {'status': 'NATIVE_QUARTET_VERIFIED_LABELS_AND_REHOST_LICENSE_MISSING',
              'file_sha256': manifest['sha256'], 'whole_file_official_MD5_verified': True,
              'public_unauthenticated_full_download': True, 'source_record_id': 'author_example_1_test_00',
              'original_files_downloaded': 1, 'original_recordings_downloaded': 1,
              'duration_seconds': r['duration_seconds'], 'duration_is_not_sleep_time': True,
              'data_records': r['data_records'], 'data_record_seconds': r['data_record_seconds'],
              'edf_reserved': r['edf_reserved'], 'all_signal_labels': r['all_signal_labels'],
              'source_contains_four_named_required_channels': True, 'channels': rows,
              'four_channel_digital_fingerprint': combined.hexdigest(),
              'annotation_channel_present': r['annotation_channel_present'],
              'clinical_event_intervals_available': False, 'sleep_stages_available': False,
              'event_supervision_windows_available': 0, 'strict_training_nights_added': 0,
              'exact_whole_file_matches_current_public_payload_manifests': matches,
              'full_training_dedup_completed': False, 'cross_source_crop_shift_person_dedup_completed': False,
              'new_TimeBase_evaluations': 0,
              'rehost_status': 'HOLD_UNTIL_DATA_REDISTRIBUTION_LICENSE_ESTABLISHED',
              'scope': 'Full file integrity; all samples of the four named native channels decoded independently. Other waveform channels retained in source file but not numerically audited. No clinical inference or target admission.'}
    dump(out / 'WESTRO_native_audit.json', report)
    print(json.dumps({'status': report['status'], 'duration_seconds': r['duration_seconds'], 'channels': {k: {a:v for a,v in x.items() if a in ['sampling_hz','samples','min','max','longest_exact_constant_span_seconds','digital_min_rail_fraction','digital_max_rail_fraction']} for k,x in rows.items()}, 'exact_file_matches': matches}))


if __name__ == '__main__':
    main()
