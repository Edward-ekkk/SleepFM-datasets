"""Full stored-array audit of the selected native exports; never fabricates labels."""
import argparse
import collections
import hashlib
import json
import zipfile
import numpy as np
from scipy.io import loadmat
from shafiq_native_reader import read_shafiq_trial
from mmw_reference_native_reader import read_mmw_reference_pair
from stage_two_tier_payloads import REPO, dump


def digest(*arrays):
    h = hashlib.sha256()
    for a in arrays:
        b = np.asarray(a, dtype='<f8')
        h.update(str(b.shape).encode('ascii')); h.update(b.tobytes())
    return h.hexdigest()


def groups(rows, key):
    grouped = collections.defaultdict(list)
    for r in rows:
        grouped[r[key]].append(r['record'])
    return [v for v in grouped.values() if len(v) > 1]


def stats(v):
    v = np.asarray(v).ravel()
    finite = np.isfinite(v)
    return {'samples': int(v.size), 'finite_fraction': float(finite.mean()) if v.size else None,
            'min': float(v[finite].min()) if finite.any() else None,
            'max': float(v[finite].max()) if finite.any() else None,
            'zero_values': int((v == 0).sum()), 'constant': bool(v.size and np.all(v == v[0]))}


def main():
    p = argparse.ArgumentParser(); p.add_argument('--source', choices=['shafiq', 'mmw', 'both'], default='both'); a = p.parse_args()
    out = REPO / 'dataset/catalog/two_tier/round013'
    cache = REPO / 'private_cache/two_tier_round013'
    if a.source in ('shafiq', 'both'):
        rows = []; archives = []
        for archive in sorted((cache / 'SHAFIQ_CHEST').glob('*.zip')):
            with zipfile.ZipFile(archive) as z:
                assert z.testzip() is None
                members = sorted(n for n in z.namelist() if n.lower().endswith('.mat'))
            archives.append({'archive': archive.name, 'mat_members': len(members), 'all_member_crc_pass': True})
            for member in members:
                r = read_shafiq_trial(archive, member)
                # Independent direct MAT load verifies reader channel extraction exactly.
                import io
                with zipfile.ZipFile(archive) as z:
                    native = loadmat(io.BytesIO(z.read(member)))
                for name, idx in [('hand_switch', 0), ('sternal_effort_belt', 1), ('ecg_lead_II', 2), ('nasal_thermal', 3)]:
                    assert np.array_equal(r['signals'][name], native['mp36_s'][idx], equal_nan=True)
                rows.append({'record': archive.name + '::' + member,
                             'samples': r['mp36_s'].shape[1], 'duration_samples_over_fs_seconds': r['mp36_s'].shape[1] / 100,
                             'mp36_shape': list(r['mp36_s'].shape), 'vicon_shape': list(r['vicon_s'].shape),
                             'vicon_documented_60_row_layout_matches': r['vicon_documented_60_row_layout_matches'],
                             'channels': {k: stats(v) for k, v in r['signals'].items()},
                             'vicon_finite_fraction': float(np.isfinite(r['vicon_s']).mean()),
                             'missing_documented_fields': r['missing_documented_fields'],
                             'present_variables': r['present_variables'],
                             'whole_combined_array_sha256': digest(r['mp36_s'], r['vicon_s']),
                             'nasal_and_belt_array_sha256': digest(r['signals']['nasal_thermal'], r['signals']['sternal_effort_belt']),
                             'reader_matches_native_arrays': True})
        dump(out / 'SHAFIQ_native_audit.json', {
            'status': 'PARTIAL_NATIVE_TRIALS_AUDITED_NO_CLINICAL_LABELS', 'archives': archives,
            'stored_trial_members_audited': len(rows), 'records': rows,
            'whole_array_exact_duplicate_groups': groups(rows, 'whole_combined_array_sha256'),
            'nasal_belt_exact_duplicate_groups': groups(rows, 'nasal_and_belt_array_sha256'),
            'time_basis': 'nominal 100 Hz from paper and author code; first stored sample set to relative zero',
            'original_cross_device_sync_independently_verified': False,
            'source_patient_mapping_independently_verified': False,
            'clinical_events_available': False, 'clinical_event_supervision_windows_added': 0,
            'strict_training_nights_added': 0, 'full_training_dedup_completed': False})
        print('SHAFIQ trials:', len(rows), 'exact duplicate groups:', groups(rows, 'whole_combined_array_sha256'))
    if a.source in ('mmw', 'both'):
        rows = []
        for radar in sorted((cache / 'MMW_REFERENCE').glob('VS*/*.mat')):
            if radar.stem.endswith('_Mindray'):
                continue
            ref = radar.with_name(radar.stem + '_Mindray.mat')
            r = read_mmw_reference_pair(radar, ref)
            direct = loadmat(ref, simplify_cells=True)
            channels = {}
            for name, data in r['signals'].items():
                values, t = data['values'], data['time_seconds']
                assert values.size == t.size
                if name != 'radar_chest_displacement':
                    assert np.array_equal(values, np.ravel(direct[name]), equal_nan=True)
                channels[name] = {**stats(values), 'sampling_hz': data['sampling_hz'],
                                  'first_time_seconds': float(t[0]), 'last_time_seconds': float(t[-1]),
                                  'nonincreasing_times': int((np.diff(t) <= 0).sum()),
                                  'nonfinite_times': int((~np.isfinite(t)).sum()),
                                  'declared_unit': data['declared_unit'], 'time_basis': data['time_basis'],
                                  'time_values_sha256': digest(t, values)}
            numerics = {k: stats(v) for k, v in r['monitor_numerics'].items()}
            rows.append({'record': radar.stem, 'measurement_info': r['measurement_info'],
                         'channels': channels, 'monitor_numerics': numerics,
                         'whole_combined_array_sha256': digest(*[v['values'] for v in r['signals'].values()]),
                         'reader_matches_native_arrays': True,
                         'clinical_events_available': False, 'physical_calibration_verified': False})
        dump(out / 'MMW_REFERENCE_native_audit.json', {
            'status': 'SIX_PAIRED_CONDITIONS_AUDITED_PARTIAL_ONLY', 'participants': sorted({r['measurement_info'][0] for r in rows}),
            'paired_records': len(rows), 'records': rows,
            'whole_array_exact_duplicate_groups': groups(rows, 'whole_combined_array_sha256'),
            'apnea_condition_name_is_not_clinical_event_annotation': True,
            'cross_device_time_offset_verified': False,
            'clinical_event_supervision_windows_added': 0, 'strict_training_nights_added': 0,
            'full_training_dedup_completed': False})
        print('MMW paired conditions:', len(rows), 'exact duplicate groups:', groups(rows, 'whole_combined_array_sha256'))


if __name__ == '__main__':
    main()
