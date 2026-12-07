"""Audit fixed pilot waveform arrays, native clocks and parameter boundaries."""
import collections
import hashlib
import json
import numpy as np
from stage_two_tier_payloads import REPO, dump, sha
from clinical_radar_native_reader import read_clinical_radar_bytes, SIGNAL_RATES
from audit_guardian_native import independent_numeric_mat5


def stats(values):
    finite = np.isfinite(values)
    return {'samples': int(values.size), 'finite_samples': int(finite.sum()),
            'finite_fraction': float(finite.mean()) if values.size else None,
            'min_source_units': float(values[finite].min()) if finite.any() else None,
            'max_source_units': float(values[finite].max()) if finite.any() else None,
            'values_sha256': hashlib.sha256(values.astype('<f8').tobytes()).hexdigest()}


def main():
    out = REPO / 'dataset/catalog/two_tier/round023'
    manifest = json.loads((out / 'CLINICAL_RADAR_download_manifest.json').read_text('utf8'))
    assert manifest['status'] == 'COMPLETE_FIXED3_NATIVE_MAT'
    records = []; hashes = collections.defaultdict(list)
    for f in manifest['files']:
        p = REPO / f['cache_path']; assert sha(p) == f['sha256']
        body = p.read_bytes(); r = read_clinical_radar_bytes(body, p.name)
        independent = independent_numeric_mat5(body)
        channels = []
        for key, channel in r['channels'].items():
            values = channel['values']; rate = channel['sampling_hz']
            assert np.array_equal(values, independent[key], equal_nan=True)
            assert rate == float(independent[SIGNAL_RATES[key]])
            st = stats(values)
            edges = np.r_[0, np.flatnonzero(values[1:] != values[:-1]) + 1, values.size]
            st.update(name=key, sampling_hz=rate, nominal_duration_seconds=values.size/rate,
                      last_sample_seconds=(values.size-1)/rate,
                      longest_equal_value_run_seconds=float(np.diff(edges).max()/rate),
                      independent_complete_numeric_decode_equal=True)
            hashes[(key, st['values_sha256'])].append(f['member']); channels.append(st)
        time = r['parameter_relative_seconds']; assert np.array_equal(time, independent['tfm_param_time'].reshape(-1), equal_nan=True)
        duration = r['channels']['radar_i']['nominal_duration_seconds']
        last = r['channels']['radar_i']['relative_seconds'][-1]
        delta = np.diff(time)
        param = {'parameters': {k: stats(v) for k, v in r['parameters'].items()},
                 'clock_samples': time.size, 'clock_finite': bool(np.isfinite(time).all()),
                 'clock_first_seconds': float(time[0]) if time.size else None,
                 'clock_last_seconds': float(time[-1]) if time.size else None,
                 'clock_nondecreasing_failures': int((delta <= 0).sum()),
                 'clock_interval_min_seconds': float(delta.min()) if delta.size else None,
                 'clock_interval_max_seconds': float(delta.max()) if delta.size else None,
                 'parameter_points_outside_radar_sample_span': int(((time < 0) | (time > last)).sum()),
                 'clock_independently_decoded_equal': True,
                 'struct_parameter_values_decoded_with_scipy_only': True,
                 'outside_points_retained_not_clipped_or_shifted': True}
        row = {'member': f['member'], 'source_sha256': f['sha256'], 'person': r['measurement_info'][2],
               'scenario': r['measurement_info'][1], 'radar_nominal_duration_seconds': duration,
               'maximum_channel_duration_difference_seconds': max(c['nominal_duration_seconds'] for c in channels)-min(c['nominal_duration_seconds'] for c in channels),
               'channels': channels, 'parameters': param, 'clinical_event_labels': None,
               'clinical_supervision_windows': 0, 'timebase_training_ready': False}
        records.append(row)
        print(json.dumps({'person': row['person'], 'seconds': duration,
                          'duration_difference_seconds': row['maximum_channel_duration_difference_seconds'],
                          'parameters': len(param['parameters']), 'outside_parameter_points': param['parameter_points_outside_radar_sample_span']}), flush=True)
    result = {'status': 'COMPLETE_FIXED3_PARTIAL_ONLY', 'records': records,
              'native_records_acquired': len(records), 'participants_acquired': len(set(r['person'] for r in records)),
              'waveform_arrays_independently_decoded': sum(len(r['channels']) for r in records),
              'radar_nominal_hours': sum(r['radar_nominal_duration_seconds'] for r in records)/3600,
              'same_channel_complete_value_duplicate_groups': [{'channel': k[0], 'records': v} for k, v in hashes.items() if len(v)>1],
              'paper_reports_two_people_shared_with_phase0': True,
              'identities_of_cross_phase_people_resolved': False,
              'full_training_dedup_completed': False, 'strict_training_nights_added': 0,
              'clinical_supervision_windows_added': 0, 'new_TimeBase_inference': 0}
    dump(out / 'CLINICAL_RADAR_native_audit.json', result)


if __name__ == '__main__':
    main()
