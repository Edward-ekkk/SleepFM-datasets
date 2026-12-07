"""Independently decode every field of acquired EIT frames and audit native time."""
import argparse
import hashlib
import json
import struct
import numpy as np
from stage_two_tier_payloads import REPO, dump, sha
from draeger_eit_native_reader import read_draeger_eit, diagnose_midnight_wrap


def digest(v):
    return hashlib.sha256(np.ascontiguousarray(v).tobytes()).hexdigest()


def counts(v):
    a, n = np.unique(v, return_counts=True)
    return {str(int(k)): int(c) for k, c in zip(a, n)}


def independent_decode(path, r):
    decoder = struct.Struct('<df1024fii30si' + str(r['medibus_fields']) + 'f')
    assert decoder.size == r['frame_bytes']
    with path.open('rb') as f:
        for frame in r['frames']:
            v = decoder.unpack(f.read(decoder.size))
            assert np.array_equal(np.asarray(v[:2]), [frame['fraction_day'], frame['unnamed']], equal_nan=True)
            assert np.array_equal(np.asarray(v[2:1026], dtype='<f4'), frame['pixels'].ravel(), equal_nan=True)
            assert v[1026] == frame['min_max_flag'] and v[1027] == frame['event_marker']
            assert v[1028] == frame['event_text_raw'].tobytes() and v[1029] == frame['timing_error']
            assert np.array_equal(np.asarray(v[1030:], dtype='<f4'), frame['medibus'], equal_nan=True)
        assert f.read(1) == b''


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--manifest', default='dataset/catalog/two_tier/round031/DRAEGER_EIT_pilot_manifest.json')
    parser.add_argument('--output', default='dataset/catalog/two_tier/round031/DRAEGER_EIT_native_audit.json')
    args = parser.parse_args()
    manifest = json.loads((REPO / args.manifest).read_text('utf8'))
    schema = json.loads((REPO / 'dataset/catalog/two_tier/round031/DRAEGER_FRAME_SCHEMA.json').read_text('utf8'))
    rows = []
    for f in manifest['files']:
        path = REPO / f['cache_path']; assert sha(path) == f['sha256'] and f['official_md5_verified']
        r = read_draeger_eit(path); independent_decode(path, r)
        frames = r['frames']; t = r['raw_seconds_of_day']; dt = np.diff(t)
        diag = diagnose_midnight_wrap(t); corrected = diag.pop('diagnostic_seconds')
        clock = dict(diag, raw_first_last_seconds=t[[0, -1]].tolist(),
                     raw_nonpositive_steps=int((dt <= 0).sum()), raw_step_min_max=[float(dt.min()), float(dt.max())],
                     actual_date_present=False, original_clock_rewritten=False)
        if corrected is not None:
            dd = np.diff(corrected); median = float(np.median(dd))
            clock.update(diagnostic_step_min_median_max=[float(dd.min()), median, float(dd.max())],
                         diagnostic_first_to_last_seconds=float(corrected[-1] - corrected[0]),
                         median_based_hz=1 / median, steps_above_1_5_median=int((dd > 1.5 * median).sum()),
                         diagnostic_timestamp_sha256=digest(corrected))
        spec = schema['formats']['original' if r['medibus_fields'] == 52 else 'pressure_pod']['medibus_fields']
        channels = []
        for i, s in enumerate(spec):
            v = r['medibus_raw'][:, i]; present = r['medibus_present_by_upstream_sentinel'][:, i]; vv = v[present]
            channels.append(dict(index=i, **s, nonsentinel_finite_samples=int(present.sum()),
                                 sentinel_samples=int((v < -1e30).sum()), nonfinite_samples=int((~np.isfinite(v)).sum()),
                                 nonsentinel_min_max=vv[[np.argmin(vv), np.argmax(vv)]].tolist() if len(vv) else None,
                                 minus_1000_values=int((v == -1000).sum()),
                                 physical_validity_confirmed=False,
                                 constant_when_nonsentinel=bool(len(vv) and np.all(vv == vv[0])), raw_sha256=digest(v)))
        pixels = r['pixel_impedance']
        unique_text = sorted({x.tobytes().rstrip(b'\x00').decode('utf8', errors='backslashreplace') for x in frames['event_text_raw']})
        rows.append({'file': f['name'], 'sha256': f['sha256'], 'frames': len(frames), 'frame_bytes': r['frame_bytes'],
                     'every_frame_and_field_independent_decode_equal': True, 'clock': clock,
                     'pixel_shape': list(pixels.shape), 'pixel_nonfinite_values': int((~np.isfinite(pixels)).sum()),
                     'pixel_zero_values': int((pixels == 0).sum()), 'whole_pixel_sha256': digest(pixels),
                     'whole_raw_time_sha256': digest(frames['fraction_day']),
                     'pixel_range': [float(pixels.min()), float(pixels.max())],
                     'consecutive_identical_complete_images': int(np.all(pixels[1:] == pixels[:-1], axis=(1, 2)).sum()),
                     'min_max_flags': counts(frames['min_max_flag']), 'event_markers': counts(frames['event_marker']),
                     'timing_error_flags': counts(frames['timing_error']), 'event_text_unique': unique_text,
                     'unnamed_field_finite': int(np.isfinite(frames['unnamed']).sum()),
                     'medibus': channels, 'pressure_pod_data_explicitly_unrelated': 'pressure_pod' in f['name'],
                     'manual_clinical_resp_events': None})
    pairs = []
    for i, a in enumerate(rows):
        for b in rows[i + 1:]:
            if a['whole_pixel_sha256'] == b['whole_pixel_sha256']:
                pairs.append({'files': [a['file'], b['file']], 'whole_pixels_exact_equal': True,
                              'raw_timestamp_arrays_exact_equal': a['whole_raw_time_sha256'] == b['whole_raw_time_sha256'],
                              'diagnostic_timestamps_exact_equal': a['clock'].get('diagnostic_timestamp_sha256') == b['clock'].get('diagnostic_timestamp_sha256')})
    report = {'status': 'ACQUIRED_EXPORTS_DECODED_PARTIAL_EIT_ONLY', 'files': rows, 'identical_image_export_pairs': pairs,
              'acquired_export_files': len(rows), 'independent_people': None,
              'recording_count_not_inferred_from_export_count': True,
              'full_training_and_cross_source_person_dedup_completed': False,
              'source_manual_clinical_events': False, 'strict_training_nights_added': 0,
              'existing_1475_repairs': 0, 'new_TimeBase_evaluations': 0}
    dump(REPO / args.output, report)
    print(json.dumps({'status': report['status'], 'files': [{'file': x['file'], 'frames': x['frames'], 'clock': x['clock'],
          'nonsentinel_but_not_physically_validated_medibus_indices': [s['index'] for s in x['medibus'] if s['nonsentinel_finite_samples']],
          'timing_error_flags': x['timing_error_flags']} for x in rows], 'duplicate_image_pairs': pairs}), flush=True)


if __name__ == '__main__':
    main()
