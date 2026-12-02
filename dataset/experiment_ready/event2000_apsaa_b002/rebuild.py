"""Rebuild licensed APSAA payloads in a private cache from the official ZIP.

Published metadata and code are sufficient; no original or derived timeseries
are downloaded from GitHub. An existing private cache is verified, not replaced.
"""
from pathlib import Path
import argparse,hashlib,json,shutil,subprocess,sys
from decimal import Decimal

def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(8*1024**2),b''):h.update(b)
    return h.hexdigest()

def relative(root,name):
    p=(root/name).resolve();assert p.is_relative_to(root.resolve()),'PATH_OUTSIDE_CACHE'
    return p

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--release',type=Path,default=Path(__file__).resolve().parent)
    parser.add_argument('--archive',type=Path,required=True)
    parser.add_argument('--cache',type=Path,required=True)
    a=parser.parse_args();release=a.release.resolve();cache=a.cache.resolve()
    dataset=release.parents[1]
    assert not cache.is_relative_to(dataset),'KEEP_PAYLOAD_CACHE_OUTSIDE_PUBLIC_DATASET'
    admission=json.loads((release/'admission.json').read_text())
    assert admission['status']=='FINAL' and admission['protocol']=='event2000_source_rebuild_window_v1'
    assert admission['publication_mode']=='official_source_rebuild_private_cache'
    manifest=relative(dataset,admission['payload_manifest_path'])
    assert sha(manifest)==admission['payload_manifest_sha256']
    registry=release/'registry.jsonl'
    assert sha(registry)==admission['registry_hashes'][registry.relative_to(dataset).as_posix()]
    records=[json.loads(s) for s in registry.read_text().splitlines()]
    payloads=[json.loads(s) for s in manifest.read_text().splitlines()]
    assert len({(r['dataset_id'],r['record_id']) for r in records})==len(records)
    assert all(r['dataset_id']=='APSAA' for r in records)
    assert len(payloads)==len({p['path'] for p in payloads})==3*len(records)
    code=release/'rebuild_code';code_manifest=code/'CODE_SHA256.json'
    assert sha(code_manifest)==admission['rebuild_code_manifest_sha256']
    for name,digest in json.loads(code_manifest.read_text()).items():assert sha(relative(code,name))==digest,'REBUILD_CODE_CHANGED'
    assert sha(Path(__file__))==admission['rebuild_entrypoint_sha256']
    archive_sha=sha(a.archive)
    assert archive_sha==admission['official_archive_sha256'],'OFFICIAL_ARCHIVE_SHA256_MISMATCH'
    work=cache/'private_rebuild_work';assert not work.exists(),'USE_A_FRESH_REBUILD_CACHE'
    work.mkdir(parents=True)
    native=work/'native_audit';candidate=work/'staging/dataset/candidates/apsaa_rebuild'
    subprocess.run([sys.executable,'-u',str(code/'inspect_apsaa_native.py'),'--archive',str(a.archive),
                    '--output',str(native)],check=True)
    strict_summary=json.loads((native/'native_preflight_summary.json').read_text())
    assert strict_summary['records']==32
    reviewed=work/'native_tail_audit';reviewed.mkdir()
    tail_summary=dict(strict_summary,records=len(records),source_cohort_records=32)
    (reviewed/'native_preflight_summary.json').write_text(json.dumps(tail_summary,indent=2)+'\n')
    for record in records:
        rid=record['record_id'];original=native/rid/'native_preflight.json';audit=json.loads(original.read_text())
        boundary=record['tail_boundary_review']
        assert sha(original)==boundary['original_strict_preflight_sha256']
        assert sha(code/'original_boundary_review.py')==boundary['boundary_review_script_sha256']
        assert audit['hold_reasons']==['RESPIRATORY_REFERENCE_OUTSIDE_COMMON_SIGNAL_CLOCK_REVIEW_REQUIRED']
        outside=[e for e in audit['events_outside_common_clock'] if e['positive'] or e['native_type']=='No Effort']
        assert outside and not any(e['intersects_CURRENT_retained_clock'] for e in outside)
        assert all(Decimal(e['onset_decimal_seconds'])>=audit['duration_seconds']-900 for e in outside)
        new=dict(audit,status='NATIVE_RETAINED_CLOCK_BOUNDARY_PASS_NOT_ADMITTED',hold_reasons=[],
          original_hold_reasons=audit['hold_reasons'],original_strict_preflight_sha256=sha(original),
          boundary_review_script_sha256=boundary['boundary_review_script_sha256'],fixed_tail_trim_seconds=900,
          retained_clock_event_endpoints_unchanged=True,observed_truncated_event_prefix_unknown=True)
        target=reviewed/rid;target.mkdir()
        (target/'native_preflight.json').write_text(json.dumps(new,indent=2)+'\n')
        intervals=native/rid/'native_intervals.private.jsonl';assert sha(intervals)==audit['native_intervals_sha256']
        shutil.copyfile(intervals,target/intervals.name)
    native=reviewed
    checked=[]
    for r in records:
        rid=r['record_id'];assert Path(rid).name==rid
        subprocess.run([sys.executable,'-u',str(code/'build_apsaa_candidate.py'),'--archive',str(a.archive),
                        '--native-audit',str(native/rid),'--output',str(candidate),
                        '--reference-code',str(code/'reference')],check=True)
        receipt=json.loads((candidate/'record_receipts'/(rid+'.json')).read_text())
        assert receipt['status']=='CANDIDATE_MATH_CPU_PASS_NOT_ADMITTED'
        rebuilt=receipt['record']
        for field in ['signal_path','plan_path','source_intervals_path']:
            hash_field=field.replace('_path','_sha256');source=relative(candidate.parents[1],rebuilt[field])
            assert sha(source)==rebuilt[hash_field]==r[hash_field],'REBUILD_PAYLOAD_HASH_MISMATCH'
            matched=[p for p in payloads if p['path']==r[field]];assert len(matched)==1
            assert matched[0]['sha256']==r[hash_field] and matched[0]['bytes']==source.stat().st_size
            dest=relative(cache,r[field]);dest.parent.mkdir(parents=True,exist_ok=True)
            if dest.exists():assert sha(dest)==r[hash_field]
            else:shutil.copyfile(source,dest)
            assert sha(dest)==r[hash_field]
        checked.append(dict(record_id=rid,status='ALL_THREE_PAYLOADS_REBUILT_SHA256_IDENTICAL'))
        print('REBUILT_PRIVATE_CACHE',rid,flush=True)
    proof=dict(status='PASS',official_archive_sha256=archive_sha,records=checked,
      all_original_archives_verified=True,all_selected_payloads_rebuilt_sha256_identical=True,
      payload_manifest_sha256=sha(manifest),rebuild_code_manifest_sha256=sha(code_manifest),
      admission_sha256=sha(release/'admission.json'),entrypoint_sha256=sha(Path(__file__)),
      raw_or_transformed_timeseries_published=False,third_party_downloaded_code_executed=False)
    (cache/'rebuild_verification.json').write_text(json.dumps(proof,indent=2)+'\n')
    print(json.dumps(dict(status='PASS',records=len(records),payloads=len(payloads))),flush=True)

if __name__=='__main__':main()
