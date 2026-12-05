"""Measure each recording's supervised time and union of overlapping input intervals on its original clock."""
import argparse
from pathlib import Path

import numpy as np

from prepare_extension import arrsha, check, iterjsonl, jsonread, save, sha


def interval_union_seconds(starts, width):
    if not len(starts):
        return 0
    separation = np.diff(starts)
    check(np.all(separation > 0), 'window starts must increase strictly')
    return int(width + np.minimum(separation, width).sum())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ['dataset', 'roster', 'native', 'output']:
        parser.add_argument('--' + k, type=Path, required=True)
    a = parser.parse_args()
    roster = jsonread(a.roster)
    native = jsonread(a.native)
    check(sha(a.roster) == native['fixed_roster_sha256'], 'fixed source roster')
    registry_path = a.dataset / 'experiment_ready/registry.jsonl'
    check(sha(registry_path) == roster['native_registry_sha256'], 'published registry identity')
    registry = {r['record_id']:r for r in iterjsonl(registry_path) if r['dataset_id'] == 'isleeps_combined'}
    records = []
    for note in native['records']:
        rid = note['record_id']
        entry = {'record_id':rid,'source_status':note['status'], 'source_seconds':note['duration_s']}
        records.append(entry)
        if note['status'] != 'source_verified':
            entry['reason'] = note['reasons']
            continue
        plan = a.dataset / registry[rid]['plan_path']
        signal = a.dataset / registry[rid]['signal_npz_path']
        check(sha(plan) == note['registered_thermal_plan_sha256'] and sha(signal) == note['registered_thermal_signal_sha256'], 'source registry content')
        with np.load(signal, allow_pickle=False) as z:
            valid = z['signal_valid_1s']
        check(valid.ndim == 1 and len(valid) == note['duration_s'] and np.isin(valid,[0,1]).all(), 'published source 1-second mask')
        with np.load(plan,allow_pickle=False) as z:
            all_starts = z['input_starts_seconds'].astype(np.int64)
            target = z['respiratory_target']
        known = all_starts[target >= 0]
        check(arrsha(known,'<i8') == note['common_starts_sha256'] and len(all_starts) == note['counts']['common']['valid'], 'paired overlap and entire strict input grid')
        check(len(known) == note['counts']['common']['known'] and np.all(np.diff(known) >= 10), 'disjoint supervised intervals')
        entry.update(native_thermal_four_channel_valid_seconds=int(valid.sum()),
            common_strict_windows=len(all_starts), common_strict_input_union_seconds=interval_union_seconds(all_starts,80),
            common_known_windows=len(known), common_known_input_union_seconds=interval_union_seconds(known,80),
            common_known_center_seconds=len(known)*10, common_positive_center_seconds=int((target==1).sum())*10,
            common_negative_center_seconds=int((target==0).sum())*10)
        check(entry['common_known_center_seconds'] <= entry['common_known_input_union_seconds'] <= entry['common_strict_input_union_seconds'] <= entry['source_seconds'], 'unique clock durations')
    verified = [r for r in records if r['source_status']=='source_verified']
    fields = ['source_seconds','native_thermal_four_channel_valid_seconds','common_strict_windows','common_strict_input_union_seconds',
              'common_known_windows','common_known_input_union_seconds','common_known_center_seconds','common_positive_center_seconds','common_negative_center_seconds']
    save(a.output,dict(fixed95_sha256=sha(a.roster),source_verification_sha256=sha(a.native),
        definitions={'native_thermal_four_channel_valid_seconds':'Registered baseline per-second common mask over the complete raw night before model end trims.',
          'common_strict_input_union_seconds':'Number of distinct seconds in the union of accepted 80-second full inputs prior to annotation filtering.',
          'common_known_input_union_seconds':'Union of full 80-second inputs with shared known center targets for the two airflow sensors.',
          'common_known_center_seconds':'Distinct seconds in the shared central 10-second supervision bins, 10-second stride. A positive center is a labeled 10-second bin and does not measure clinical event duration.'},
        fixed_denominator=len(records), source_verified_nights=len(verified),
        source_verified_totals={k:sum(r[k] for r in verified) for k in fields}, records=records))


if __name__=='__main__':
    main()
