"""Verify frozen official counts, cohort denominators and source bindings."""
import hashlib
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
def read(n):return json.loads((HERE/n).read_bytes())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
d=read('benchmark_attribution.json');run=read('private/both_RUN.json');identity=read('identity_audit.json')
assert run['total_saved']==6337 and run['old_auto_and_manual_replayed']
assert not run['new_model_inference'] and not run['protected_outcomes_read']
assert identity['independent_shhs_test_accuracy'] is None
assert identity['shhs_reported_role']=='val_select'
assert identity['train_val_select_person_overlap']==0
expected={'SHHS_development':(795,597,613),'mesa':(1874,1371,1385),'mros1':(2703,2023,2080),'mros2':(914,707,738),'MESA_MrOS_pooled':(5491,4101,4203)}
for name,(n,auto,manual) in expected.items():
 g=d['groups'][name]
 assert g['official_reference_nights']==n
 assert g['readouts']['original_auto']['correct']==auto
 assert g['readouts']['manual_sleep']['correct']==manual
 for key,r in g['readouts'].items():
  cm=r['confusion_reference_by_prediction_with_failure']
  assert sum(map(sum,cm))==n
  assert sum(cm[k][k] for k in range(4))==r['correct']
  assert abs(r['accuracy_fixed_roster']-r['correct']/n)<1e-12
 assert sum(g['reference_grade_counts'])==n
 assert g['raw_xml_diagnostic']['eligible']+g['raw_xml_diagnostic']['failed']==n
assert sum(d['groups'][k]['registered_nights'] for k in ['mesa','mros1','mros2'])==5542
assert sum(d['groups'][k]['missing_official_reference'] for k in ['mesa','mros1','mros2'])==51
assert d['source_rows_sha256']==sha(HERE/'private/both_rows.jsonl')
assert d['run_sha256']==sha(HERE/'private/both_RUN.json')
assert d['identity_audit_sha256']==sha(HERE/'identity_audit.json')
sample=read('adjusted_label_audit.json');assert sample['exact_hdf_reproductions']==10 and sample['total_mismatch_samples']==0
assert sample['converter_sha256']==sample['converter_frozen_source_sha256']
assert read('adjustment_receipt_audit.json')['total_hypopnea_membership_mismatches']==0
out={'status':'PASSED','original_official_counts_exactly_reproduced':expected,'registered_nights':6337,
     'external_missing_official_reference':51,'derived_table_counts_consistent':True,
     'private_row_file_sha256_verified':True,'fixed_ten_night_label_source_audit_passed':True,
     'benchmark_attribution_sha256':sha(HERE/'benchmark_attribution.json'),'script_sha256':sha(__file__)}
(HERE/'VALIDATION.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out),flush=True)
