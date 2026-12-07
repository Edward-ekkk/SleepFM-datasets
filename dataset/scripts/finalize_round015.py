"""Archive three LLaMAC participants without promoting partial trials to PSG nights."""
import json
from stage_two_tier_payloads import REPO, dump, sha


def main():
    cat = REPO / 'dataset/catalog/two_tier'; out = cat / 'round015'
    a = json.loads((out / 'LLAMAC_native_audit.json').read_text('utf8'))
    m = json.loads((out / 'LLAMAC_download_manifest.json').read_text('utf8'))
    assert a['participant_count'] == 3 and a['respiratory_trial_records_audited'] == 150
    files = [{k:v for k,v in f.items() if k != 'members'} for f in m['files']]
    for f in files:
        assert sha(REPO / f['cache_path']) == f['sha256']
    base = REPO / 'dataset/partially_compatible/DC-54391ebd3e79'
    dump(base / 'ORIGINALS_LOCAL_ONLY.json', {'source':'DC-54391ebd3e79', 'files':files,
         'participant_count':3, 'respiratory_trials':150, 'github_raw_body_present':False,
         'reason':'Official current and version 6 license fields are null. No primary redistribution permission established.'})
    reviews = json.loads((cat/'source_reviews.json').read_text('utf8'))
    reviews['DC-54391ebd3e79'] = {
        'entry_kind':'adapted_or_downloaded_dataset',
        'reason_labels':['3名参与者、150段约60秒原始呼吸已核；情绪问卷非事件标签，原件再分发许可未明确'],
        'latest_review':{'date':'2026-12-07','round':'catalog/two_tier/round015',
                         'evidence':['LLAMAC_native_audit.json','LLAMAC_download_manifest.json'],
                         'strict_training_nights_added':0,'full_training_dedup_completed':False},
        'readme_markdown':'''# LLaMAC — emotion-elicitation respiration recordings

**部分符合：3名参与者、150段原始呼吸试验已经核查。不是150人或150个睡眠夜，当前不能直接用于 TimeBase 事件监督。**

[官方 Figshare v6](https://figshare.com/articles/dataset/28748696/6) · [论文](https://doi.org/10.1038/s41597-025-06165-4)。作者 Chang-Gyu Lee、Joo Young Kim 等以短视频诱发情绪，发布呼吸、脑电、腕带信号和自评问卷。当前官方文件列表包含108个参与者压缩包；本次固定选择数字编号首、中、尾 1、60、114，未把完整发布人数计入已下载。

| 核查项目 | 实际结果 |
|---|---|
| 原件 | 3个完整ZIP；官方MD5及全部成员CRC通过。每包151个文件，原有EEG/腕带内容保留但本轮未做数值验证 |
| 呼吸 | 每人50段，共150段；Time与Force (N)两列，保留原始力值，不冒充气流或血氧 |
| 时间 | 本地日期时间精确到微秒，时区未注明；每段首末跨度59.900–60.001秒，594–595个样本 |
| 采样 | 实测时间步长中位数对应约9.895–9.918 Hz；不强行当作精确10 Hz，也不跨设备强行对齐 |
| 质量 | 全部呼吸值有限、时间严格递增；无超过各段中位步长1.5倍的间隙。这个检查不等于证明硬件从未丢帧 |
| 标签 | 每段对应1行效价、唤醒度、喜爱程度等情绪自评；不是呼吸暂停起止标注 |
| 去重 | 150段的完整时间+值哈希、纯值哈希均无精确重复；没有完成跨库裁剪、受试者或完整训练集去重 |

缺少模型完整的实测气流、SpO2及独立胸腹四路，也没有临床事件。单段约60秒，短于当前80秒模型上下文；不能跨试验间隔拼接凑长度。可以用于短时呼吸采集和不规则时间戳研究。新增事件监督窗口、严格训练夜和模型实验均为0。

## 原件与读取

官方当前版及v6的许可字段均为空。作者公开下载可以取得原件，但尚未建立再分发许可；第三方代码仓库的许可描述不能替代原始数据许可。因此原件保存在研究缓存，本目录公开说明、哈希和读取代码。

```python
from dataset.scripts.llamac_native_reader import read_llamac_respiration, read_llamac_questionnaire
r = read_llamac_respiration('1.zip', 'respiration_1.csv')
q = read_llamac_questionnaire('1.zip')
# 原始日期时间、相对时钟与力值保留；不生成临床事件标签。
```

[原件清单](ORIGINALS_LOCAL_ONLY.json) · [150段逐段审计](../../catalog/two_tier/round015/LLAMAC_native_audit.json) · [读取器](../../scripts/llamac_native_reader.py) · [来源身份](metadata.json)
'''}
    dump(cat/'source_reviews.json',reviews)
    summary={'date':'2026-12-07','status':'CHECKPOINT_COMPLETE_CONTINUE_COLLECTION','batch_completion_is_not_stop':True,
             'new_source_cards':0,'existing_sources_with_new_raw_acquisition':1,'original_participant_archives_acquired':3,
             'participants_acquired':3,'respiratory_trial_records_audited':150,'original_sleep_nights_added':0,
             'raw_archives_rehosted':0,'raw_archives_rehost_license_hold':3,'archival_restorations':0,
             'existing_1475_repairs':0,'strict_training_nights_added':0,'clinical_supervision_windows_added':0,
             'new_TimeBase_evaluations':0,'full_training_dedup_completed':False,'next_round':'round016/WORKLIST.json'}
    dump(out/'SUMMARY.json',summary)
    (out/'README.md').write_text('''# 第15轮：LLaMAC 原始呼吸试验

完成3名参与者压缩包的完整性检查及150段呼吸时钟、数值、问卷映射与精确重复检查。150段是短时情绪试验，不是睡眠夜；原始数据再分发许可待明确，原件保存在研究缓存。

[数据集说明](../../../partially_compatible/DC-54391ebd3e79/README.md) · [计数](SUMMARY.json) · [审计](LLAMAC_native_audit.json) · [下一轮](../round016/WORKLIST.json)
''',encoding='utf8')
    old=json.loads((out/'WORKLIST.json').read_text('utf8'));old['status']='CHECKPOINT_COMPLETE_ADVANCE_TO_ROUND016'
    for t in old['tasks']:t['status']='COMPLETE_NATIVE_RESPIRATION_AUDIT_REHOST_HOLD' if t['source']=='LLAMAC' else 'CONTINUE_ROUND016'
    dump(out/'WORKLIST.json',old)
    tasks=[{'priority':1,'source':'HANDCYCLING','status':'HEADER_AND_STORAGE_PILOT','action':'Inspect native HDF members in fixed chronological first/middle/last sessions. Preserve individual and session counts; disk-aware range retrieval.'},
           {'priority':2,'source':'DRIVEDB','status':'HEADER_PILOT','action':'Inspect fixed first/middle/last WFDB records; count split drive17 once, distinguish stress markers from apnea labels.'},
           {'priority':3,'source':'PRIMARY_PAPER_SEARCH','status':'RUNNING','action':'Continue sources with real measured respiratory waves and useful acquisition conditions; deduplicate source identity before retrieval.'}]
    dump(cat/'round016/WORKLIST.json',{'status':'RUNNING','batch_completion_is_not_stop':True,'tasks':tasks})
    w=json.loads((cat/'WORKLIST.json').read_text('utf8'));w.update(updated_date='2026-12-07',latest_completed_round='round015/SUMMARY.json',latest_checkpoint='round015/SUMMARY.json',current_round='round016/WORKLIST.json',next_batch=tasks);dump(cat/'WORKLIST.json',w)
    print(json.dumps(summary))


if __name__=='__main__':main()
