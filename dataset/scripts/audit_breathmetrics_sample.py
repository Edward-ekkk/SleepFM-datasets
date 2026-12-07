"""Audit all source values; do not infer independent people from a toolbox example."""
import hashlib,json
import numpy as np
from stage_two_tier_payloads import REPO,dump,sha
from breathmetrics_sample_reader import read_breathmetrics_sample
from audit_guardian_native import independent_numeric_mat5


def main():
    out=REPO/'dataset/catalog/two_tier/round026';m=json.loads((out/'BREATHMETRICS_download_manifest.json').read_text('utf8'))
    for f in m['files']:
        p=REPO/f['cache_path'];b=p.read_bytes()
        assert sha(p)==f['sha256'] and hashlib.sha1(('blob '+str(len(b))+'\0').encode()+b).hexdigest()==f['git_blob_sha1']
    f=next(f for f in m['files'] if f['path']=='sample_data.mat');p=REPO/f['cache_path'];r=read_breathmetrics_sample(p)
    independent=independent_numeric_mat5(p.read_bytes());assert set(independent)=={'resp','srate'}
    assert float(independent['srate'])==r['sampling_hz'] and np.array_equal(independent['resp'],r['resp'],equal_nan=True)
    v=r['resp'];finite=np.isfinite(v);edges=np.r_[0,np.flatnonzero(v[1:]!=v[:-1])+1,len(v)]
    result={'status':'COMPLETE_SINGLE_EXAMPLE_NUMERIC_AUDIT_PROVENANCE_PARTIAL','source_path':f['cache_path'],
            'source_sha256':f['sha256'],'original_git_blob_sha1':f['git_blob_sha1'],
            'author_released_MAT_examples_acquired':1,'participants_independently_confirmed':0,
            'author_demo_data_type':'humanAirflow','sensor_model_record_date_units_and_person_ID_not_in_MAT':True,
            'samples':v.size,'sampling_hz':r['sampling_hz'],'nominal_duration_seconds':r['nominal_duration_seconds'],
            'time_span_seconds':r['time_span_seconds'],'independent_complete_numeric_MAT_decode_equal':True,
            'finite_values':int(finite.sum()),'nonfinite_values':int((~finite).sum()),
            'minimum_source_units':float(v[finite].min()),'maximum_source_units':float(v[finite].max()),
            'longest_equal_value_run_samples':int(np.diff(edges).max()),
            'values_sha256':hashlib.sha256(v.astype('<f8').tobytes()).hexdigest(),
            'simulator_in_separate_demo_section_not_executed':True,'author_code_executed':False,
            'clinical_event_windows':0,'strict_training_nights_added':0,'new_TimeBase_inference':0,
            'full_training_dedup_completed':False,'raw_rehosting_allowed':False,
            'independent_original_subject_record_count_not_established':True}
    dump(out/'BREATHMETRICS_native_audit.json',result)
    print(json.dumps({k:result[k] for k in ['status','samples','sampling_hz','time_span_seconds','nonfinite_values','longest_equal_value_run_samples']}),flush=True)


if __name__=='__main__':main()
