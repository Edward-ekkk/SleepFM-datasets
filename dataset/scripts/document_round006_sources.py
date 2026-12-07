"""Publish verified partial originals and keep all acquisition denominators explicit."""
import json,os
from pathlib import Path
from stage_two_tier_payloads import REPO,dump,sha


def stage(folder,manifest,relative):
    files=[]
    for r in manifest['files']:
        src=REPO/r['cache_path'];dest=folder/'data'/relative(r);dest.parent.mkdir(parents=True,exist_ok=True)
        assert sha(src)==r['sha256']
        if not dest.exists():os.link(src,dest)
        assert sha(dest)==r['sha256']
        files.append({'path':dest.relative_to(REPO).as_posix(),'bytes':r['bytes'],'sha256':r['sha256'],'storage':'git_lfs','role':'original_publisher_file_or_complete_archive_member'})
    dump(folder/'PAYLOADS.json',{'files_count':len(files),'files':files})
    (folder/'.gitattributes').write_text('data/** filter=lfs diff=lfs merge=lfs -text\n',encoding='ascii')


def main():
    root=REPO/'dataset';cat=root/'catalog/two_tier';out=cat/'round006';reviews=json.loads((cat/'source_reviews.json').read_text('utf8'))
    cap=json.loads((out/'CAPNOBASE_native_audit.json').read_text('utf8'));bcg=json.loads((out/'BCG_native_audit.json').read_text('utf8'));rsa=json.loads((out/'RSA_native_audit.json').read_text('utf8'))
    assert len(cap['records'])==42 and len(bcg['records'])==3 and rsa['band_sessions']==184
    text=reviews['DC-7a3f51a8413a']['readme_markdown']
    text=text.replace('固定抽取的 3 个原始病例已下载并读取，存在参考时间轴疑点；尚未将全部 42 个病例描述为已核查。','全部 42 个原始病例已下载并读取；参考时间轴存在固定偏移，一例还有重复吸气标注和无穷大 RR 参考。')
    text=text.replace('三份原件核查结果','42 份原件核查结果').replace('| 固定抽样 | 按文件名排序首、中、末：0009_8min、0128_8min、0370_8min；抽样不按波形或指标好坏选择 |','| 获取范围 | 先固定核查 3 例，再取得余下 39 例；官方 42 个 `_8min.mat` 全部下载、MD5 核对并读取 |')
    text=text.replace('三例发布 RR 横轴','全部 42 例发布 RR 横轴').replace('三例整组波形未发现完全相同','42 例整组波形未发现完全相同')
    text=text.replace('| 去重 |','| 额外标签问题 | 0133_8min 有 5 个重复吸气间距，发布 RR 对应 5 个无穷大值；原值保留，不填成正常参考 |\n| 去重 |')
    text=text.replace('round005/CAPNOBASE_download_manifest.json','round006/CAPNOBASE_download_manifest.json').replace('round005/CAPNOBASE_native_audit.json','round006/CAPNOBASE_native_audit.json')
    reviews['DC-7a3f51a8413a'].update(reason_labels=['42 例全量原件已核；参考轴偏移，0133 重复吸气及 5 个无穷大 RR，原件再托管待核'],readme_markdown=text,latest_review={'date':'2026-12-06','round':'catalog/two_tier/round006','total_original_cases_acquired':42,'additional_cases_this_round':39,'strict_training_nights_added':0})
    (root/'partially_compatible/DC-7a3f51a8413a/README.md').write_text(text,encoding='utf8')
    folder=root/'partially_compatible/FIGSHARE_BCG32_212NIGHTS';m=json.loads((out/'BCG_download_manifest.json').read_text('utf8'));assert not m['errors'];stage(folder,m,lambda r:Path(r['member']))
    text='''# BCG32：自然睡眠中的床垫 BCG 与参考传感器

**部分符合：3 个完整原始呼吸带文件已下载并逐点读取，另保留作者说明和处理脚本；没有把发布的 212 夜全部记作已取得或可训练。**

[Figshare 原始来源](https://doi.org/10.6084/m9.figshare.26013157.v1) · [原始论文](https://www.nature.com/articles/s41597-024-03950-5)。作者 Yong-Xian Li 等。已保存的官方原始元数据为 CC-BY-4.0，当前 API 许可字段为空；[原始许可及文件身份](../../catalog/two_tier/round006/BCG_original_license_metadata.json)保留对应的 ZIP 文件 ID 与发布 MD5。

研究在自然睡眠环境采集床垫 BCG，部分夜还有 Polar H9 心搏间期和电容式胸带参考。原发布共 32 人、212 个 BCG 夜，压缩包仅有 53 个呼吸带 CSV；参考传感器并非每夜齐全。

| 项目 | 本次实际核查 |
|---|---|
| 固定抽样 | 53 份呼吸带文件按名字排序的首、中、末：07_20231116、24_20231201、32_20240125 |
| 原件完整性 | HTTP 范围读取整个所选 ZIP 成员，逐成员 CRC、SHA256 通过；未下载或验证整个 1.6 GB ZIP 的 MD5 |
| 输入 | 每份只有 Resp 胸带数值；本次未下载配对 BCG，不能声称已获得四路同步输入 |
| 时间 | 第二行保存起始 Unix 毫秒时间和 20 Hz，之后每行一个呼吸值，没有独立逐点时间戳 |
| 名义跨度 | 33,836.15、23,223.25、26,006.10 秒，约 6.45–9.40 小时；不是已核监督时长 |
| 完整性限制 | 三份数值有限；等间隔轴由文件 fs 构造，无法仅凭行数排除设备实际掉点 |
| 标签 | 无人工睡眠呼吸事件；不能把没有标注的时间当阴性 |
| 去重 | 三份完整呼吸数组不同；公开人员号不同不等于完整训练集去重已完成 |
| 准入 | 缺气流、SpO2、腹带及人工事件；新增严格训练夜和事件窗口为 0 |

## 原件和读取

原始成员保留在 `data/dataset/`，不改作者目录或 CSV 内容；[文件清单](PAYLOADS.json)。共 3 个呼吸 CSV、1 个说明工作簿、4 个作者脚本；脚本仅归档，没有执行其插补、异常值替换逻辑。

```python
from dataset.scripts.bcg32_native_reader import read_bcg32_resp
r = read_bcg32_resp('dataset/partially_compatible/FIGSHARE_BCG32_212NIGHTS/data/dataset/data/07/Reference/resp/07_20231116_resp.csv')
# 保留 source_first_timestamp_unix_ms；nominal_relative_time_seconds 是名义时钟。
```

适合后续扩展床垫/胸带的条件比较。当前只有胸带原件抽样，不能报告同夜 BCG 对比或整夜 AHI。

[下载与范围证据](../../catalog/two_tier/round006/BCG_download_manifest.json) · [逐条核查](../../catalog/two_tier/round006/BCG_native_audit.json) · [读取器](../../scripts/bcg32_native_reader.py) · [返回目录](../README.md)
'''
    reviews['FIGSHARE_BCG32_212NIGHTS']={'entry_kind':'adapted_or_downloaded_dataset','reason_labels':['3 个完整呼吸带原始成员已读；212 夜仅为作者总规模，缺模型四通道与事件真值'],'latest_review':{'date':'2026-12-06','round':'catalog/two_tier/round006','new_acquired_respiration_records':3,'strict_training_nights_added':0},'readme_markdown':text};(folder/'README.md').write_text(text,encoding='utf8')
    folder=root/'partially_compatible/DC-77a9655da58b';m=json.loads((out/'RSA_download_manifest.json').read_text('utf8'));assert not m['errors'];stage(folder,m,lambda r:Path(r['filename']))
    text='''# 节律与自由呼吸：Sleepsense 呼吸带和心搏间期

**部分符合：最新公开版本的 6 个原始发布文件已全部下载；实际读到 184 个呼吸带会话、208 个 RR 会话，不能按“35 人 × 6 次”补齐缺失记录。**

[Zenodo 最新核查版本 23820925](https://zenodo.org/records/23820925)（1.1.2，CC-BY-4.0）· [原版本 19115193](https://zenodo.org/records/19115193)。作者 Tony Estrella、Juan Ramos Castro、Josep-Maria Losilla、Lluis Capdevila，来自巴塞罗那自治大学、加泰罗尼亚理工大学。不同版本归入同一数据集，不重复计人或会话。

作者报告 35 名健康成人，在数周内完成节律呼吸与自由呼吸交替实验。节律目标从每分钟 6.5 次逐步减至 4.5 次。呼吸振幅来自 Sleepsense 带，RR 是心搏间期，不能当作原始 ECG 波形。

| 项目 | 原件核查结果 |
|---|---|
| 发布文件 | resp_hrvb.txt、RR_long_format.csv、raw_data_RSA.xlsx、data_dictionary.xlsx、hrv_indexes.xlsx、breathing_frequency.xlsx；官方 MD5 与本地 SHA256 通过 |
| 呼吸数据 | 35 人、184 个人员-会话组合；每个已发布处理序列的时间跨度 1079.9 秒，约 18 分钟，而非说明概述的 20 分钟 |
| RR 数据 | 35 人、208 个组合；比呼吸带多 24 个组合，不能把这些组合的呼吸信号自行补齐 |
| 会话异常 | RR 文件出现 006/s7，与说明的 1–6 次不一致；保留发布标签，不静默重命名 |
| 时钟 | 已发布呼吸数组时钟递增，正时间差中位数约 0.1 秒，未发现大于 1.5 倍中位数的步进；不是对原始设备掉点的独立验证 |
| 数值 | 184 个呼吸带数组数值有限；不同完整数组未发现相同哈希 |
| 标签语义 | protocol_step 是呼吸节律目标，output 是节律/自由呼吸；都不是 apnea/hypopnea 事件标签 |
| 原始 RR 工作簿 | 文件及内部 ZIP CRC 已核，表头结构已看；尚未完成全部单元格到处理 CSV 的数值追溯，不能称其已逐点一致 |
| 准入 | 缺气流、SpO2、独立胸腹组合及睡眠事件，严格训练新增、事件监督窗口为 0 |

## 原件和读取

6 个原始发布文件在 `data/`，包括处理后的发布序列和未裁剪 RR 工作簿，角色不混淆。[文件清单](PAYLOADS.json)。

```python
from dataset.scripts.paced_free_rsa_reader import read_rsa_series
resp = read_rsa_series('dataset/partially_compatible/DC-77a9655da58b/data/resp_hrvb.txt', 'resp')
r = resp[('001', 's1')]
# source_time_seconds 为原表时钟，source_paced_vs_free 不是睡眠事件。
```

适合不同呼吸节律及真实带传感器的辅助研究。不能用于当前冻结模型四通道整夜 AHI 评估。完整训练集去重、实际设备连续性与跨设备同步独立复核仍未完成。

[184 个会话与缺项清单](../../catalog/two_tier/round006/RSA_native_audit.json) · [官方新版元数据](../../catalog/two_tier/round006/19115193_latest_primary.json) · [读取器](../../scripts/paced_free_rsa_reader.py) · [返回目录](../README.md)
'''
    reviews['DC-77a9655da58b']={'entry_kind':'adapted_or_downloaded_dataset','reason_labels':['全部 6 发布文件取得；184 呼吸会话/208 RR 会话，部分参考缺失与会话编号待核，无四通道/睡眠事件'],'latest_review':{'date':'2026-12-06','round':'catalog/two_tier/round006','band_sessions':184,'RR_sessions':208,'strict_training_nights_added':0},'readme_markdown':text};(folder/'README.md').write_text(text,encoding='utf8')
    dump(cat/'source_reviews.json',reviews)
    summary={'status':'VERIFIED_PARTIAL_SOURCES_CONTINUE_ROUND007','batch_completion_is_not_stop':True,'new_source_identities':0,'CAPNOBASE_additional_original_cases':39,'CAPNOBASE_total_original_cases':42,'BCG_new_complete_respiration_members':3,'RSA_downloaded_release_files':6,'RSA_band_sessions':184,'RSA_RR_sessions':208,'RSA_people_in_release':35,'new_public_original_files':14,'new_strict_training_nights':0,'existing_1475_pool_repairs':0,'full_training_dedup_completed':False,'model_inference_performed':False,'next_round':'round007'};dump(out/'SUMMARY.json',summary)
    (out/'README.md').write_text('''# 第六批：批量补全与真实呼吸带原件

[CapnoBase](../../../partially_compatible/DC-7a3f51a8413a/README.md) 从 3 例补到 42 例，全部核查。所有病例有同一参考轴偏移，0133 另有重复吸气和 5 个无穷大 RR，不能静默当作有效参考。

[BCG32](../../../partially_compatible/FIGSHARE_BCG32_212NIGHTS/README.md) 取得 3 个完整呼吸带成员；[节律/自由呼吸](../../../partially_compatible/DC-77a9655da58b/README.md) 取得全部新版发布文件，实际是 184 个带会话、208 个 RR 会话。时钟、缺项、样本单位和读取方法已逐项记录。

均保留在部分符合类，未新增严格训练夜或模型结果。下一批继续鼻气流论文原件、不同设备和已有数据恢复；发现来源与新增原件单独统计。

[统计](SUMMARY.json) · [下一批](../round007/WORKLIST.json) · [总工作清单](../WORKLIST.json)
''',encoding='utf8')
    dump(out/'WORKLIST.json',{'status':'CHECKPOINT_CONTINUE_ROUND007','batch_completion_is_not_stop':True,'tasks':[{'id':'CAPNOBASE_RR','status':'ALL_42_READ_REFERENCE_HOLDS_PRESERVED'},{'id':'FIGSHARE_BCG32','status':'3_COMPLETE_MEMBERS_AUDITED'},{'id':'PACED_FREE_RSA','status':'ALL_6_PUBLISHED_FILES_AND_184_BAND_SESSIONS_AUDITED'},{'id':'USRP','status':'METADATA_RECHECKED_PROCESSED_RF_ONLY_REFERENCE_WAVEFORM_NOT_VERIFIED_DEFER'}]})
    queue=[{'priority':1,'source':'NASAL_HOLTER97','action':'Verify fixed three raw nasal-airflow records from independent paper source; clocks, sensor identity and real plateau evidence; no raw rehosting without license.'},{'priority':2,'source':'BCG32_pairing','action':'Acquire same-night BCG for the three existing respiration pilots; preserve filename and source timestamps, no additional night count.'},{'priority':3,'source':'new_paper_sources','action':'Continue original waveforms and actual sensor/clock evidence; retain feature-only exclusions with README.'}]
    work=json.loads((cat/'WORKLIST.json').read_text('utf8'));work.update(current_round='round007/WORKLIST.json',latest_completed_round='round006/SUMMARY.json',latest_checkpoint='round006/SUMMARY.json',next_batch=queue)
    for task in work['tasks']:
        if task['id']=='per_source_readmes':task['action']='每个来源保留独立 README；已持有原件或适配来源数量以最新 SUMMARY 为准，诊断核查与最终训练准入分别记录。'
    dump(cat/'WORKLIST.json',work);dump(cat/'round007/WORKLIST.json',{'status':'RUNNING','batch_completion_is_not_stop':True,'tasks':[dict(x,status='RUNNING' if x['priority']==1 else 'QUEUED') for x in queue]})
    print(json.dumps(summary),flush=True)


if __name__=='__main__':main()
