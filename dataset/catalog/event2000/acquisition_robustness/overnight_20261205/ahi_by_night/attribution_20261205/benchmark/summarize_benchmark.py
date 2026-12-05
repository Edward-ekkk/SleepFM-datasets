"""Aggregate baseline counterfactuals with participant-cluster bootstrap CIs."""
from __future__ import annotations
from collections import Counter,defaultdict
import hashlib
import json
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
METHODS=('original_auto','auto_stage_known','denominator_only','manual_sleep','hdf_window_oracle')
BOOTSTRAPS=2000
SEED=20261205

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def write(path,value):Path(path).write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
def grade(v):return -1 if v is None else int(np.searchsorted([5.,15.,30.],v,side='right'))
def quantiles(x):
    a=np.asarray(x,float);a=a[np.isfinite(a)]
    return [float(x) for x in np.percentile(a,[2.5,97.5])] if len(a) else None

def summarize(rows):
    eligible=[r for r in rows if r['official_reference']['available']]
    reference=np.array([r['official_reference']['grade'] for r in eligible],int)
    true_ahi=np.array([r['official_reference']['ahi'] for r in eligible],float)
    people,person=np.unique([r['canonical_person_id'] for r in eligible],return_inverse=True)
    counts=np.bincount(person,minlength=len(people))
    out=dict(registered_nights=len(rows),official_reference_nights=len(eligible),missing_official_reference=len(rows)-len(eligible),
             official_reference_people=len(people),reference_grade_counts=np.bincount(reference,minlength=4).tolist(),readouts={})
    point=[];person_correct=[];person_ref=[];person_diag=[];person_abs=[];person_absn=[]
    ref_by_person=np.zeros((len(people),4),int);np.add.at(ref_by_person,(person,reference),1)
    for key in METHODS:
        pred=np.array([grade(r[key]) for r in eligible],int);correct=pred==reference
        cm=np.zeros((4,5),int);np.add.at(cm,(reference,np.where(pred<0,4,pred)),1)
        valid=pred>=0;ahi=np.array([r[key] if r[key] is not None else np.nan for r in eligible],float)
        rec=np.diag(cm[:,:4])/cm.sum(axis=1)
        pc=np.bincount(person,weights=correct,minlength=len(people))
        pd=np.zeros((len(people),4),int);np.add.at(pd,(person[correct],reference[correct]),1)
        pa=np.bincount(person[valid],weights=np.abs(ahi[valid]-true_ahi[valid]),minlength=len(people))
        pan=np.bincount(person[valid],minlength=len(people))
        person_correct.append(pc);person_diag.append(pd);person_abs.append(pa);person_absn.append(pan)
        out['readouts'][key]=dict(correct=int(correct.sum()),valid=int(valid.sum()),accuracy_fixed_roster=float(correct.mean()),
                                 balanced_accuracy=float(rec.mean()),per_grade_recall=rec.tolist(),
                                 ahi_mae=float(np.nanmean(np.abs(ahi-true_ahi))),ahi_bias=float(np.nanmean(ahi-true_ahi)),
                                 confusion_reference_by_prediction_with_failure=cm.tolist())
    pc=np.column_stack(person_correct);pa=np.column_stack(person_abs);pan=np.column_stack(person_absn)
    pdiag=np.stack(person_diag,axis=1)
    stats=defaultdict(list);deltas=defaultdict(list)
    rng=np.random.default_rng(SEED)
    for _ in range(BOOTSTRAPS):
        ix=rng.integers(0,len(people),size=len(people));den=counts[ix].sum()
        acc=pc[ix].sum(axis=0)/den
        total_ref=ref_by_person[ix].sum(axis=0);diag=pdiag[ix].sum(axis=0)
        bal=np.mean(diag/total_ref[None,:],axis=1)
        mae=pa[ix].sum(axis=0)/pan[ix].sum(axis=0)
        for i,key in enumerate(METHODS):
            stats[key+'_acc'].append(acc[i]);stats[key+'_balanced'].append(bal[i]);stats[key+'_mae'].append(mae[i])
        deltas['manual_minus_auto_pp'].append(100*(acc[3]-acc[0]))
        deltas['hdf_window_minus_manual_pp'].append(100*(acc[4]-acc[3]))
        deltas['stage_known_minus_auto_pp'].append(100*(acc[1]-acc[0]))
        deltas['denominator_only_minus_stage_known_pp'].append(100*(acc[2]-acc[1]))
        deltas['manual_gate_minus_denominator_only_pp'].append(100*(acc[3]-acc[2]))
    for key in METHODS:
        out['readouts'][key].update(accuracy_cluster_bootstrap_95ci=quantiles(stats[key+'_acc']),
                                  balanced_accuracy_cluster_bootstrap_95ci=quantiles(stats[key+'_balanced']),
                                  ahi_mae_cluster_bootstrap_95ci=quantiles(stats[key+'_mae']))
    out['paired_changes']=dict(manual_minus_auto_pp=dict(value=100*(out['readouts']['manual_sleep']['accuracy_fixed_roster']-out['readouts']['original_auto']['accuracy_fixed_roster']),
                                                       cluster_bootstrap_95ci=quantiles(deltas['manual_minus_auto_pp'])),
                               hdf_window_minus_manual_pp=dict(value=100*(out['readouts']['hdf_window_oracle']['accuracy_fixed_roster']-out['readouts']['manual_sleep']['accuracy_fixed_roster']),
                                                             cluster_bootstrap_95ci=quantiles(deltas['hdf_window_minus_manual_pp'])))
    for label,a,b in [('stage_known_minus_auto_pp','auto_stage_known','original_auto'),
                      ('denominator_only_minus_stage_known_pp','denominator_only','auto_stage_known'),
                      ('manual_gate_minus_denominator_only_pp','manual_sleep','denominator_only')]:
        out['paired_changes'][label]=dict(value=100*(out['readouts'][a]['accuracy_fixed_roster']-out['readouts'][b]['accuracy_fixed_roster']),
                                         cluster_bootstrap_95ci=quantiles(deltas[label]))
    src=[r for r in eligible if r['raw_source_analysis'] is not None]
    out['raw_xml_diagnostic']=dict(eligible=len(src),failed=len(eligible)-len(src),failures=dict(Counter(r['raw_source_failure'] for r in eligible if r['raw_source_failure'])),
                                  source_event_count=sum(r['raw_audit'].get('source_event_count',0) for r in src),
                                  hdf_vs_raw_disagree_windows=sum(r['raw_audit']['hdf_vs_raw_target_disagreements'] for r in src),
                                  compared_hdf_known_windows=sum(r['raw_audit']['hdf_known_windows'] for r in src))
    if src:
        raw=out['raw_xml_diagnostic'];raw['hdf_vs_raw_disagreement_fraction']=raw['hdf_vs_raw_disagree_windows']/raw['compared_hdf_known_windows']
        raw['exact_sleep_coverage']=sum(r['raw_audit']['exact_manual_sleep_in_observed_seconds'] for r in src)/sum(r['raw_audit']['full_manual_sleep_seconds'] for r in src)
        raw['official_vs_raw_reference_grade_agree']=sum(grade(r['raw_source_analysis']['reference_ahi'])==r['official_reference']['grade'] for r in src)
        raw['official_vs_raw_reference_grade_agreement']=raw['official_vs_raw_reference_grade_agree']/len(src)
        raw['raw_reference_readouts']={}
        raw['same_raw_readouts_against_official']={}
        keys=list(src[0]['raw_source_analysis']['ahi'])
        for key in keys:
            for refkind,outkey in [('raw','raw_reference_readouts'),('official','same_raw_readouts_against_official')]:
                ref=np.array([r['raw_source_analysis']['reference_ahi'] if refkind=='raw' else r['official_reference']['ahi'] for r in src],float)
                pred=[r['raw_source_analysis']['ahi'][key] for r in src]
                cm=np.zeros((4,5),int)
                for x,y in zip(ref,pred):cm[grade(x),4 if y is None else grade(y)]+=1
                errs=np.array([p-t for p,t in zip(pred,ref) if p is not None])
                raw[outkey][key]=dict(n=len(src),valid=int(cm[:,:4].sum()),correct=int(np.trace(cm[:,:4])),
                                     acc=float(np.trace(cm[:,:4])/len(src)),ahi_mae=float(np.abs(errs).mean()),
                                     confusion_reference_by_prediction_with_failure=cm.tolist())
        rpeople,rperson=np.unique([r['canonical_person_id'] for r in src],return_inverse=True)
        rcounts=np.bincount(rperson,minlength=len(rpeople))
        rref=np.array([r['raw_source_analysis']['reference_grade'] for r in src])
        oref=np.array([r['official_reference']['grade'] for r in src])
        selected=['automatic','manual_sleep_previous','source_window_clusters','source_event_onset_sleep']
        rp_correct=[];op_correct=[];switch={}
        for key in selected:
            pred=np.array([grade(r['raw_source_analysis']['ahi'][key]) for r in src])
            rc=pred==rref;oc=pred==oref
            rp_correct.append(np.bincount(rperson,weights=rc,minlength=len(rpeople)))
            op_correct.append(np.bincount(rperson,weights=oc,minlength=len(rpeople)))
            switch[key]=dict(n=len(src),both_correct=int((rc&oc).sum()),official_only_correct=int((oc&~rc).sum()),
                             raw_only_correct=int((rc&~oc).sum()),neither_correct=int((~rc&~oc).sum()),
                             raw_minus_official_accuracy_pp=float(100*(rc.mean()-oc.mean())))
        rpc=np.column_stack(rp_correct);opc=np.column_stack(op_correct)
        rng2=np.random.default_rng(SEED+9);raw_samples=[];delta_samples=[]
        for _ in range(BOOTSTRAPS):
            ix=rng2.integers(0,len(rpeople),size=len(rpeople));den=rcounts[ix].sum()
            ra=rpc[ix].sum(axis=0)/den;oa=opc[ix].sum(axis=0)/den
            raw_samples.append(ra);delta_samples.append(100*(ra-oa))
        raw_samples=np.asarray(raw_samples);delta_samples=np.asarray(delta_samples)
        for i,key in enumerate(selected):
            raw['raw_reference_readouts'][key]['accuracy_cluster_bootstrap_95ci']=quantiles(raw_samples[:,i])
            switch[key]['raw_minus_official_accuracy_pp_cluster_bootstrap_95ci']=quantiles(delta_samples[:,i])
        raw['reference_switch_same_predictions']=switch
    out['bootstrap']=dict(unit='canonical participant; all available repeat visits sampled together',replicates=BOOTSTRAPS,seed=SEED,
                          confidence='percentile 95%; observational diagnostic counterfactuals, not independent causal attribution')
    return out

def case_mix(rows, reference_kind='official'):
    external=[r for r in rows if r['split']=='external' and r['official_reference']['available']
              and (reference_kind=='official' or r['raw_source_analysis'] is not None)]
    person_ids,person=np.unique([r['canonical_person_id'] for r in external],return_inverse=True)
    refs=np.array([r['official_reference']['grade'] if reference_kind=='official' else r['raw_source_analysis']['reference_grade'] for r in external]);preds=np.array([grade(r['original_auto']) for r in external])
    pr=np.zeros((len(person_ids),4),int);pc=np.zeros_like(pr)
    np.add.at(pr,(person,refs),1);ok=refs==preds;np.add.at(pc,(person[ok],refs[ok]),1)
    weights={'Athens_observed':[3,7,29,210],'MGH_observed':[141,286,421,145],'uniform_severity':[1,1,1,1]}
    out={};recalls=pc.sum(axis=0)/pr.sum(axis=0)
    rng=np.random.default_rng(SEED+1);samples=[]
    for _ in range(BOOTSTRAPS):
        ix=rng.integers(0,len(person_ids),size=len(person_ids));samples.append(pc[ix].sum(axis=0)/pr[ix].sum(axis=0))
    samples=np.asarray(samples)
    for k,w in weights.items():
        w=np.asarray(w,float);w=w/w.sum()
        out[k]=dict(weights=w.tolist(),expected_accuracy=float(w@recalls),cluster_bootstrap_95ci=quantiles(samples@w),
                    baseline_reference_kind=reference_kind,baseline_nights=len(external),
                    interpretation='Descriptive reweighting of existing pooled MESA/MrOS per-grade recalls; not a causal prediction for another center. Official and raw-reference branches remain separate.')
    return out

def main():
    path=HERE/'private/both_rows.jsonl';rows=[json.loads(s) for s in path.read_text().splitlines()]
    assert len(rows)==6337 and len({r['record_id'] for r in rows})==6337
    stage_patch=json.loads((HERE/'private/stage_known_readouts.json').read_bytes())
    assert stage_patch['status']=='COMPLETE' and stage_patch['source_rows_sha256']==sha(path)
    for r in rows:r['auto_stage_known']=stage_patch['rows'][r['record_id']]['ahi']
    cohorts=defaultdict(list)
    for r in rows:
        cohorts[r['cohort']].append(r)
        cohorts['SHHS_development' if r['split']=='dev' else 'MESA_MrOS_pooled'].append(r)
    out=dict(schema='benchmark_ahi_attribution_v1',source_rows_sha256=sha(path),run_sha256=sha(HERE/'private/both_RUN.json'),
             identity_audit_sha256=sha(HERE/'identity_audit.json'),groups={k:summarize(v) for k,v in cohorts.items()},
             stage_known_patch_sha256=sha(HERE/'private/stage_known_readouts.json'),
             case_mix_standardization=case_mix(rows),case_mix_standardization_raw_reference=case_mix(rows,'raw'),
             interpretation=['SHHS is VAL_SELECT development, not independent test.',
                             'Official AHI, original adjusted HDF labels, and all raw NSRR A/H are different references; the latter two do not silently replace the official endpoint.',
                             'Manual-source readouts are diagnostic interventions, not guaranteed attainable upper bounds.',
                             'Ordered ACC differences must not be added as independent causal contributions.',
                             'All raw-source clinical event counts use named A/H categories only, exclude Unsure, and do not requalify hypopnea by desaturation or arousal.'],
             script_sha256=sha(__file__))
    write(HERE/'benchmark_attribution.json',out)
    for k,v in out['groups'].items():
        print(k,v['official_reference_nights'],{m:round(v['readouts'][m]['accuracy_fixed_roster']*100,2) for m in METHODS},
              'raw_ref_agreement',v['raw_xml_diagnostic'].get('official_vs_raw_reference_grade_agreement'),flush=True)

if __name__=='__main__':main()
