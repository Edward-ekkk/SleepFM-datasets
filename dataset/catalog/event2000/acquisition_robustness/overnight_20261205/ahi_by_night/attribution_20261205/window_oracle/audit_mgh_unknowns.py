"""Rebuild MGH unknown windows and separate export boundaries from event scope.

No unknown label is silently recoded. Three named reference definitions remain
separate: registered agreement mask; native-defined stage/event coverage without
the 5 ms export disagreement exclusion; a geometric A/H-list sensitivity on the
original MAT-stage-known range, which does not assert every source negative is
fully adjudicated. All use the same cached probabilities and frozen decoder.
"""
from collections import Counter
import argparse
import json
from pathlib import Path

import numpy as np

from run_window_attribution import BASE, POS, common_arguments, load, write
from window_attribution import analyze_arrays, load_frozen_release, sha, source_targets, summarize


def bin_count(mask, starts):
    ix=(starts+40)//10
    trimmed=mask[:len(mask)//2000*2000]
    return np.count_nonzero(trimmed.reshape(-1,2000),axis=1)[ix]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--base',type=Path,default=BASE)
    p.add_argument('--output',type=Path,default=BASE/'ahi_attribution_20261205/window_oracle')
    p.add_argument('--limit',type=int,default=993)
    args=p.parse_args()
    decode,target_fn,identity=load_frozen_release()
    ds=args.base/'staging/dataset'; prev=args.base/'ahi_manual_20261205/mgh'
    jobs=[]
    for batch in sorted((ds/'experiment_ready').glob('event2000_physionet_b*')):
        candidate='physionet2018_unknown_v2' if batch.name.endswith('010') else 'physionet2018_v1'
        for r in map(json.loads,(batch/'inference_registry.jsonl').read_bytes().splitlines()):
            jobs.append((r,batch,ds/'candidates'/candidate/'native_audit'))
    assert len(jobs)==993
    totals=Counter();native_rows=[];geometric_rows=[]
    for index,(reg,batch,native_root) in enumerate(jobs[:args.limit],1):
        rid=reg['record_id'];cache=prev/'private'/(rid+'.npz')
        plan_file=ds/reg['plan_path']; stage_file=native_root/(rid+'_native_label_masks.npz')
        event_file=batch/'source_intervals/PHYSIONET_2018'/(rid+'.jsonl')
        assert sha(plan_file)==reg['plan_sha256'] and sha(event_file)==reg['source_intervals_sha256']
        events=[json.loads(line) for line in event_file.read_bytes().splitlines() if line.strip()]
        with np.load(cache) as z, np.load(plan_file) as plan, np.load(stage_file) as stage:
            starts=z['starts'];labels=plan['v0_respiratory_target']
            assert sha(stage_file)==str(z['stage_sha256'])
            assert np.array_equal(starts,plan['input_starts_seconds'])
            wfdb,mat,known_native=stage['wfdb_stage'],stage['mat_stage'],stage['label_known']
            assert np.array_equal(known_native,(wfdb>=0)&(mat>=0)&(wfdb==mat))
            causes=dict(wfdb_unscored=bin_count(wfdb<0,starts)>0,
                        mat_unscored=bin_count(mat<0,starts)>0)
            differences=(wfdb>=0)&(mat>=0)&(wfdb!=mat)
            difference_count=bin_count(differences,starts)
            causes['defined_stage_export_disagreement']=difference_count>0
            for cause in ('short_AH_annotation','unknown_respiratory_type'):
                mask=np.zeros(len(mat),bool)
                for event in events:
                    selected=(event['native_type'] in POS and event['duration_seconds']<5) if cause=='short_AH_annotation' else bool(event.get('excluded_unknown_respiratory',False))
                    if selected:mask[event['onset_sample200']:event['end_sample200']]=True
                causes[cause]=bin_count(mask,starts)>0
            reconstructed_unknown=np.logical_or.reduce(list(causes.values()))
            assert np.array_equal(reconstructed_unknown,labels<0), (rid,int((reconstructed_unknown!=(labels<0)).sum()))
            stage_known=z['known']>=10-1e-6
            assert np.array_equal(stage_known,~causes['mat_unscored'])
            extra=stage_known&(labels<0)
            native_known=~(causes['wfdb_unscored']|causes['mat_unscored']|causes['short_AH_annotation']|causes['unknown_respiratory_type'])
            geometric=source_targets(z['onsets'],z['ends'],int(z['duration']),starts,target_fn)
            native_targets=geometric.copy();native_targets[~native_known]=-1
            rows={}
            for variant,targets in [('native_defined',native_targets),('geometric_AH_list_original_stage_scope',geometric)]:
                row=analyze_arrays(*common_arguments(z,'mgh'),targets,decode=decode,target_fn=target_fn)
                row['record_id']=rid
                row['reference_definition']=variant
                row['binding']=dict(cache_sha256=sha(cache),registered_plan_sha256=sha(plan_file),
                                    native_stage_masks_sha256=sha(stage_file),source_intervals_sha256=sha(event_file))
                rows[variant]=row
                write(args.output/'private/mgh_unknowns'/variant/(rid+'.json'),row)
            assert rows['geometric_AH_list_original_stage_scope']['ahi']['model_window_clusters']==rows['geometric_AH_list_original_stage_scope']['ahi']['manual_sleep_previous']
            counts=Counter(nights=1,qc_windows=len(starts),stage_known_windows=int(stage_known.sum()),
                           registered_unknown_windows=int((labels<0).sum()),extra_unknown_among_mat_stage_known=int(extra.sum()),
                           defined_disagreement_native_samples_in_extra_windows=int(difference_count[extra].sum()),
                           native_defined_added_windows=int((native_known & (labels<0)).sum()),
                           geometric_only_extra_mat_known_windows=int((stage_known & ~native_known).sum()))
            unmatched=extra.copy()
            for name,mask in causes.items():
                counts['nonexclusive_extra_windows_'+name]=int((extra&mask).sum())
                exclusive=unmatched&mask
                counts['exclusive_extra_windows_'+name]=int(exclusive.sum())
                unmatched[mask]=False
            assert not unmatched.any()
            examples=[]
            selection=set(np.flatnonzero(extra)[:2].tolist())
            selection.update(np.flatnonzero(extra&(geometric==1))[:2].tolist())
            for j in sorted(selection):
                a,b=(int(starts[j])+40)*200,(int(starts[j])+50)*200
                k=np.flatnonzero(differences[a:b])+a
                examples.append(dict(target_seconds=[int(starts[j])+40,int(starts[j])+50],
                                     registered_target=int(labels[j]),geometric_AH_target=int(geometric[j]),
                                     manual_sleep_seconds=float(z['sleep'][j]),
                                     causes=[name for name,mask in causes.items() if mask[j]],
                                     stage_disagreement_samples=k[:10].tolist(),
                                     wfdb_at_disagreement=wfdb[k[:10]].tolist(),mat_at_disagreement=mat[k[:10]].tolist()))
            private=dict(record_id=rid,counts=dict(counts),examples=examples)
            write(args.output/'private/mgh_unknowns/reasons'/(rid+'.json'),private)
            totals.update(counts);native_rows.append(rows['native_defined']);geometric_rows.append(rows['geometric_AH_list_original_stage_scope'])
        if index%50==0 or index==min(args.limit,len(jobs)):print('MGH unknown audit',index,flush=True)
    result=dict(status='complete',counts=dict(totals),frozen=identity,
                native_defined=summarize(native_rows),
                geometric_AH_list_original_stage_scope=summarize(geometric_rows),
                interpretation={
                    'registered':'Existing labels require agreement between WFDB and MAT stage codes at every native sample, then expand any disagreement to a full second and target window.',
                    'native_defined':'Keep both stage exports defined and exclude short/unknown respiratory labels, but do not discard a whole window solely because defined stage codes differ at the known export boundary.',
                    'geometric_AH_list_original_stage_scope':'Binary raster of released original A/H intervals on the previous MAT-stage-known time range. Diagnostic geometry sensitivity; does not assert all source negatives are fully adjudicated.',
                    'arousal_task_target':'Not used for respiratory labels or event-known masks in either source builder or this experiment.'})
    if args.limit>=993:
        assert totals['extra_unknown_among_mat_stage_known']==113297
        assert result['geometric_AH_list_original_stage_scope']['readouts']['model_window_clusters']['correct']==555
    write(args.output/'mgh_unknown_audit.json',result)


if __name__=='__main__':main()
