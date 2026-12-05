"""Recover the reference family supporting every iSLEEPS positive time bin and frozen-model sensitivity."""
import argparse
from collections import Counter, defaultdict
from pathlib import Path
import sys

import numpy as np

from prepare_extension import arrsha, check, iterjsonl, jsonread, save, sha


APNEA = {'obstructive apnea','central apnea','mixed apnea'}
HYPOPNEA = {'hypopnea','central hypopnea','obstructive hypopnea'}
CLASSES = ['cross_family_adjacent','apnea_only','hypopnea_only','both']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['dataset','roster','native','protocol','results','scored','output']:
        parser.add_argument('--'+name,type=Path,required=True)
    a=parser.parse_args()
    roster=jsonread(a.roster); native=jsonread(a.native); results=jsonread(a.results)
    check(results['status']=='complete' and sha(a.roster)==native['fixed_roster_sha256']==results['roster_sha256'] and
          sha(a.native)==results['native_summary_sha256'],'completed gate and previously verified source required')
    ds=a.dataset.resolve(); sys.path.insert(0,str(ds))
    from experiment_ready.common import exact_binary_targets
    src=ds/'experiment_ready/evidence/source_events.jsonl'; registry_path=ds/'experiment_ready/registry.jsonl'
    check(sha(src)==roster['audited_native_events_sha256'] and sha(registry_path)==roster['native_registry_sha256'],'event and adapted source release')
    events=defaultdict(list)
    for row in iterjsonl(src):
        if row['dataset_id']=='isleeps_combined':events[row['record_id']].append(row)
    registry={r['record_id']:r for r in iterjsonl(registry_path) if r['dataset_id']=='isleeps_combined'}
    source={r['record_id']:r for r in native['records']}
    rows=[]; counts=defaultdict(Counter)
    for row in results['records']:
        rid=row['record_id']; note=source[rid]
        public={'record_id':rid,'status':row['status']}; rows.append(public)
        if row['status']!='scored':continue
        n=int(note['duration_s']); rg=registry[rid]
        grade=np.arange(900,n-980+1,10,dtype=np.int64)
        rec=jsonread(a.scored/(rid+'.json')); threshold=rec['threshold']
        plan=ds/rg['plan_path']; prob=a.scored/'private_predictions'/(rid+'.npz')
        check(sha(plan)==note['registered_thermal_plan_sha256'] and sha(prob)==rec['scores_file_sha256'] and
              threshold==results['threshold'],'registered plan and predictions')
        with np.load(plan,allow_pickle=False) as z:
            eligible=z['input_starts_seconds']; y=z['respiratory_target']; shared=eligible[y>=0]
        with np.load(prob,allow_pickle=False) as z:
            truth=z['targets']; pressure=z['pressure']>=threshold; thermal=z['thermal']>=threshold
        check(np.array_equal(y[y>=0],truth) and arrsha(shared,'<i8')==note['common_starts_sha256'] and
              arrsha(truth,'i1')==rec['common_targets_sha256'],'common source targets')
        rasters=np.zeros((2,n*32),dtype='u1'); native_rows=Counter()
        for e in events[rid]:
            check(e['source_interval_status']=='ready' and e['source_label_sha256']==note['XLSX_sha256'],'row worksheet evidence')
            name=e['event_name'].strip().lower()
            check(e['apnea_hypopnea_positive']==(name in APNEA|HYPOPNEA),'original family mapping')
            if e['apnea_hypopnea_positive']:
                native_rows[name]+=1
                lo=max(0,e['start_sample32']); hi=min(n*32,e['end_sample32'])
                if hi>lo:rasters[int(name in HYPOPNEA),lo:hi]=1
        codes=exact_binary_targets(rasters[0],grade)+2*exact_binary_targets(rasters[1],grade)
        positive=exact_binary_targets(rasters[0]|rasters[1],grade).astype(bool)
        check(not (np.any((codes>0)&~positive)) and int(positive.sum())==note['counts']['all']['native_marked_positive'],'binary marked grid')
        where=np.searchsorted(grade,shared)
        check(np.array_equal(grade[where],shared) and np.array_equal(positive[where],truth),'full manual family union matches published known binary truth')
        public.update(native_positive_source_rows=dict(native_rows),groups={})
        for i,name in enumerate(CLASSES):
            subset=(truth==1)&(codes[where]==i); total=int(subset.sum())
            cc={'all_geometric_marked':int(np.sum(positive&(codes==i))),'common_known_positive':total,
                'pressure_tp':int(pressure[subset].sum()),'thermal_tp':int(thermal[subset].sum()),
                'both_tp':int((pressure[subset]&thermal[subset]).sum()),'pressure_only_tp':int((pressure[subset]&~thermal[subset]).sum()),
                'thermal_only_tp':int((~pressure[subset]&thermal[subset]).sum()),'both_fn':int((~pressure[subset]&~thermal[subset]).sum())}
            cc.update(pressure_fn=total-cc['pressure_tp'],thermal_fn=total-cc['thermal_tp'])
            check(sum(cc[k] for k in ['both_tp','pressure_only_tp','thermal_only_tp','both_fn'])==total,'paired decisions partition target class')
            public['groups'][name]=cc
            counts[name].update(cc); counts[name]['nights_contributing']+=int(total>0)
        check(sum(x['common_known_positive'] for x in public['groups'].values())==row['positive'],'nightly positive partition')
    for _,g in counts.items():
        den=g['common_known_positive']
        g['pressure_recall']=g['pressure_tp']/den if den else None; g['thermal_recall']=g['thermal_tp']/den if den else None
    allg=results['groups']['all']; total=allg['source_coverage']['common']['positive']
    check(sum(g['common_known_positive'] for g in counts.values())==total and
          all(sum(g[s+'_tp'] for g in counts.values())==allg['pooled'][s]['tp'] for s in ['pressure','thermal']),
          'family breakdown must exactly reconcile official positive denominators and TP counts')
    save(a.output,dict(fixed_roster=results['canonical_denominator'],scored_nights=allg['scored_nights'],scored_positive_windows=total,
        protocol_sha256=sha(a.protocol),frozen_results_sha256=sha(a.results),native_source_events_sha256=sha(src),
        event_family_mapping={'apnea':sorted(APNEA),'hypopnea':sorted(HYPOPNEA)},groups=dict(counts),records=rows,
        interpretation='Conditional sensitivity of the same frozen binary event detector against a single all-channels-visible reference; windows sharing clinical events or records are correlated.'))


if __name__=='__main__':
    main()
