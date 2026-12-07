"""Record completed acquisition checkpoints without counting them as training nights."""
import json
from stage_two_tier_payloads import REPO, dump


def main():
    cat=REPO/'dataset/catalog/two_tier'
    hand=json.loads((cat/'round016/HANDCYCLING_download_manifest.json').read_text('utf8'))
    assert hand.get('status') in {'COMPLETE_THREE_NATIVE_HDF_MEMBERS','COMPLETE_THREE_NATIVE_HDF_MEMBERS_FINAL_METADATA_CHECK_HOLD'}
    assert (REPO/'dataset/partially_compatible/DC-22a47cfe0368/PAYLOADS.json').exists()
    common={'date':'2026-12-07','status':'CHECKPOINT_COMPLETE_CONTINUE_COLLECTION',
            'batch_completion_is_not_stop':True,'archival_restorations':0,'existing_1475_repairs':0,
            'strict_training_nights_added':0,'clinical_supervision_windows_added':0,
            'new_TimeBase_evaluations':0,'full_training_dedup_completed':False}
    dump(cat/'round016/SUMMARY.json',{**common,'new_source_cards':1,'existing_sources_with_new_raw_acquisition':1,
         'drivedb_original_segments_acquired':18,'drivedb_conservative_groups':16,
         'drivedb_independent_person_count':None,'handcycling_sessions_acquired':3,'handcycling_participants':1,
         'handcycling_release_sessions_not_all_acquired':42,'handcycling_final_metadata_recheck':hand.get('after'),
         'new_original_sleep_nights':0,'next_round':'round017/WORKLIST.json'})
    (cat/'round016/README.md').write_text('''# 第16轮：驾驶与手摇车原始记录

DriveDB全部18段已下载，逐通道与WFDB解码核对。drive13/14的五路完整波形重复，连同drive17分段合并为16个保守组，不能当作16人。呼吸存在171秒长平直段。

手摇车取得同一人的3段完整HDF，完成呼吸、血氧和温度数值与原始时钟检查。发现血氧长时间间隙；原始采集单位和文档差异保留，不推断硬件成因。心电和加速度只保留原件，数值核查未完成。

两者均无完整四路与临床事件，严格准入和模型实验新增为0。允许公开的原件已整理到来源目录，具体发布版本和抽样回读见回执。

[DriveDB](../../../partially_compatible/DRIVEDB/README.md) · [手摇车](../../../partially_compatible/DC-22a47cfe0368/README.md) · [分类计数](SUMMARY.json) · [公开文件体回读](PUBLIC_BODY_READBACK.json) · [后续轮次](../round017/WORKLIST.json)
''',encoding='utf8')
    w16=json.loads((cat/'round016/WORKLIST.json').read_text('utf8'));w16['status']='CHECKPOINT_COMPLETE_ADVANCE'
    for t in w16['tasks']:
        t['status']={'HANDCYCLING':'COMPLETE_3_SESSIONS_ONE_PERSON_PARTIAL_ONLY','DRIVEDB':'COMPLETE_18_SEGMENTS_16_CONSERVATIVE_GROUPS_PARTIAL_ONLY'}.get(t['source'],'CONTINUED_ROUND017_AND_018')
    dump(cat/'round016/WORKLIST.json',w16)
    sar=json.loads((cat/'round017/SAR20_native_audit.json').read_text('utf8'))
    assert sar['original_belt_recordings']==42
    dump(cat/'round017/SUMMARY.json',{**common,'new_source_cards':5,'sources_with_new_original_acquisition':2,
         'texhype_participants_in_original_zip':5,'texhype_original_trial_records':10,'texhype_clock_parsed_records':8,
         'texhype_native_clock_hold_records':2,'texhype_derived_windows_not_independent_records':79,
         'sar20_participants_with_belt':14,'sar20_original_belt_records':42,'sar20_depth_records_acquired':0,
         'sar20_originals_public_rehosted':0,'new_reviewed_hold_sources':3,'new_original_sleep_nights':0,
         'next_round':'round018/WORKLIST.json'})
    (cat/'round017/README.md').write_text('''# 第17轮：纺织传感器、呼吸带与受限来源

TexHype原始ZIP完整取得，5人10段短实验中8段时钟可读，2段因作者原始行格式损坏保留HOLD。派生79个窗口不计成新记录。SAR20取得14人全部42段呼吸带，41段20Hz、1段实存10Hz；深度视频下载数为0。

另核查3个来源：Southampton论文附件入口401、临床capaciflector论文明确不公开原始信号、Baycrest CO2/腹带论文未定位直接公开原件。分别保留README及依据，不重复消耗相同访问路线。

TexHype原件按CC BY公开；SAR20仅明确科学非商业使用，再分发条件未明确，原件留在研究缓存。严格训练新增、旧池修复和模型实验均为0。

[TexHype](../../../partially_compatible/TEXHYPE/README.md) · [SAR20](../../../partially_compatible/SAR20/README.md) · [受限来源证据](PRIMARY_SOURCE_HOLDS.json) · [分类计数](SUMMARY.json) · [下一轮](../round018/WORKLIST.json)
''',encoding='utf8')
    w17=json.loads((cat/'round017/WORKLIST.json').read_text('utf8'));w17['status']='CHECKPOINT_COMPLETE_ADVANCE'
    for t in w17['tasks']:
        if t['source']=='SAR20': t['status']='COMPLETE_42_BELT_RECORDS_14_PEOPLE_REHOST_HOLD';t['evidence']='SAR20_native_audit.json'
    dump(cat/'round017/WORKLIST.json',w17)
    tasks=[{'priority':1,'source':'STILLNESS2025','status':'10_NATIVE_RESPIRATION_RECORDS_AUDITED_REMAINING_NETWORK_HOLD',
            'action':'Fixed P01/P08/P16 pilot passed; 10/16 streams and summaries acquired, one timeout retry exhausted. Publish verified acquired members with rail runs and clock reversals; remaining6 on network hold.'},
           {'priority':2,'source':'BREATH_PHYSICS','status':'METADATA_VERIFIED_RAW_PILOT_QUEUED',
            'action':'Inspect fixed first/middle/last subjects in the CC0 hot-wire time series; 1.5-second trials are not sleep nights.'},
           {'priority':3,'source':'PREPAIR','status':'HOLD_PUBLIC_METADATA_HTTP403',
            'action':'Collection index visible but three fixed datasets and one alternate numeric API fail403; persist source access evidence and switch until new evidence.'}]
    dump(cat/'round018/WORKLIST.json',{'status':'RUNNING','batch_completion_is_not_stop':True,'tasks':tasks})
    root=json.loads((cat/'WORKLIST.json').read_text('utf8'))
    root.update(updated_date='2026-12-07',latest_completed_round='round017/SUMMARY.json',latest_checkpoint='round017/SUMMARY.json',
                current_round='round018/WORKLIST.json',next_batch=tasks)
    dump(cat/'WORKLIST.json',root)
    print('Rounds16/17 complete; continued round18. No strict admissions or new model inference.')


if __name__=='__main__': main()
