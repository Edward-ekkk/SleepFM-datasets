"""Archive complete open sensor datasets while keeping conflicts visible."""
import json,os
from pathlib import Path
from stage_two_tier_payloads import REPO,dump,sha

def main():
    root=REPO/'dataset';cat=root/'catalog/two_tier';out=cat/'round004';cache=REPO/'private_cache/two_tier_round004'
    manifest=json.loads((out/'DOWNLOAD_MANIFEST.json').read_text('utf8'));assert not manifest['errors']
    lig=json.loads((out/'LIG_full_native_audit.json').read_text('utf8'));belt=json.loads((out/'THREE_BELT_full_native_audit.json').read_text('utf8'));assert len(lig['records'])==89 and belt['parsed_records']==104 and not belt['errors']
    for source,folderid in [('18451416','DC-2014db51eba6'),('22101287','THREE_BELT_RESPIRATION')]:
        folder=root/'partially_compatible'/folderid;folder.mkdir(exist_ok=True);files=[]
        for r in [r for r in manifest['files'] if r['source_record']==source]:
            src=cache/r['path'];dest=folder/'data'/Path(r['path']).name;dest.parent.mkdir(exist_ok=True)
            assert sha(src)==r['sha256']
            if not dest.exists():os.link(src,dest)
            files.append({'path':dest.relative_to(REPO).as_posix(),'bytes':r['bytes'],'sha256':r['sha256'],'source_url':r['url'],'publisher_md5':r['publisher_md5'],'storage':'git_lfs','role':'original_publisher_file'})
        dump(folder/'PAYLOADS.json',{'source':folderid,'files_count':len(files),'files':files,'bytes':sum(r['bytes'] for r in files)});(folder/'.gitattributes').write_text('data/** filter=lfs diff=lfs merge=lfs -text\n',encoding='ascii')
    reviews=json.loads((cat/'source_reviews.json').read_text('utf8'))
    text='''# 石墨烯 LIG 呼吸传感器与标量血氧参考

**部分符合：作者发布的 89 个呼吸片段已全部下载和读取；只有 88 个字节不同的波形，发现一组重复波形的血氧标签冲突。**

[Zenodo 原始来源](https://zenodo.org/records/18451416) · DOI 10.5281/zenodo.18451416 · CC-BY-4.0，无需申请。作者 Bojana Koteska、Ana Madevska Bogdanova、Nevena Ackovska、Magdalena Kostoska，主要来自北马其顿圣西里尔与美多德大学。

健康志愿者在实验室佩戴胸部激光诱导石墨烯机械形变传感器，作者报告以恒流测量捕捉呼吸形变，另以商用脉搏血氧仪给出每段血氧参考。没有公开可核对的受试者映射，89 段不是 89 人，也不是 89 个睡眠夜。

| 项目 | 文件核查结果 |
|---|---|
| 原件 | 89 个单列信号 CSV、1 个血氧表、作者 README，共 91 文件；官方 MD5/大小与本地 SHA256 已核 |
| 通道 | 每段仅一路机械形变数值；血氧是每段一个参考值，不是连续 SpO2 波形 |
| 时间轴 | 文件没有时间戳、作者没有明确采样频率；20–30 秒只是概述，不能精确换算每个样本的秒数 |
| 重复 | signal_25.csv 和 signal_50.csv 内容完全相同，血氧参考分别是 98 和 100；冲突组不能直接进入血氧监督 |
| 标签 | 无人工睡眠分期或 apnea/hypopnea 起止，不产生睡眠事件阴性窗口 |
| 研究用途 | 单传感器波形形态与标量参考的探索；时钟、人员独立性及标签冲突需要另行解决 |
| 模型准入 | 缺当前四路输入、时钟和睡眠事件真值；严格训练夜和事件监督窗口均为 0 |

## 原件、去重和读取

全部原始文件保留在 `data/`，通过 Git LFS 保存。[PAYLOADS.json](PAYLOADS.json) 是原始文件清单；[去重后的波形索引](UNIQUE_SIGNAL_INDEX.json) 将完全相同的两份文件合并为一组，并暂停该组标量标签使用。完整训练集去重未完成，时移或部分重叠也未排除。

```python
from dataset.scripts.lig_native_reader import read_lig_signal
r = read_lig_signal('dataset/partially_compatible/DC-2014db51eba6/data', 'signal_01.csv')
# sampling_hz 和 time_seconds 均为 None；reference_spo2_scalar_percent 不是时间序列。
```

读取器不按作者近似时长猜采样率，也不将单个血氧值铺成整段实测血氧。

[89 条逐文件审计与冲突](../../catalog/two_tier/round004/LIG_full_native_audit.json) · [读取器](../../scripts/lig_native_reader.py) · [返回目录](../README.md)
'''
    folder=root/'partially_compatible/DC-2014db51eba6';(folder/'README.md').write_text(text,encoding='utf8')
    grouped={}
    for r in lig['records']:grouped.setdefault(r['sha256'],[]).append(r)
    dump(folder/'UNIQUE_SIGNAL_INDEX.json',{'original_files':89,'unique_whole_signal_byte_contents':len(grouped),'independent_participants_unknown':True,'records':[{'canonical_file':v[0]['file'],'source_files':[r['file'] for r in v],'sha256':k,'scalar_spo2_values':sorted({r['reference_spo2_scalar_percent'] for r in v}),'scalar_label_conflict_hold':len({r['reference_spo2_scalar_percent'] for r in v})>1,'current_TimeBase_training_ready':False} for k,v in grouped.items()]})
    reviews['DC-2014db51eba6']={'entry_kind':'adapted_or_downloaded_dataset','reason_labels':['89 原始片段全核，88 个唯一波形；一组血氧标签冲突，无精确时钟/四通道'],'latest_review':{'date':'2026-12-06','round':'catalog/two_tier/round004','evidence':['LIG_full_native_audit.json'],'strict_training_nights_added':0},'readme_markdown':text}
    text='''# 三种可穿戴呼吸带：RIP、PZT、Force

**部分符合：原始包完整下载，104 个参与者文件全部读取；发现人员 ID 和人群标签各有一处需要暂停使用，不能直接作为当前 TimeBase 的四通道睡眠数据。**

[Zenodo 原始来源](https://zenodo.org/records/22101287) · DOI 10.5281/zenodo.22101287 · CC-BY-4.0，无需申请。作者 Reem Alsagri、Neil M. White、Adriana Wilde、Katayoun Farrahi、Dushianthan Ahilanandan，来自英国南安普顿大学及大学医院。

作者报告 104 名成人：53 名无症状志愿者、51 名接受呼吸检查的患者。实验包括正常呼吸、控制呼吸、朗读、行走和肺量计动作；不是整夜 PSG。作者说明列出 RIP 感应带、PZT 压电带、Force 张力带及 EasyOne PC/医院肺量计参考。本次实际原始工作表只有三条带信号，未核到逐点肺量计流量/容积波形，不能把说明里的参考仪器当作已经取得第四路。

| 项目 | 实际核查结果 |
|---|---|
| 原件 | Dataset updated.zip，56,902,165 字节，作者 MD5、整包及每个工作簿 CRC 通过 |
| 记录范围 | 53 个 A_P 文件、51 个 P_P 文件，104 个原始工作簿全读；每个文件三路信号，不按传感器数增加记录 |
| 时间轴 | 作者给出 10 Hz；工作表无独立时间戳，保留行号和名义时间，不能证明设备无掉点或任务间无间隔 |
| 名义时长 | 479.5–3132.2 秒；不是已证实的连续真实时长，也不是可监督睡眠时长 |
| 波形 | 三路数值均有限，原始行号连续；完整三路数组未发现完全重复，不代表不存在异常波形 |
| 文件格式问题 | A_P_52 的 Task 写成 Tasl；P_P_21 的 Label 写成 label。读取器只对这两份已核文件做显式字段映射，原件不改 |
| 人员问题 | A_P_23 的 ID 列出现 12,600 个不同值，与单人文件名不一致；保留该列，不能据此生成 12,600 人或直接确认人员分组 |
| 人群问题 | A_P_39 的 Label 列全部缺失；不能用目录名静默补成源头真值 |
| 任务标签 | 保留原始任务字符串，包括多余空格；分组 0/1 指无症状/患者，不是呼吸暂停阴性/阳性 |
| 准入 | 缺气流、SpO2、独立胸腹组合和人工睡眠呼吸事件；严格训练新增、事件监督窗口均为 0 |

## 原件与读取

`data/Dataset updated.zip` 保存作者整个发布包，Git LFS 提供实际内容；[文件与哈希](PAYLOADS.json)。作者 MATLAB 分析脚本只作为来源文件保留，没有执行。

```python
from dataset.scripts.three_belt_native_reader import read_three_belt
r = read_three_belt(
    'dataset/partially_compatible/THREE_BELT_RESPIRATION/data/Dataset updated.zip',
    'Dataset updated/Raw Data/Asymptomatic_Participants/A_P_1.xlsx')
```

返回原始三路数值、人员列、任务列、人群列和名义行时钟，不插值、不补血氧、不构造睡眠事件。当前适合三种带传感器和活动条件比较；按人员/人群进行分析前，须排除或另核两份身份/标签有疑点的文件。文件名归组不等于完整训练集去重，跨研究同人和局部波形重叠尚未排除。

[104 个文件逐条审计](../../catalog/two_tier/round004/THREE_BELT_full_native_audit.json) · [读取器](../../scripts/three_belt_native_reader.py) · [返回目录](../README.md)
'''
    folder=root/'partially_compatible/THREE_BELT_RESPIRATION';(folder/'README.md').write_text(text,encoding='utf8')
    reviews['THREE_BELT_RESPIRATION']={'entry_kind':'adapted_or_downloaded_dataset','reason_labels':['104 原始三带工作簿全核；无实测时间戳/睡眠事件，2 份身份或组别标签待核'],'latest_review':{'date':'2026-12-06','round':'catalog/two_tier/round004','evidence':['THREE_BELT_full_native_audit.json'],'strict_training_nights_added':0},'readme_markdown':text};dump(cat/'source_reviews.json',reviews)
    additional=cat/'ADDITIONAL_SOURCES.jsonl';rows=[json.loads(l) for l in additional.read_text('utf8').splitlines() if l]
    item={'dataset_id':'THREE_BELT_RESPIRATION','record_id':'ZENODO-22101287','title':'Respiratory Dataset from Three Different Wearable Belt Sensors Across Five Breathing Activities','source_url':'https://zenodo.org/records/22101287','doi':'10.5281/zenodo.22101287','license':'CC-BY-4.0','status':'ALL_104_RAW_WORKBOOKS_AUDITED_PARTIAL_ONLY','checked_date':'2026-12-06'}
    rows=[r for r in rows if r.get('record_id')!=item['record_id']]+[item];additional.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf8')
    summary={'status':'ALL_ORIGINALS_VERIFIED_PARTIAL_ONLY_CONTINUE_NEXT_SOURCE','batch_completion_is_not_stop':True,'new_source_identity_not_in_prior_catalogue':1,'previously_excluded_source_reopened':1,'LIG_original_signal_files':89,'LIG_unique_whole_signal_contents':88,'LIG_duplicate_conflicting_reference_groups':1,'THREE_BELT_original_workbooks':104,'THREE_BELT_author_people':104,'THREE_BELT_identity_or_group_issue_files':2,'fully_verified_independent_person_count':None,'original_published_files_staged':92,'new_strict_training_nights':0,'existing_1475_pool_repairs':0,'model_inference_performed':False,'full_training_dedup_completed':False,'next_round':'round005'};dump(out/'SUMMARY.json',summary)
    (out/'README.md').write_text('''# 第四批检查点：公开呼吸传感器原件

[石墨烯 LIG](../../../partially_compatible/DC-2014db51eba6/README.md) 已下载并读取 89 个原始片段，只有 88 个完整文件内容不同；一组重复波形对应冲突的血氧参考，暂停该组监督用途。无精确时钟或人员映射。

[三种呼吸带](../../../partially_compatible/THREE_BELT_RESPIRATION/README.md) 是新发现来源，已读取全部 104 个原始工作簿。三传感器数值有限，但 A_P_23 人员列异常、A_P_39 人群标签缺失；这些原值保留，问题写进 README 和逐条清单。

原件、读取代码与证据归入部分符合类，严格训练新增与旧池修复仍为 0。片段、传感器和人员文件数量不并入成人睡眠事件 2,000 夜。

本批完成后继续第五批既有原件恢复及论文附属来源核查。

[统计](SUMMARY.json) · [原件清单](DOWNLOAD_MANIFEST.json) · [连续工作清单](../WORKLIST.json)
''',encoding='utf8')
    dump(out/'WORKLIST.json',{'status':'VERIFIED_PARTIAL_DATA_CONTINUE_ROUND005','batch_completion_is_not_stop':True,'tasks':[{'id':'LIG_89_original_signals','status':'89_COMPLETE_ONE_DUPLICATE_LABEL_CONFLICT'},{'id':'THREE_BELT_104','status':'104_COMPLETE_TWO_IDENTITY_GROUP_HOLDS'},{'id':'next_source_search','status':'RUNNING_ROUND005'}]})
    work=json.loads((cat/'WORKLIST.json').read_text('utf8'));work.update(current_round='round005/WORKLIST.json',latest_completed_round='round004/SUMMARY.json',latest_checkpoint='round004/SUMMARY.json');work['next_batch']=[{'priority':1,'source':'SLEEP_PPG43','action':'Reuse already held original MAT and original acquisition license evidence; no duplicate download. Build partial reader and recover files.'},{'priority':2,'source':'FIGSHARE_BCG32_and_CAPNOBASE','action':'Verify original rights and payload availability first; only research-useful bounded pilots, no assumption from missing current license metadata.'},{'priority':3,'source':'DCSM','action':'Reuse existing server originals when established SSH becomes available; do not redownload 153 GB.'},{'priority':4,'source':'new_paper_institutional_sources','action':'Continue discovering independent original releases, identity check before pilots.'}];dump(cat/'WORKLIST.json',work)
    dump(cat/'round005/WORKLIST.json',{'status':'RUNNING','batch_completion_is_not_stop':True,'tasks':[{'id':'SLEEP_PPG43_reuse','status':'LOCAL_ORIGINAL_AND_HISTORICAL_CC_BY_FOUND'},{'id':'FIGSHARE_BCG32','status':'CURRENT_API_LICENSE_NULL_CHECK_PREVIOUS_PRIMARY_EVIDENCE'},{'id':'CAPNOBASE','status':'PRIMARY_LICENSE_AND_FILE_GATE_NEXT'},{'id':'DCSM','status':'RETRY_EXISTING_CONNECTION_ONLY'}]})
    print(json.dumps(summary),flush=True)

if __name__=='__main__':main()
