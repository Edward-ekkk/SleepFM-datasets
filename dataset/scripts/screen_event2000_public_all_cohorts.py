"""Freeze every configured new cohort plus prior public records for deduplication.

Previously admitted canonical records must all be represented. Numerical
screening uses the unchanged audited public scanner and native32 algorithm.
"""
from pathlib import Path
import json
import screen_event2000_batch as screen
import screen_event2000_public as core


def canonical(dataset,record):
    return ({'isleeps_combined':'iSLEEPS','richsleep':'RICHSLEEP'}.get(dataset,dataset),record)


def prepare(a):
    dest=a.output/'public_targets.json';assert not dest.exists(),'IMMUTABLE_PUBLIC_TARGET_SET_ALREADY_EXISTS'
    prior=json.loads((a.previous/'manifest.json').read_text());assert len(prior['records'])==305 and prior['labels_read'] is False
    targets=[];versions={}
    for r in prior['records']:
        path=(a.previous/r['comparison_path']).resolve();assert path.is_relative_to(a.previous.resolve())
        assert screen.sha(path)==r['comparison_sha256']
        targets.append({'dataset_id':r['dataset_id'],'record_id':r['record_id'],'path':str(path),'sha256':r['comparison_sha256'],
          'format':'npz','cohort':'previous_public','source_published_sha256':r['source_signal_sha256'],'clock_offset_seconds':r['clock_offset_seconds']})
    roots=[a.candidates]+a.extra_candidates
    assert len({p.resolve() for p in roots})==len(roots),'DUPLICATE_CANDIDATE_ROOT'
    for root in roots:
        version=json.loads((root/'build_code_proof.json').read_text());versions[root.name]=version
        for p in sorted((root/'record_receipts').glob('*.json')):
            receipt=json.loads(p.read_text())
            if receipt['status']!='CANDIDATE_MATH_CPU_PASS_NOT_ADMITTED' or receipt['build_code_proof']!=version:continue
            r=receipt['record'];path=Path(r['native_cache_path']);assert screen.sha(path)==r['native_cache_sha256']
            targets.append({'dataset_id':r['dataset_id'],'record_id':r['record_id'],'path':str(path),'sha256':r['native_cache_sha256'],
              'format':'npy','cohort':'new_candidates','receipt_path':str(p),'receipt_sha256':screen.sha(p),'clock_offset_seconds':0})
    ids=[canonical(r['dataset_id'],r['record_id']) for r in targets];assert len(ids)==len(set(ids)),'DUPLICATE_CANONICAL_PUBLIC_TARGET'
    batch=json.loads((a.output/'batch.json').read_text())
    assert {canonical(r['dataset_id'],r['record_id']) for r in batch['records']}<=set(ids)
    required=json.loads(a.required_admissions.read_text());assert required['status']=='PUBLISHED_INFERENCE_REGISTRY_SNAPSHOT'
    required_ids={canonical(r['dataset_id'],r['record_id']) for r in required['records']}
    assert len(required_ids)==required['record_count']
    assert required_ids<=set(ids),'PREVIOUSLY_ADMITTED_RECORD_MISSING_FROM_COMPARISON_SET'
    screen.dump(dest,{'records':targets,'batch_sha256':screen.sha(a.output/'batch.json'),
      'previous_manifest_sha256':screen.sha(a.previous/'manifest.json'),'candidate_code_proofs':versions,
      'required_admitted_public_record_count':len(required_ids),'required_admissions_sha256':screen.sha(a.required_admissions),
      'all_previously_admitted_public_records_represented':True,'labels_read':False,'script_sha256':screen.sha(Path(__file__)),
      'shared_public_scan_script_sha256':screen.sha(Path(core.__file__))})
    print('PUBLIC_ALL_COHORTS_TARGETS_PREPARED',len(targets),'REQUIRED_ADMITTED',len(required_ids),flush=True)


def run(a):return core.run(a)
