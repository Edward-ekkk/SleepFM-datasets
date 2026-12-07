"""Count people, processed trials and repeated event views separately, preserving NaNs."""
import collections,hashlib,json,os
import numpy as np
from stage_two_tier_payloads import REPO,dump,sha
from bistable_resp_reader import read_bistable_resp


def main():
    out=REPO/'dataset/catalog/two_tier/round009';root=REPO/'private_cache/two_tier_round009/BISTABLE_RESP';base=REPO/'dataset/partially_compatible/GH_1112971838';data=read_bistable_resp(root/'Resp_data.mat');records=[];groups=collections.defaultdict(list)
    for rid,r in data.items():
        a=r['processed_button_epochs'];blocks=r['display_trial_blocks'];h=hashlib.sha256()
        for b in blocks:h.update(b[:,0,:].astype('<f8').tobytes())
        groups[h.hexdigest()].append(rid)
        records.append({'source_subject_id':rid,'processed_button_epochs':len(a),'button_epoch_samples':801,'relative_button_time_range_seconds':[-4,4],'source_block_count':len(blocks),'display_trials':6*len(blocks),'display_trial_samples':7801,'processed_sampling_hz':100,'display_trial_time_origin':None,'variable_names':r['respiratory_variables'],'button_epoch_finite_fractions':{name:float(np.isfinite(a[:,i,:]).mean()) for i,name in enumerate(r['respiratory_variables'])},'display_trial_finite_fractions':{name:float(np.isfinite(np.concatenate([b[:,i,:].ravel() for b in blocks])).mean()) for i,name in enumerate(r['respiratory_variables'])},'full_processed_signal_sha256':h.hexdigest(),'independent_raw_nights':0,'apnea_supervision_windows':0})
    manifest=json.loads((out/'RESP_PERCEPT_download_manifest.json').read_text('utf8'));files=[]
    for f in manifest['files']:
        p=root/f['filename'];target=base/'data'/f['filename'];target.parent.mkdir(parents=True,exist_ok=True)
        if not target.exists():os.link(p,target)
        assert sha(target)==f['sha256']
        files.append({**f,'path':target.relative_to(REPO).as_posix(),'source_url':f['url'],'storage':'git_lfs','local_body_verified':True})
    dump(base/'PAYLOADS.json',{'source':'GH_1112971838','files':files,'files_count':len(files),'bytes':sum(f['bytes'] for f in files),'processed_data_not_raw':True,'publication_status':'PENDING_LFS_PUSH_AND_BODY_READBACK'})
    (base/'.gitattributes').write_text('data/** filter=lfs diff=lfs merge=lfs -text\n',encoding='ascii')
    report={'status':'ALL_20_PROCESSED_PARTICIPANT_STRUCTS_AUDITED_PARTIAL_ONLY','participant_structs':len(records),'author_code_stale_comment_participants':21,'paper_final_analyzed_participants':20,'source_collection_participants':32,'records':records,'processed_trial_count':sum(r['display_trials'] for r in records),'button_epoch_count':sum(r['processed_button_epochs'] for r in records),'epoch_and_trial_views_not_independent':True,'full_processed_signal_duplicate_groups':[v for v in groups.values() if len(v)>1],'new_raw_recordings':0,'new_strict_training_nights':0,'full_training_dedup_completed':False,'no_nan_imputation':True,'no_author_code_executed':True}
    dump(out/'RESP_PERCEPT_native_audit.json',report)
    checked=read_bistable_resp(base/'data/Resp_data.mat');assert len(checked)==20 and len(checked[1018]['display_trial_blocks'])==3
    assert np.array_equal(checked[1010]['processed_button_epochs'],data[1010]['processed_button_epochs'],equal_nan=True)
    assert checked[1010]['apnea_event_truth'] is None
    dump(out/'RESP_PERCEPT_reader_checks.json',{'status':'PASS','source_NaNs_preserved':True,'missing_fourth_block_not_invented':True,'twenty_source_IDs_preserved':True,'derived_phase_not_treated_as_sensor_or_apnea_label':True})
    print(json.dumps({k:report[k] for k in ['participant_structs','processed_trial_count','button_epoch_count','full_processed_signal_duplicate_groups','new_raw_recordings']}))


if __name__=='__main__':main()
