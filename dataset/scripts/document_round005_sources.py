"""Recover held originals and document research-only pilots without upgrading admission."""
import json, os
from pathlib import Path
from stage_two_tier_payloads import REPO, dump, sha


def main():
    root=REPO/'dataset';cat=root/'catalog/two_tier';out=cat/'round005'
    sleep=json.loads((out/'SLEEP43_native_audit.json').read_text('utf8'))
    cap=json.loads((out/'CAPNOBASE_native_audit.json').read_text('utf8'))
    assert len(sleep['records'])==43 and len(cap['records'])==3
    src=REPO/'private_cache/two_tier_round005/SLEEP_PPG43/sleepData.mat'
    folder=root/'partially_compatible/SLEEP_PPG43';dest=folder/'data/sleepData.mat';dest.parent.mkdir(exist_ok=True)
    assert sha(src)==sleep['original_file_SHA256']
    if not dest.exists():os.link(src,dest)
    assert sha(dest)==sha(src)
    dump(folder/'PAYLOADS.json',{'source':'SLEEP_PPG43','files_count':1,'files':[{'path':dest.relative_to(REPO).as_posix(),'bytes':dest.stat().st_size,'sha256':sha(dest),'source_url':'https://ndownloader.figshare.com/files/12209393','storage':'git_lfs','role':'previously_held_original_release','license_evidence':'catalog/two_tier/round005/SLEEP43_original_acquisition_provenance.json'}]})
    (folder/'.gitattributes').write_text('data/** filter=lfs diff=lfs merge=lfs -text\n',encoding='ascii')
    reviews=json.loads((cat/'source_reviews.json').read_text('utf8'))
    text='''# Sleep PPG43：儿童 PPG 与口鼻压力片段

**部分符合：此前已取得的原始 MAT 已恢复到本库，43 个片段全部读取；这是原件恢复，不是新增 43 个成人睡眠夜。**

[Figshare 原始来源](https://doi.org/10.6084/m9.figshare.6683807.v2) · [论文](https://www.frontiersin.org/journals/physiology/articles/10.3389/fphys.2018.00948/full)。发布者 Parastoo Dehkordi。原始采集时保存的官方元数据为 CC-BY-4.0；当前 API 许可字段为空。本库复用已经持有、哈希相同的许可副本，保存[原始许可证据](../../catalog/two_tier/round005/SLEEP43_original_acquisition_provenance.json)，不将当前空字段描述为新授权。

论文报告 BC Children's Hospital 的 43 名儿童接受睡眠检查，使用 Embla Sandman S4500 PSG，并有额外 Phone Oximeter 采集。公开文件是选出的 PPG 与口鼻压力数组，未包含完整 PSG。原始研究采样设置与发布数组的采样率不同，读取器采用文件中的 10 Hz。

| 项目 | 文件核查结果 |
|---|---|
| 原件 | sleepData.mat，12,258,769 字节；发布 MD5 与本地 SHA256 核对通过 |
| 片段 | subject1–subject43；每段两路各 12,600 点，文件 fs=10 Hz，数组跨度 1,260 秒（21 分钟） |
| 描述差异 | 论文称约 20 分钟；保留实际数组和原采样率，不静默裁成 20 分钟 |
| 缺少输入 | 没有公开实测 SpO2、胸带、腹带，不能直接填入 TimeBase 四路输入 |
| 标签 | 有 PPG SQI、气流 artifact、呼吸频率参考；没有可区分的 apnea/hypopnea 起止真值 |
| artifact 的含义 | 论文把暂停、低通气也列入气流 artifact；18 个片段包含此标记，不能将它当成纯粹掉线标签或独立呼吸事件标签 |
| 窗口参考 | 每段 winRR 有 40 个值，但未核清逐值时间轴，读取器不补造窗口时间 |
| 去重 | 43 组完整 PPG+气流数组未发现完全相同；未完成完整训练集及局部重叠核查 |
| 准入 | 儿童短片段、缺通道与事件真值；新增严格训练夜、事件监督窗口均为 0 |

## 原件和读取

`data/sleepData.mat` 通过 Git LFS 保存实际文件；[文件清单](PAYLOADS.json)。适合 PPG/压力呼吸信息与信号质量的辅助研究；不能直接据此计算整夜 AHI。

```python
from dataset.scripts.sleep_ppg43_native_reader import read_sleep_ppg43
r = read_sleep_ppg43('dataset/partially_compatible/SLEEP_PPG43/data/sleepData.mat', 'subject1')
# 原始 artifact 保存在 airflow_mixed_artifact_mask；apnea_event_truth 为 None。
```

[43 段逐条核查](../../catalog/two_tier/round005/SLEEP43_native_audit.json) · [读取器](../../scripts/sleep_ppg43_native_reader.py) · [返回目录](../README.md)
'''
    reviews['SLEEP_PPG43']={'entry_kind':'adapted_or_downloaded_dataset','reason_labels':['43 个已持有儿童原始片段恢复；混合 artifact 不能作为暂停事件或纯采集故障真值'],'latest_review':{'date':'2026-12-06','round':'catalog/two_tier/round005','existing_records_recovered':43,'new_acquisition_records':0,'strict_training_nights_added':0},'readme_markdown':text}
    (folder/'README.md').write_text(text,encoding='utf8')
    folder=root/'partially_compatible/DC-7a3f51a8413a'
    text='''# CapnoBase IEEE TBME Respiratory Rate Benchmark

**部分符合：固定抽取的 3 个原始病例已下载并读取，存在参考时间轴疑点；尚未将全部 42 个病例描述为已核查。**

[Borealis 官方来源](https://doi.org/10.5683/SP2/NLB8IT)。发布者 Walter Karlen、J. Mark Ansermino、Guy A. Dumont。该来源是麻醉监护中的 CO2、ECG、PPG 呼吸频率基准，包含儿童与成人，不是整夜睡眠暂停数据库。

原站无需申请可下载，采用自定义使用条款；[官方条款与文件清单快照](../../catalog/two_tier/round005/CAPNOBASE_RR_source_manifest.json)允许研究、比较和结果验证，禁止尝试识别受试者。捕获条款未明确授予本库原件再托管权，因此原件保存在本地研究缓存，GitHub 提供读取代码、核查结果及官方直链；不声称原件已经上传本库。

| 项目 | 三份原件核查结果 |
|---|---|
| 固定抽样 | 按文件名排序首、中、末：0009_8min、0128_8min、0370_8min；抽样不按波形或指标好坏选择 |
| 波形 | CO2、ECG、pleth 各 144,001 点，300 Hz，末样本时间 480 秒；保留首尾端点 |
| 标签 | 吸气/呼气位置、心搏位置、部分伪影位置；无睡眠分期或暂停/低通气事件真值 |
| 空数组 | MATLAB_empty 数组正确解为空，不能把内部 [0,0] 表示当成两个有效标注 |
| 时间疑点 | 三例发布 RR 横轴等于后一个吸气样本位置/300 + 16 秒，部分超出末样本；RR 数值与吸气间距计算一致 |
| 解释范围 | 16 秒是测得的数值关系，不等于已解释的生理延迟；不自动平移，样本索引起点仍待核 |
| 去重 | 三例整组波形未发现完全相同；完整训练集去重未完成 |
| 四通道/准入 | CO2 不能补足气流、SpO2、胸腹四路；新增严格训练夜、事件监督窗口均为 0 |

## 下载和读取

[已下载文件与官方链接](../../catalog/two_tier/round005/CAPNOBASE_download_manifest.json)记录每个文件发布 MD5 核对与 SHA256。将官方 MAT 下载至自己的研究目录后：

```python
from dataset.scripts.capnobase_native_reader import read_capnobase
r = read_capnobase('your_research_cache/0009_8min.mat')
# reference_series 保留发布横轴；不自动减去 16 秒，不制造暂停标签。
```

同站另一条目“8-minute (long)”出现重合病例编号。不同 DOI、不同文件 MD5 均不能证明人员独立，不将这两条目直接累加为独立队列。这里只核对原站去标识化发布编号，不作个人身份识别。

[逐例原件核查](../../catalog/two_tier/round005/CAPNOBASE_native_audit.json) · [来源版本对照](../../catalog/two_tier/round005/CAPNOBASE_long_vs_RR_identity.json) · [读取器](../../scripts/capnobase_native_reader.py) · [返回目录](../README.md)
'''
    reviews['DC-7a3f51a8413a']={'entry_kind':'adapted_or_downloaded_dataset','reason_labels':['3 个原始病例已下载读取；参考轴偏移待核、无完整四通道/睡眠事件，原件再托管待核'],'latest_review':{'date':'2026-12-06','round':'catalog/two_tier/round005','new_acquisition_records':3,'strict_training_nights_added':0},'readme_markdown':text}
    (folder/'README.md').write_text(text,encoding='utf8');dump(cat/'source_reviews.json',reviews)
    summary={'status':'VERIFIED_PARTIAL_SOURCES_CONTINUE_ROUND006','batch_completion_is_not_stop':True,'new_source_identities':0,'SLEEP_PPG43_existing_original_records_recovered':43,'CAPNOBASE_new_original_pilot_records_acquired':3,'new_public_original_payload_files':1,'CAPNOBASE_local_research_files_not_publicly_rehosted':3,'new_strict_training_nights':0,'existing_1475_pool_repairs':0,'model_inference_performed':False,'full_training_dedup_completed':False,'next_round':'round006'}
    dump(out/'SUMMARY.json',summary)
    (out/'README.md').write_text('''# 第五批：既有原件恢复与 CapnoBase 抽样

[Sleep PPG43](../../../partially_compatible/SLEEP_PPG43/README.md) 恢复已持有的 43 个儿童片段，MAT、读取器、混合伪影语义和实际 21 分钟数组长度均已核对；不计作新增夜。

[CapnoBase RR](../../../partially_compatible/DC-7a3f51a8413a/README.md) 新下载 3 例并读取，发现 RR 参考轴与吸气标注存在固定 16 秒数值偏移。原件留研究缓存，公开代码、官方链接和证据。

本批未新增严格成人事件训练夜，也未执行模型推理。BCG 找回历史官方 CC-BY 元数据，继续少量原件核查；DCSM 服务器连接拒绝已记录，保留恢复任务，不重复下载 153 GB。

[统计](SUMMARY.json) · [下一批](../round006/WORKLIST.json) · [连续工作清单](../WORKLIST.json)
''',encoding='utf8')
    dump(out/'WORKLIST.json',{'status':'CHECKPOINT_CONTINUE_ROUND006','batch_completion_is_not_stop':True,'tasks':[{'id':'SLEEP_PPG43_reuse','status':'43_RESTORED_AND_READ'},{'id':'CAPNOBASE','status':'3_PILOTS_PARSED_REFERENCE_AXIS_HOLD_CONTINUE_FULL_RESEARCH_DOWNLOAD'},{'id':'FIGSHARE_BCG32','status':'HISTORICAL_PRIMARY_CC_BY_FOUND_CONTINUE_RANGE_PILOT'},{'id':'DCSM','status':'CONNECTION_REFUSED_DEFER_UNTIL_NEW_AVAILABILITY'}]})
    queue=[{'priority':1,'source':'CAPNOBASE_RR','action':'Acquire remaining 39 original MAT files for research, preserving 3 existing pilots and source reference axes; do not rehost raw under unclear custom terms.'},{'priority':2,'source':'FIGSHARE_BCG32','action':'Use captured original CC-BY metadata and range-based ZIP extraction for fixed respiration pilots; avoid 1.6 GB full download on low disk.'},{'priority':3,'source':'ZENODO_RESPIRATION_NEW','action':'Check 19115193 latest version and 19235325 source identity, rights and actual reference waveform availability, then bounded originals.'}]
    work=json.loads((cat/'WORKLIST.json').read_text('utf8'));work.update(current_round='round006/WORKLIST.json',latest_completed_round='round005/SUMMARY.json',latest_checkpoint='round005/SUMMARY.json',next_batch=queue);dump(cat/'WORKLIST.json',work)
    dump(cat/'round006/WORKLIST.json',{'status':'RUNNING','batch_completion_is_not_stop':True,'tasks':[dict(x,status='QUEUED') for x in queue]})
    print(json.dumps(summary),flush=True)


if __name__=='__main__':main()
