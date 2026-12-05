"""Bind supervised-time measurements and frozen validation disposition to the existing strict training registry."""
import argparse
from collections import Counter
from pathlib import Path

from prepare_extension import check, iterjsonl, jsonread, save, sha


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ['training-registry','results','roster','time','output']:
        parser.add_argument('--'+name,type=Path,required=True)
    a=parser.parse_args(); root=a.training_registry
    full_path=root/'ALL_RECORD_METRICS.jsonl'; registry_path=root/'registry.jsonl'; policy_path=root/'POLICY.json'
    def records(path):return {r['record_id']:r for r in iterjsonl(path) if r['dataset_id']=='isleeps_combined'}
    full=records(full_path); selected=records(registry_path); policy=jsonread(policy_path)
    clock=jsonread(a.time); fixed=jsonread(a.roster); result=jsonread(a.results)
    check(clock['fixed95_sha256']==sha(a.roster)==result['roster_sha256'] and result['status']=='complete','complete full fixed clinical validation')
    check(set(selected)=={rid for rid,r in full.items() if r['training_ready_v2']},'published strict training list')
    times={r['record_id']:r for r in clock['records']}; ro={r['record_id']:r for r in fixed['records']}
    out=[]; counts=Counter()
    for r in result['records']:
        rid=r['record_id']; t=times[rid]; m=full.get(rid)
        row={'record_id':rid,'validation_disposition':r['status'],'source_seconds':t['source_seconds']}
        out.append(row)
        if m is None:
            row.update(strict_training_status='no_prior_technical_plan', reasons=r.get('reasons'))
        else:
            check(m['policy_id']==policy['policy_id'] and m['source_plan_sha256']==ro[rid]['source_registered_plan_SHA256']
                  and m['source_signal_sha256']==ro[rid]['source_registered_signal_SHA256'],'training manifest matches registered canonical source')
            check(m['unique_supervised_target_seconds']==t['common_known_center_seconds'] and m['supervised_windows']==t['common_known_windows'] and
                  m['usable_signal_context_union_seconds']==t['common_strict_input_union_seconds'] and
                  m['supervised_context_union_seconds']==t['common_known_input_union_seconds'],'independently calculated durations must match published metrics')
            row.update(strict_training_status='already_admitted' if rid in selected else 'not_admitted_quantitative_policy',
                source_thermal_strict_context_coverage=m['signal_window_coverage'], source_thermal_known_fraction=m['known_label_fraction'],
                common_windows=t['common_known_windows'], exposure_positive_windows=m['positive_windows'], exposure_negative_windows=m['negative_windows'],
                unique_supervised_center_seconds=t['common_known_center_seconds'], common_known_input_union_seconds=t['common_known_input_union_seconds'],
                thermal_four_channel_valid_seconds=t['native_thermal_four_channel_valid_seconds'],reasons=m['rejection_reasons'])
        counts[(row['validation_disposition'],row['strict_training_status'])]+=1
    save(a.output,dict(fixed_roster_sha256=sha(a.roster),paired_result_sha256=sha(a.results),policy_sha256=sha(policy_path),
        existing_training_manifest_sha256=sha(registry_path),existing_training_allmetrics_sha256=sha(full_path),
        duration_table_sha256=sha(a.time),policy_id=policy['policy_id'],record_counts=[dict(validation_disposition=s,strict_training_status=t,nights=n) for (s,t),n in sorted(counts.items())],
        policy={k:policy[k] for k in ['minimum_unique_supervised_target_seconds','minimum_supervised_windows','minimum_signal_window_coverage','minimum_known_label_fraction_of_signal_windows']},
        records=out,interpretation='These roles describe distinct uses: a frozen external comparison versus eligibility under the pre-existing strict training policy. The training registry and cohort count have not been changed.'))


if __name__=='__main__':
    main()
