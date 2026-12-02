"""Stage only duplicate-review PASS records and verify the final reader on CPU.

Output is an isolated staging dataset tree, not the publication checkout. The
published aggregate index must not change until upload and roundtrip succeed.
"""
import os
for key in ['OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS']:os.environ[key]='1'
os.environ['CUDA_VISIBLE_DEVICES']=''
from pathlib import Path
from collections import Counter
import argparse,importlib.util,json,math,shutil,sys
import numpy as np
from check_event2000_current_candidate import load_model,sha
from screen_event2000_batch import dump
from screen_event2000_public_all_cohorts import canonical


def rows(path,records):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(''.join(json.dumps(r,allow_nan=False)+'\n' for r in records))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['batch','review','candidate-root','reference-code','output','required-admissions']:p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();out=a.output.resolve();root=out.parents[1]
    assert out.parent.name=='experiment_ready' and 'staging' in out.parts,'ISOLATED_STAGING_TREE_REQUIRED'
    assert not out.exists(),'IMMUTABLE_RELEASE_DESTINATION_EXISTS'
    batch=json.loads((a.batch/'batch.json').read_text());review=json.loads(a.review.read_text())
    assert review['status']=='COMPLETE_DUPLICATE_REVIEW_NOT_FINAL_ADMISSION'
    assert review['evidence_sha256']['batch.json']==sha(a.batch/'batch.json')
    plan=json.loads((a.batch/'public_targets.json').read_text())
    assert sha(a.batch/'public_targets.json')==review['evidence_sha256']['public_targets.json']
    assert plan['all_previously_admitted_public_records_represented']
    latest=json.loads(a.required_admissions.read_text())
    assert latest['status']=='PUBLISHED_INFERENCE_REGISTRY_SNAPSHOT'
    target_ids={canonical(r['dataset_id'],r['record_id']) for r in plan['records']}
    assert {canonical(r['dataset_id'],r['record_id']) for r in latest['records']}<=target_ids,'NEW_ADMISSION_SINCE_FROZEN_SCREEN_REQUIRES_ADDITIONAL_SCREEN'
    decision={(r['dataset_id'],r['record_id']):r for r in review['record_decisions']}
    chosen=[]
    for owner in batch['records']:
        d=decision[(owner['dataset_id'],owner['record_id'])]
        if d['duplicate_review']!='PASS':continue
        receipt=Path(owner['receipt_path']);assert sha(receipt)==owner['receipt_sha256']==d['candidate_receipt_sha256']
        v=json.loads(receipt.read_text());assert v['status']=='CANDIDATE_MATH_CPU_PASS_NOT_ADMITTED'
        assert v['CURRENT_proof']['all_targets_equal_actual_CURRENT'] and v['CURRENT_proof']['parameters']==84082
        assert v['record']['four_channel_ready'] and v['record']['references'][0]['supervised_windows']>0
        chosen.append((v,d))
    assert chosen,'NO_RECORD_PASSED_ALL_PRE_READER_GATES'
    out.mkdir(parents=True);common=root/'experiment_ready/common.py';source_common=a.reference_code/'dataset/experiment_ready/common.py'
    if common.exists():assert sha(common)==sha(source_common)
    else:shutil.copyfile(source_common,common)
    shutil.copyfile(Path(__file__).with_name('event2000_reader.py'),out/'reader.py')
    shutil.copyfile(a.review,out/'duplicate_review.json')
    registry=[];native_proofs=[];current_proofs=[];payloads=[]
    for v,d in chosen:
        r=dict(v['record']);r.pop('native_cache_path',None)
        for field,category in [('signal_path','signals'),('plan_path','plans'),('source_intervals_path','source_intervals')]:
            source=(a.candidate_root/r[field]).resolve();assert source.is_relative_to(a.candidate_root.resolve())
            digest=r[field.replace('_path','_sha256')];assert sha(source)==digest
            dest=out/category/r['dataset_id']/source.name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,dest)
            assert sha(dest)==digest;r[field]=dest.relative_to(root).as_posix()
            payloads.append({'path':r[field],'sha256':digest,'bytes':dest.stat().st_size,'dataset_id':r['dataset_id'],'record_id':r['record_id']})
        # First implementation releases PhysioNet native audits embedded in receipts.
        # PSG-Audio needs its separate native_audit proof copied and grouping reviewed.
        assert r['dataset_id']=='PHYSIONET_2018','PSG_AUDIO_GROUPING_AND_NATIVE_PROOF_RELEASE_NOT_YET_IMPLEMENTED'
        native_proofs.append(v['native_audit']);current_proofs.append(dict(v['CURRENT_proof'],record_id=r['record_id']))
        r.update(protocol='event2000_native_window_v1',registry_state='FINAL',inference_ready=True,event_training_ready=True,
          duplicate_review=d,training_split_assignment=None,hold_reasons=[],clinical_AHI3A_equivalence=False,
          participant_identity_scope='Original source record ID; different-night same-person identity is not proven by waveform deduplication.')
        registry.append(r)
    rows(out/'native_source_validation.jsonl',native_proofs);rows(out/'actual_CURRENT_candidate_validation.jsonl',current_proofs)
    dump(out/'executed_build_code.json',batch['candidate_code_proof'])
    evidence=[{'path':(out/name).relative_to(root).as_posix(),'sha256':sha(out/name)} for name in
      ['duplicate_review.json','native_source_validation.jsonl','actual_CURRENT_candidate_validation.jsonl','executed_build_code.json']]
    for r in registry:r['admission_evidence']=evidence
    for name in ['registry.jsonl','inference_registry.jsonl']:rows(out/name,registry)
    rows(out/'payloads.jsonl',payloads)
    counts={'event_records':len(registry),'inference_records':len(registry),'by_dataset':dict(Counter(r['dataset_id'] for r in registry)),
      'inference_windows':sum(r['strict_inference_windows'] for r in registry),
      'supervised_windows':sum(r['references'][0]['supervised_windows'] for r in registry),
      'class_counts':[sum(r['references'][0]['class_counts'][k] for r in registry) for k in [0,1]]}
    admission={'status':'FINAL','protocol':'event2000_native_window_v1','counts':counts,
      'registry_hashes':{(out/name).relative_to(root).as_posix():sha(out/name) for name in ['registry.jsonl','inference_registry.jsonl']},
      'admission_evidence':evidence,'payload_manifest_path':(out/'payloads.jsonl').relative_to(root).as_posix(),
      'payload_manifest_sha256':sha(out/'payloads.jsonl'),'reader_sha256':sha(out/'reader.py'),
      'source_acquisition_records_not_people_or_windows':True,'manual_sleep_TST_AHI_reference_available':False,
      'cohort_domain_and_native_reference_explicitly_required':True,'existing_training_splits_changed':False,'training_started':False}
    dump(out/'admission.json',admission)
    # FINAL here seals the selected artifacts, but this isolated tree is not a
    # published/admitted goal contribution. Any reader failure leaves it unpublished.
    spec=importlib.util.spec_from_file_location('event2000_release_reader',out/'reader.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    model,train,code=load_model(a.reference_code)
    import torch
    torch.set_num_threads(1);results=[]
    for r in registry:
        args={'dataset_id':r['dataset_id'],'person_ids':[r['person_group_id']],'domain':r['required_domain'],'dataset_root':root}
        inference=module.Event2000WindowDataset(out/'inference_registry.jsonl',mode='inference',**args)
        supervised=module.Event2000WindowDataset(out/'registry.jsonl',mode='supervised',reference=r['references'][0]['reference'],**args)
        with np.load(root/r['signal_path'],allow_pickle=False) as z:x=z['x']
        with np.load(root/r['plan_path'],allow_pickle=False) as z:starts=z['input_starts_seconds'];target=z['v0_respiratory_target']
        assert len(inference)==len(starts) and len(supervised)==int((target>=0).sum())
        for i,start in enumerate(starts):np.testing.assert_array_equal(inference[i],x[:,start*32:(start+80)*32])
        for i,plan_index in enumerate(np.flatnonzero(target>=0)):
            value,label=supervised[i];start=starts[plan_index];np.testing.assert_array_equal(value,x[:,start*32:(start+80)*32]);assert label==target[plan_index]
        ids={0,len(supervised)//2,len(supervised)-1}
        for label in [0,1]:
            available=np.flatnonzero(supervised.targets[0]==label)
            if len(available):ids.add(int(available[0]))
        samples=[supervised[i] for i in sorted(ids)];xx=np.stack([v for v,y in samples]);yy=np.array([y for v,y in samples],np.int64)
        with torch.inference_mode():
            logits=model(torch.from_numpy(xx))['main_logits'];assert torch.isfinite(logits).all()
            loss=float(train.focal(logits,torch.from_numpy(yy),torch.ones(2)));assert math.isfinite(loss)
        # Exercise actual release guards, not a second permissive reader.
        for change in [{'domain':'unconfirmed_domain'},{'reference':'unconfirmed_reference'}]:
            opts=dict(args,mode='supervised',reference=r['references'][0]['reference']);opts.update(change)
            try:module.Event2000WindowDataset(out/'registry.jsonl',**opts)
            except ValueError:pass
            else:raise AssertionError('EXPLICIT_DOMAIN_OR_REFERENCE_GUARD_MISSING')
        inference.close();supervised.close()
        results.append({'record_id':r['record_id'],'all_inference_windows_checked':len(starts),'all_supervised_windows_checked':len(supervised),
          'unknown_windows_not_exposed_for_loss':int((target<0).sum()),'CPU_forwarded':len(ids),'CPU_loss':loss,'status':'PASS'})
        print('FINAL_READER_CPU_PASS',r['record_id'],flush=True)
    dump(out/'final_reader_CPU_validation.json',{'status':'PASS','records':results,'admission_sha256':sha(out/'admission.json'),
      'reader_sha256':sha(out/'reader.py'),'reference_code_manifest_sha256':sha(a.reference_code/'SHA256.json'),
      'fresh_parameters':84082,'training_performed':False,'checkpoint_loaded':False,'GPU_used':False,'all_windows_checked':True,
      'publication_and_roundtrip_completed':False,'stage_script_sha256':sha(Path(__file__)),
      'required_admissions_sha256':sha(a.required_admissions),'all_latest_admitted_public_records_in_frozen_screen':True})
    print(json.dumps({'status':'STAGED_READER_VERIFIED_NOT_PUBLISHED','counts':counts,'output':str(out)}),flush=True)


if __name__=='__main__':main()
