"""Review completed screens, retaining every unresolved hit as a record HOLD.

Exports only aggregate baseline evidence and public query IDs. Protected target
identifiers, paths and per-target fingerprints remain in the private run tree.
The review is necessary but insufficient for production-reader admission.
"""
from pathlib import Path
from collections import Counter
import argparse,concurrent.futures,hashlib,json
from screen_event2000_batch import sha,dump


def read(p):return json.loads(p.read_text())


def source_signal_digests(r):
    values=[]
    if r.get('source_signal_sha256'):values.append(r['source_signal_sha256'])
    if '.mat' in r.get('source_file_sha256',{}):values.append(r['source_file_sha256']['.mat'])
    for f in r.get('source_files',[]):
        # APSAA binds original CSV archive members; PSG-Audio binds EDF/RML
        # source paths. Only native signal containers enter this hash family.
        name=f.get('source_path',f.get('member'))
        assert isinstance(name,str) and name,'UNKNOWN_SOURCE_FILE_PROVENANCE_SCHEMA'
        if name.lower().endswith(('.edf','.rec')):values.append(f['sha256'])
    return set(values)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['batch','baseline-cache','previous-exact','output']:p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();assert 'experiment_ready' not in a.output.resolve().parts
    b=read(a.batch/'batch.json');bp=read(a.batch/'baseline_progress.json');pp=read(a.batch/'public_progress.json')
    plan=read(a.batch/'public_targets.json');control=read(a.batch/'controls.json');nq=len(b['queries'])
    assert bp['status']==pp['status']=='COMPLETE' and not bp['errors'] and not pp['errors']
    assert bp['complete']==bp['expected']==5542 and pp['complete']==pp['expected']==len(plan['records'])
    assert bp['batch_sha256']==pp['batch_sha256']==control['batch_sha256']==plan['batch_sha256']==sha(a.batch/'batch.json')
    assert control['status']=='PASS' and pp['public_targets_sha256']==sha(a.batch/'public_targets.json')
    def baseline_pair(i):
        r=read(a.batch/'baseline_results'/f'{i:05}.json')
        assert r['ordinal']==i and r['status']=='SCREEN_COMPLETE' and r['query_templates']==nq and r['all_peak_cap'] is None
        content=(a.baseline_cache/'receipts'/f'{i:05}.json').read_bytes()
        assert r['private_cache_receipt_sha256']==hashlib.sha256(content).hexdigest()
        return r,json.loads(content)
    with concurrent.futures.ThreadPoolExecutor(max_workers=16) as pool:
        pairs=list(pool.map(baseline_pair,range(5542)))
        local=list(pool.map(read,[a.batch/'public_results'/f'{i:05}.json' for i in range(len(plan['records']))]))
    remote=[v[0] for v in pairs];baseline=[v[1] for v in pairs]
    for i,(r,target) in enumerate(zip(local,plan['records'])):
        assert r['ordinal']==i and r['status']=='SCREEN_COMPLETE' and r['query_templates']==nq and r['all_peak_cap'] is None
        assert (r['dataset_id'],r['record_id'])==(target['dataset_id'],target['record_id']) and r['payload_sha256']==target['sha256']
    prior=read(a.previous_exact);public_targets=list(prior['records'])
    for target in plan['records']:
        if target['cohort']!='new_candidates':continue
        path=Path(target['receipt_path']);assert sha(path)==target['receipt_sha256'];receipt=read(path)
        r=receipt['record'];public_targets.append({'dataset_id':r['dataset_id'],'record_id':r['record_id'],
          'source_signal_digests':list(source_signal_digests(r)),'full32_channel_sha256':r['source_channel_sha256'],
          'trimmed32_channel_sha256':r['trimmed_channel_sha256'],'shape':r['normalized_shape']})
    hits=Counter();strong=Counter()
    for result in remote+local:
        for hit in result['candidates']:
            index=hit['record_index'];assert 0<=index<len(b['records'])
            assert b['queries'][hit['template_id']]['record_index']==index
            hits[index]+=1;strong[index]+=bool(hit['strong_candidate'])
    decisions=[]
    for i,owner in enumerate(b['records']):
        path=Path(owner['receipt_path']);assert sha(path)==owner['receipt_sha256'];receipt=read(path)
        assert receipt['status']=='CANDIDATE_MATH_CPU_PASS_NOT_ADMITTED';r=receipt['record']
        assert (r['dataset_id'],r['record_id'])==(owner['dataset_id'],owner['record_id'])
        exact=[];digests=source_signal_digests(r)
        for target in public_targets:
            if (target['dataset_id'],target['record_id'])==(r['dataset_id'],r['record_id']):continue
            other=set(target.get('source_signal_digests',[]))
            if target.get('source_signal_sha256'):other.add(target['source_signal_sha256'])
            if digests&other:exact.append('public_source_container')
            if r['normalized_shape']==target['shape'] and r['source_channel_sha256']==target.get('full32_channel_sha256'):exact.append('public_full_physical32')
        for target in baseline:
            if target['shape']==[4,r['normalized_shape'][1]-57600] and target['previous_channel_sha256']==r['trimmed_channel_sha256']:exact.append('baseline_trimmed_physical32')
        regions={q['region'] for q in b['queries'] if q['record_index']==i};adequate=regions=={0,1,2}
        passed=adequate and not exact and not hits[i]
        decisions.append({'dataset_id':r['dataset_id'],'record_id':r['record_id'],'candidate_receipt_sha256':owner['receipt_sha256'],
          'all_three_temporal_regions_screened':adequate,'template_count':len(owner['template_ids']),
          'native32_candidate_count':hits[i],'strong_candidate_count':strong[i],'exact_signal_identity_hits':len(exact),
          'unresolved_candidate':bool(hits[i]),'duplicate_review':'PASS' if passed else 'HOLD',
          'reason':'No exact identity or qualifying native32 candidate in the complete bounded screen.' if passed else 'Insufficient coverage, exact match or unresolved native32 candidate; no admission.'})
    result={'status':'COMPLETE_DUPLICATE_REVIEW_NOT_FINAL_ADMISSION','query_records':len(b['records']),'query_templates':nq,
      'baseline_records':5542,'baseline_cohort_counts':dict(Counter(r['cohort'] for r in remote)),
      'public_waveform_target_records':len(local),'public_target_groups':dict(Counter(r['cohort'] for r in local)),
      'previous_public_exact_source_records':len(prior['records']),'labels_used_for_templates':False,
      'coarse_peaks':sum(r['coarse_peaks'] for r in remote+local),'native_peaks_checked':sum(r['native_peaks_checked'] for r in remote+local),
      'native32_candidates':sum(hits.values()),'strong_candidates':sum(strong.values()),'peak_cap':None,
      'method':'three600s_regions_two_features_all_coarse_peaks_all_native32_lags',
      'coarse_thresholds':{'SpO2_mean':.90,'Thor_abs_derivative':.85},'single_resp_review_threshold':.95,'two_resp_shared_lag_strong_threshold':.995,
      'record_decisions':decisions,'controls':control,'experiment_ready':False,
      'evidence_sha256':{name:sha(a.batch/name) for name in ['batch.json','baseline_progress.json','public_progress.json','public_targets.json','controls.json']},
      'previous_public_exact_manifest_sha256':sha(a.previous_exact),'review_script_sha256':sha(Path(__file__)),
      'protected_target_identifiers_paths_fingerprint_lists_published':False,
      'limitations':['Only selected600s query regions, not proof against arbitrary short crops, nonlinear time warps or different-night same-person overlap.',
        'Full waveform comparison covers the5542current registered MESA/MrOS sources; full SHHS waveform screening has not been performed.',
        'Native file hashes are compared only where a source signal container fingerprint exists; HDF/WFDB versus EDF identity requires waveform comparisons.',
        'All candidate hits stay HOLD until independent resolution; this review does not itself authorize experiment-ready admission.']}
    dump(a.output,result);print(json.dumps({'records':len(decisions),'decisions':dict(Counter(r['duplicate_review'] for r in decisions)),'candidates':sum(hits.values())}),flush=True)


if __name__=='__main__':main()
