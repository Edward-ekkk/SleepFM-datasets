"""Stage passing APSAA metadata and verify a reader using a separate private cache."""
import os
for k in ['OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS']:os.environ[k]='1'
os.environ['CUDA_VISIBLE_DEVICES']=''
from pathlib import Path
import argparse,copy,hashlib,importlib.util,json,math,shutil,sys
import numpy as np

def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(8*1024**2),b''):h.update(b)
    return h.hexdigest()
def read(p):return json.loads(p.read_text())
def rows(p):return [json.loads(s) for s in p.read_text().splitlines() if s.strip()]
def dump(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,indent=2,allow_nan=False)+'\n')
def write_rows(p,rs):p.write_text(''.join(json.dumps(r,allow_nan=False)+'\n' for r in rs))
def copy_verified(src,dest,digest):
    assert sha(src)==digest
    dest.parent.mkdir(parents=True,exist_ok=True)
    if dest.exists():assert sha(dest)==digest
    else:shutil.copyfile(src,dest)
    assert sha(dest)==digest

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run-root',type=Path,required=True);p.add_argument('--required-admissions',type=Path,required=True);a=p.parse_args()
    run=a.run_root.resolve();root=run/'staging/dataset';out=root/'experiment_ready/event2000_apsaa_b002'
    cache=run/'apsaa_tail_private_payload_cache';candidate=root/'candidates/apsaa_tail_v2';ref=run/'reference_code'
    native=run/'qc/APSAA_tail_v2';screen=run/'private_dedup/apsaa_tail_batch001'
    assert not out.exists() and not cache.exists(),'IMMUTABLE_STAGING_OR_CACHE_ALREADY_EXISTS'
    sys.path.insert(0,str(run/'apsaa_tail_variant_v2'))
    from check_event2000_current_candidate import load_model
    version=read(candidate/'build_code_proof.json');summary=read(candidate/'build_summary.json')
    assert summary['status']=='CANDIDATES_REVIEWED_NOT_ADMITTED' and summary['processed']==7
    source=read(native/'native_preflight_summary.json');download=read(run/'quarantine/APSAA/download_receipt.json')
    assert source['records']==7 and source['source_cohort_records']==32 and source['archive']['official_MD5_verified'] and source['archive']['all_members_CRC_verified']
    assert source['archive']['sha256']==download['sha256']
    assert download['status']=='COMPLETE_OFFICIAL_MD5_ALL_ZIP_CRC_PASS_NOT_ADMITTED'
    independent_path=run/'public_evidence/apsaa_tail_v2_independent_candidate_review.json'
    independent=read(independent_path)
    assert independent['status']=='INDEPENDENT_FULL_SOURCE_TAIL_BOUNDARY_CANDIDATE_REVIEW_NOT_ADMITTED'
    assert independent['official_archive_sha256']==download['sha256'] and len(independent['records'])==7
    independent_records={r['record_id']:r for r in independent['records']}
    review_path=run/'public_evidence/apsaa_tail_batch001_duplicate_review.json';review=read(review_path)
    assert review['status']=='COMPLETE_DUPLICATE_REVIEW_NOT_FINAL_ADMISSION' and review['baseline_records']==5542
    for name,digest in review['evidence_sha256'].items():assert sha(screen/name)==digest
    batch=read(screen/'batch.json');targets=read(screen/'public_targets.json');required=read(a.required_admissions);assert required['record_count']>=1573
    assert targets['all_previously_admitted_public_records_represented'] and targets['required_admitted_public_record_count']==1573
    assert targets['required_admissions_sha256']==sha(run/'required_public_admissions_1573.json')
    def canonical(r):return ({'isleeps_combined':'iSLEEPS','richsleep':'RICHSLEEP'}.get(r['dataset_id'],r['dataset_id']),r['record_id'])
    assert {canonical(r) for r in required['records']}<={canonical(r) for r in targets['records']}
    owners={r['record_id']:r for r in batch['records']};selected=[]
    for decision in review['record_decisions']:
        if decision['duplicate_review']!='PASS':continue
        rid=decision['record_id'];owner=owners[rid];receipt=candidate/'record_receipts'/(rid+'.json')
        assert sha(receipt)==owner['receipt_sha256']==decision['candidate_receipt_sha256']
        independent_record=independent_records[rid]
        assert independent_record['receipt_sha256']==sha(receipt)
        assert independent_record['independent_full_original_signal_resampling_equal']
        assert independent_record['independent_full_original_labels_and_unknown_masks_equal']
        v=read(receipt);r=v['record'];assert r['dataset_id']=='APSAA' and v['build_code_proof']==version
        assert v['status']=='CANDIDATE_MATH_CPU_PASS_NOT_ADMITTED' and r['four_channel_ready']
        assert all(v['CURRENT_proof'][k] for k in ['all_normalized_samples_equal_actual_CURRENT','all_input_starts_equal_actual_CURRENT','all_targets_equal_actual_CURRENT'])
        assert v['CURRENT_proof']['parameters']==84082 and r['references'][0]['supervised_windows']>0
        audit_path=native/rid/'native_preflight.json';audit=read(audit_path)
        assert sha(audit_path)==v['native_audit_sha256']==r['native_audit_sha256']
        assert audit['status']=='NATIVE_RETAINED_CLOCK_BOUNDARY_PASS_NOT_ADMITTED' and not audit['hold_reasons']
        assert audit['original_strict_preflight_sha256']==independent_record['original_strict_preflight_sha256']
        assert independent_record['retained_clock_signal_and_label_samples_unchanged']
        assert not independent_record['out_of_clock_respiratory_events_intersecting_retained_clock']
        assert audit['native_intervals_sha256']==v['native_intervals_sha256']==sha(native/rid/'native_intervals.private.jsonl')
        assert [c['canonical_channel'] for c in r['channels']]==['Flow','SpO2','Thor','Abdo']
        assert [c['native_fs_hz'] for c in r['channels']]==[50,3,50,50]
        assert r['source_label_resolution_seconds']==1 and not r['original_pre_export_clock_available']
        assert not r['public_payload_redistribution_permitted'] and not r['manual_sleep_reference_ready']
        selected.append((v,decision,audit))
    assert selected,'NO_RECORD_PASSED_ALL_GATES'
    out.mkdir(parents=True);cache.mkdir()
    copy_verified(ref/'dataset/experiment_ready/common.py',root/'experiment_ready/common.py',sha(ref/'dataset/experiment_ready/common.py'))
    for name in ['reader.py','rebuild.py','stage.py']:copy_verified(Path(__file__).with_name(name),out/name,sha(Path(__file__).with_name(name)))
    code=out/'rebuild_code';code.mkdir()
    for name,src in [('inspect_apsaa_native.py',run/'scripts/inspect_apsaa_native.py'),
                     ('original_boundary_review.py',run/'run_apsaa_tail_candidates_v2.py'),
                     ('build_apsaa_candidate.py',run/'apsaa_tail_variant_v2/build_apsaa_candidate.py'),
                     ('check_event2000_current_candidate.py',run/'apsaa_tail_variant_v2/check_event2000_current_candidate.py')]:
        copy_verified(src,code/name,sha(src))
    assert sha(code/'inspect_apsaa_native.py')==version['native_auditor']
    assert sha(code/'build_apsaa_candidate.py')==version['builder']
    assert sha(code/'check_event2000_current_candidate.py')==version['checker']
    assert sha(ref/'SHA256.json')==version['reference_code_manifest']=='2fc4ab49fa70a621834b99120089827b6762c8185a164237283df8011f575e3e'
    for name,digest in read(ref/'SHA256.json').items():copy_verified(ref/name,code/'reference'/name,digest)
    copy_verified(ref/'SHA256.json',code/'reference/SHA256.json',sha(ref/'SHA256.json'))
    dump(code/'CODE_SHA256.json',{f.relative_to(code).as_posix():sha(f) for f in sorted(code.rglob('*')) if f.is_file()})
    copy_verified(review_path,out/'duplicate_review.json',sha(review_path))
    copy_verified(independent_path,out/'independent_source_validation.json',sha(independent_path))
    dump(out/'official_archive_validation.json',dict(source,download_receipt=download))
    dump(out/'executed_build_code.json',version)
    registry=[];payloads=[];native_proofs=[];current_proofs=[]
    for v,d,audit in selected:
        r=copy.deepcopy(v['record']);r.pop('native_cache_path',None)
        for field,category in [('signal_path','signals'),('plan_path','plans'),('source_intervals_path','source_intervals')]:
            src=(root/r[field]).resolve();assert src.is_relative_to(root)
            digest=r[field.replace('_path','_sha256')]
            rel=(out/category/'APSAA'/src.name).relative_to(root).as_posix();dest=cache/rel
            copy_verified(src,dest,digest);r[field]=rel
            payloads.append(dict(path=rel,sha256=digest,bytes=dest.stat().st_size,dataset_id='APSAA',record_id=r['record_id']))
        published_audit=copy.deepcopy(audit)
        # Source event rows remain private. Publish aggregate audit facts only.
        published_audit['out_of_clock_event_count']=len(published_audit.pop('events_outside_common_clock'))
        published_audit['private_full_audit_sha256']=v['native_audit_sha256']
        native_proofs.append(published_audit)
        current_proofs.append(dict(v['CURRENT_proof'],record_id=r['record_id']))
        r.update(protocol='event2000_source_rebuild_window_v1',registry_state='FINAL',inference_ready=True,event_training_ready=True,
                 duplicate_review=d,training_split_assignment=None,hold_reasons=[],clinical_AHI3A_equivalence=False,
                 publication_mode='official_source_rebuild_private_cache',
                 participant_identity_scope='Publisher one-subject-per-folder identifiers; independent people and cross-night identity are not proven by waveform deduplication.')
        registry.append(r)
    write_rows(out/'native_source_validation.jsonl',native_proofs)
    write_rows(out/'actual_CURRENT_candidate_validation.jsonl',current_proofs)
    evidence=[dict(path=(out/n).relative_to(root).as_posix(),sha256=sha(out/n)) for n in
      ['duplicate_review.json','native_source_validation.jsonl','actual_CURRENT_candidate_validation.jsonl','executed_build_code.json','official_archive_validation.json','independent_source_validation.json']]
    for r in registry:r['admission_evidence']=evidence
    for name in ['registry.jsonl','inference_registry.jsonl']:write_rows(out/name,registry)
    write_rows(out/'payloads.jsonl',payloads)
    counts=dict(event_records=len(registry),inference_records=len(registry),by_dataset={'APSAA':len(registry)},
      inference_windows=sum(r['strict_inference_windows'] for r in registry),
      supervised_windows=sum(r['references'][0]['supervised_windows'] for r in registry),
      class_counts=[sum(r['references'][0]['class_counts'][k] for r in registry) for k in [0,1]])
    admission=dict(status='FINAL',protocol='event2000_source_rebuild_window_v1',publication_mode='official_source_rebuild_private_cache',
      counts=counts,registry_hashes={(out/n).relative_to(root).as_posix():sha(out/n) for n in ['registry.jsonl','inference_registry.jsonl']},
      admission_evidence=evidence,payload_manifest_path=(out/'payloads.jsonl').relative_to(root).as_posix(),
      payload_manifest_sha256=sha(out/'payloads.jsonl'),reader_sha256=sha(out/'reader.py'),
      official_archive_sha256=download['sha256'],rebuild_code_manifest_sha256=sha(code/'CODE_SHA256.json'),
      rebuild_entrypoint_sha256=sha(out/'rebuild.py'),source_acquisition_records_not_people_or_windows=True,
      manual_sleep_TST_AHI_reference_available=False,cohort_domain_and_native_reference_explicitly_required=True,
      existing_training_splits_changed=False,training_started=False,public_raw_or_transformed_timeseries_redistribution_permitted=False)
    dump(out/'admission.json',admission)
    # A sealed staging admission is not in the aggregate experiment index.
    spec=importlib.util.spec_from_file_location('apsaa_private_cache_reader',out/'reader.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    model,train,_=load_model(ref)
    import torch
    torch.set_num_threads(1);results=[]
    for r in registry:
        opts=dict(dataset_id='APSAA',person_ids=[r['person_group_id']],domain=r['required_domain'],dataset_root=root,payload_root=cache)
        inference=module.Event2000WindowDataset(out/'inference_registry.jsonl',mode='inference',**opts)
        supervised=module.Event2000WindowDataset(out/'registry.jsonl',mode='supervised',reference=r['references'][0]['reference'],**opts)
        with np.load(cache/r['signal_path'],allow_pickle=False) as z:x=z['x']
        with np.load(cache/r['plan_path'],allow_pickle=False) as z:starts=z['input_starts_seconds'];target=z['v0_respiratory_target']
        for i,start in enumerate(starts):np.testing.assert_array_equal(inference[i],x[:,start*32:(start+80)*32])
        known=np.flatnonzero(target>=0);assert len(supervised)==len(known)
        for i,j in enumerate(known):
            value,label=supervised[i];np.testing.assert_array_equal(value,x[:,starts[j]*32:(starts[j]+80)*32]);assert label==target[j]
        ids={0,len(supervised)//2,len(supervised)-1}
        for label in [0,1]:
            available=np.flatnonzero(supervised.targets[0]==label)
            if len(available):ids.add(int(available[0]))
        samples=[supervised[i] for i in sorted(ids)]
        with torch.inference_mode():
            logits=model(torch.from_numpy(np.stack([x for x,y in samples])))['main_logits'];assert torch.isfinite(logits).all()
            loss=float(train.focal(logits,torch.tensor([int(y) for x,y in samples]),torch.ones(2)));assert math.isfinite(loss)
        for change in [dict(domain='unconfirmed_domain'),dict(reference='unconfirmed_reference'),dict(payload_root=root),dict(payload_root=None)]:
            changed=dict(opts,mode='supervised',reference=r['references'][0]['reference']);changed.update(change)
            try:module.Event2000WindowDataset(out/'registry.jsonl',**changed)
            except ValueError:pass
            else:raise AssertionError('SOURCE_CACHE_DOMAIN_OR_REFERENCE_GUARD_MISSING')
        inference.close();supervised.close()
        results.append(dict(record_id=r['record_id'],status='PASS',all_inference_windows_checked=len(starts),
          all_supervised_windows_checked=len(known),unknown_windows_not_exposed_for_loss=int((target<0).sum()),CPU_forwarded=len(ids),CPU_loss=loss))
        print('FINAL_PRIVATE_CACHE_READER_PASS',r['record_id'],flush=True)
    dump(out/'final_reader_CPU_validation.json',dict(status='PASS',records=results,admission_sha256=sha(out/'admission.json'),
      reader_sha256=sha(out/'reader.py'),reference_code_manifest_sha256=sha(ref/'SHA256.json'),fresh_parameters=84082,
      training_performed=False,checkpoint_loaded=False,GPU_used=False,all_windows_checked=True,
      stage_script_sha256=sha(Path(__file__)),required_admissions_sha256=sha(a.required_admissions),
      all_latest_admitted_public_records_in_frozen_screen=True,private_payload_backend_used=True,
      public_metadata_roundtrip_and_independent_rebuild_completed=False))
    print(json.dumps(dict(status='STAGED_PRIVATE_CACHE_READER_VERIFIED_NOT_PUBLISHED',counts=counts)),flush=True)

if __name__=='__main__':main()
