"""Review immutable source tail boundaries and build a separately named variant."""
from pathlib import Path
from decimal import Decimal
import hashlib,json,subprocess,sys,copy
R=Path('/mnt/data2/home_yimiao_store/sleep_public_event2000_20261130');PY='/home/yimiao/miniconda3/envs/sleepfm/bin/python'
OUT=R/'staging/dataset/candidates/apsaa_tail_v2';NATIVE=R/'qc/APSAA_tail_v2';V=R/'apsaa_tail_variant_v2'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def dump(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,indent=2)+'\n')
if '--launch' in sys.argv:
    log=R/'apsaa_tail_candidates_v2.log';assert not log.exists() and not OUT.exists() and not NATIVE.exists()
    with log.open('x') as f:
        worker=subprocess.Popen([PY,'-u',str(Path(__file__))],stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
    print(json.dumps(dict(pid=worker.pid,log=log.name,admission_performed=False)));sys.exit(0)
independent=R/'public_evidence/apsaa_v1_independent_candidate_review.json';review=read(independent)
assert review['status']=='INDEPENDENT_FULL_SOURCE_CANDIDATE_REVIEW_NOT_ADMITTED'
selected=[r for r in review['records'] if r['candidate_status']=='HOLD_NATIVE_PREFLIGHT'];assert len(selected)==7
strict_native=R/'qc/APSAA_preflight_v2';summary=read(strict_native/'native_preflight_summary.json')
assert summary['records']==32 and summary['archive']['official_MD5_verified'] and summary['archive']['all_members_CRC_verified']
code=dict(native_auditor=sha(R/'scripts/inspect_apsaa_native.py'),builder=sha(V/'build_apsaa_candidate.py'),
 checker=sha(V/'check_event2000_current_candidate.py'),boundary_review=sha(Path(__file__)),
 reference_code_manifest=sha(R/'reference_code/SHA256.json'),reference_code=read(R/'reference_code/SHA256.json'),
 independent_v1_review_sha256=sha(independent),original_native_summary_sha256=sha(strict_native/'native_preflight_summary.json'),
 raw_or_transformed_payload_publication_permitted=False)
dump(OUT/'build_code_proof.json',code)
dump(NATIVE/'native_preflight_summary.json',dict(summary,records=7,source_cohort_records=32,
 status='REVIEWED_FIXED_TRIM_TAIL_BOUNDARY_VARIANT_NOT_ADMITTED',original_native_summary_sha256=code['original_native_summary_sha256']))
results=[]
for row in selected:
    rid=row['record_id'];original=strict_native/rid/'native_preflight.json';old=read(original)
    assert sha(original)==row['native_preflight_sha256']
    assert old['hold_reasons']==['RESPIRATORY_REFERENCE_OUTSIDE_COMMON_SIGNAL_CLOCK_REVIEW_REQUIRED']
    relevant=[e for e in old['events_outside_common_clock'] if e['positive'] or e['native_type']=='No Effort']
    assert relevant and not any(e['intersects_CURRENT_retained_clock'] for e in relevant)
    for e in relevant:
        assert Decimal(e['onset_decimal_seconds'])>=Decimal(old['duration_seconds']-900)
        assert Decimal(e['end_decimal_seconds'])>Decimal(old['common_source_duration_decimal_seconds'])
    new=copy.deepcopy(old);new.update(status='NATIVE_RETAINED_CLOCK_BOUNDARY_PASS_NOT_ADMITTED',hold_reasons=[],
      original_hold_reasons=old['hold_reasons'],original_strict_preflight_sha256=sha(original),
      boundary_review_script_sha256=sha(Path(__file__)),fixed_tail_trim_seconds=900,
      retained_clock_event_endpoints_unchanged=True,observed_truncated_event_prefix_unknown=True)
    dest=NATIVE/rid;dump(dest/'native_preflight.json',new)
    source_intervals=strict_native/rid/'native_intervals.private.jsonl'
    assert sha(source_intervals)==old['native_intervals_sha256']
    (dest/'native_intervals.private.jsonl').write_bytes(source_intervals.read_bytes())
    subprocess.run([PY,'-u',str(V/'build_apsaa_candidate.py'),'--archive',str(R/'quarantine/APSAA/APSAA.zip'),
      '--native-audit',str(dest),'--output',str(OUT),'--reference-code',str(R/'reference_code')],check=True)
    receipt=OUT/'record_receipts'/(rid+'.json');r=read(receipt);r['build_code_proof']=code;dump(receipt,r);results.append(r)
    dump(OUT/'build_summary.json',dict(status='CANDIDATES_REVIEWED_NOT_ADMITTED' if len(results)==7 else 'RUNNING_NOT_ADMITTED',
      processed=len(results),selected=7,candidate_math_CPU_pass=sum(v['status']=='CANDIDATE_MATH_CPU_PASS_NOT_ADMITTED' for v in results),
      held=sum(v['status'].startswith('HOLD') for v in results),experiment_ready=False))
print('REVIEWED_ALL7_TAIL_ONLY_BOUNDARIES_NOT_ADMITTED',flush=True)
