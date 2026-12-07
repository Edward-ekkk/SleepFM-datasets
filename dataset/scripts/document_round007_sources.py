"""Document an independent nasal source, same-night pairing and summary-only evidence."""
import json,os
from pathlib import Path
from stage_two_tier_payloads import REPO,dump,sha


def main():
    root=REPO/'dataset';cat=root/'catalog/two_tier';out=cat/'round007';reviews=json.loads((cat/'source_reviews.json').read_text('utf8'))
    nasal=json.loads((out/'NASAL_HOLTER_native_audit.json').read_text('utf8'));assert len(nasal['records'])==3
    folder=root/'partially_compatible/NASAL_HOLTER97';folder.mkdir(exist_ok=True)
    text='''# Nasal Holter97：约 24 小时的双鼻孔压力记录

**部分符合：新定位的论文原始发布，固定 3 人整段波形及同源睡眠片段已取得并核查；缺当前四通道和人工呼吸事件，不能直接输入冻结 TimeBase。**

[原始仓库](https://github.com/TimnaSoroka/identification_paper) · [论文](https://doi.org/10.1016/j.cub.2025.05.008)，Timna Soroka 等，魏茨曼科学研究所。研究以可穿戴 Nasal Holter 记录日常活动和睡眠期间的双鼻孔气流压力。仓库公开原件供研究，但未找到明确再分发许可：本库保存目录、官方直链、哈希、读取器和审计；原件在本地研究缓存，不宣称已公开再托管。

| 项目 | 实际核查结果 |
|---|---|
| 作者规模 | 97 个顶层受试者目录，139 个 All.mat（含重复测量）；139 不是 139 人，sleep/wake 不是新记录 |
| 固定抽样 | 按顶层人员号排序首、中、末：subj_001、subj_049、subj_097；共 3 份 All、3 份 comments、3 份 sleep |
| 完整性 | 文件大小及固定发布 Git blob SHA1、SHA256 通过；MAT 两列完整数值已读 |
| 通道 | 两列鼻压力，不是鼻压和热敏各一路；左右鼻孔列顺序尚未独立确认 |
| 极性 | 作者合并规则为第一列减第二列；本读取器保留两列原始极性，没有擅自相加或翻转 |
| 时间 | 作者代码采用 6 Hz；MAT 没有逐点时间戳或起始时间，保留名义相对时钟 |
| 名义跨度 | 87,337.67、86,711.83、87,374.67 秒，约 24.1–24.3 小时；不是已验证的睡眠/监督时长 |
| 睡眠对应 | 三个 sleep 数组均在同人的 All 中找到唯一、完整、逐点一致的连续范围；名义睡眠片段约 7.95–9.17 小时 |
| 睡眠依据 | 作者代码默认使用活动记录推得的时段，可选自报时段；不当作人工 PSG 分期 |
| 平台段 | 三份均有观测极值上的连续相同数值；subj_001 尾端还约有 590 秒常值。来源未给故障真值，不能确认是硬件削顶、掉线还是导出补值 |
| 去重 | 3 份整段双列数组不同；sleep 只是原记录的子集；完整训练集去重未完成 |
| 准入 | 缺 SpO2、胸带、腹带和人工 apnea/hypopnea，严格训练新增与事件监督窗口为 0 |

## 取得原件与读取

[官方固定文件链接与哈希](../../catalog/two_tier/round007/NASAL_HOLTER_download_manifest.json)。取得原件后：

```python
from dataset.scripts.nasal_holter_native_reader import read_nasal_holter
r = read_nasal_holter('your_research_cache/subj_001/All.mat')
# source_columns 原样保留；6 Hz 是作者名义值，不是从文件时间戳验证出的时钟。
```

可用于长时鼻压力形态和可疑平台段的辅助研究。平台段检测结果是待解释的观测，不能直接当“真实掉线”标签；更不能以任一鼻孔替代血氧或胸腹输入。

[逐人核查](../../catalog/two_tier/round007/NASAL_HOLTER_native_audit.json) · [sleep 子集逐点对应](../../catalog/two_tier/round007/NASAL_sleep_containment.json) · [作者代码语义证据](../../catalog/two_tier/round007/NASAL_HOLTER_semantics_evidence.json) · [读取器](../../scripts/nasal_holter_native_reader.py) · [返回目录](../README.md)
'''
    reviews['NASAL_HOLTER97']={'entry_kind':'adapted_or_downloaded_dataset','reason_labels':['3 人连续双鼻孔压力及睡眠子片段已读；无四通道/事件，名义时钟与平台段机制待核，原件再托管待核'],'latest_review':{'date':'2026-12-06','round':'catalog/two_tier/round007','new_original_recordings':3,'strict_training_nights_added':0},'readme_markdown':text};(folder/'README.md').write_text(text,encoding='utf8')
    folder=root/'partially_compatible/FIGSHARE_BCG32_212NIGHTS';manifest=json.loads((out/'BCG_pairs_download_manifest.json').read_text('utf8'));payload=json.loads((folder/'PAYLOADS.json').read_text('utf8'));assert not manifest['errors']
    for r in manifest['files']:
        src=REPO/r['cache_path'];dest=folder/'data'/r['member'];dest.parent.mkdir(parents=True,exist_ok=True);dest.resolve().relative_to(folder.resolve());assert sha(src)==r['sha256']
        if not dest.exists():os.link(src,dest)
        row={'path':dest.relative_to(REPO).as_posix(),'bytes':r['bytes'],'sha256':r['sha256'],'storage':'git_lfs','role':'same_night_BCG_original_archive_member'}
        payload['files']=[x for x in payload['files'] if x['path']!=row['path']]+[row]
    payload['files_count']=len(payload['files']);dump(folder/'PAYLOADS.json',payload)
    text=reviews['FIGSHARE_BCG32_212NIGHTS']['readme_markdown']
    text=text.replace('3 个完整原始呼吸带文件已下载并逐点读取，另保留作者说明和处理脚本','3 个完整原始呼吸带文件及对应的 3 个同夜 BCG 文件已下载并逐点读取，另保留作者说明和处理脚本')
    text=text.replace('每份只有 Resp 胸带数值；本次未下载配对 BCG，不能声称已获得四路同步输入','20 Hz 呼吸带与 140 Hz 床垫 BCG 已配对，仍缺当前模型的气流、SpO2、独立腹带')
    text=text.replace('共 3 个呼吸 CSV、1 个说明工作簿、4 个作者脚本','共 3 个呼吸 CSV、3 个同夜 BCG CSV、1 个说明工作簿、4 个作者脚本')
    text=text.replace('适合后续扩展床垫/胸带的条件比较。当前只有胸带原件抽样，不能报告同夜 BCG 对比或整夜 AHI。','''同夜起点并不相同：呼吸带相对 BCG 的起点差分别为 +138.099、−74.015、+117.629 秒；按发布起点和采样率得到的名义重叠为 33,836.15、23,149.235、26,006.10 秒。读取器不按行号强行对齐，也未独立验证设备时钟漂移。新增的是同 3 夜的传感器原件，不增加夜数。

可继续做床垫/胸带形态及条件比较，不能报告当前四通道整夜 AHI。[配对起点与重叠证据](../../catalog/two_tier/round007/BCG_pair_native_audit.json)；BCG 用 `read_bcg32_signal(path, 'BCG')` 读取。''')
    reviews['FIGSHARE_BCG32_212NIGHTS'].update(readme_markdown=text,latest_review={'date':'2026-12-06','round':'catalog/two_tier/round007','same_existing_nights_paired':3,'new_recording_nights':0,'strict_training_nights_added':0});(folder/'README.md').write_text(text,encoding='utf8')
    folder=root/'partially_compatible/CONTROLLED_BREATHING_STATS';folder.mkdir(exist_ok=True);m=json.loads((out/'CONTROLLED_BREATHING_download_manifest.json').read_text('utf8'));files=[]
    for r in m['files']:
        src=REPO/r['cache_path'];dest=folder/'data'/r['filename'];dest.parent.mkdir(exist_ok=True);assert sha(src)==r['sha256']
        if not dest.exists():os.link(src,dest)
        files.append({'path':dest.relative_to(REPO).as_posix(),'bytes':r['bytes'],'sha256':r['sha256'],'source_url':r['url'],'storage':'git_lfs','role':'original_published_summary_table_not_waveforms'})
    dump(folder/'PAYLOADS.json',{'files_count':len(files),'files':files});(folder/'.gitattributes').write_text('data/** filter=lfs diff=lfs merge=lfs -text\n',encoding='ascii')
    text='''# 控制呼吸与自主神经调制：仅汇总表

**部分符合／统计资料：作者发布表格已下载核查，但没有原始波形，不计原始记录或训练夜。**

[Zenodo 原始来源](https://zenodo.org/records/12806431)，DOI 10.5281/zenodo.12806431，CC0。作者 Agnieszka Uryga、Monika Najdek、Mikołaj Najda、Piotr Urbański、Cyprian Mataczyński、Teodor Buchner，主要来自弗罗茨瓦夫理工大学。

作者研究 34 名健康成人的控制呼吸，说明提到 CNAP/Finapres 血压设备及经鼻导管的 Nonin RespSense CO2 监护。实际公开文件 `baza_nonlinear.csv` 只有 34 行、27 列汇总参数；不能把实验设备说明当成已公开这些设备的连续波形。

| 项目 | 文件核查 |
|---|---|
| 原件 | 10,239 字节；官方 MD5、本地 SHA256 通过 |
| 内容 | 不同呼吸节律下的血压、末呼气 CO2、心率及统计指标；CNAP 19 行、Finapres NOVA 15 行 |
| 格式 | 分号分列、小数逗号；数值字段全部可读，保留原 CSV |
| 时间/标签 | 无逐点时间轴、无人工睡眠分期或呼吸事件 |
| 用途 | 实验背景与汇总统计参考，不能进行波形、窗口或整夜 AHI 实验 |
| 计数 | 取得原始发布表 1 份；原始波形记录、事件窗口、严格训练夜均为 0 |

文件位于 `data/baza_nonlinear.csv`；[文件清单](PAYLOADS.json)。使用 `read_controlled_breathing_stats(path)` 读取，返回的 `signals` 与 `sample_time` 均为 None。

[表格核查](../../catalog/two_tier/round007/CONTROLLED_BREATHING_table_audit.json) · [读取器](../../scripts/controlled_breathing_stats_reader.py) · [返回目录](../README.md)
'''
    reviews['CONTROLLED_BREATHING_STATS']={'entry_kind':'adapted_or_downloaded_dataset','reason_labels':['原始发布汇总表已取得；无波形/时间轴，不能作为原始训练样本'],'latest_review':{'date':'2026-12-06','round':'catalog/two_tier/round007','summary_rows':34,'new_raw_waveform_records':0,'strict_training_nights_added':0},'readme_markdown':text};(folder/'README.md').write_text(text,encoding='utf8');dump(cat/'source_reviews.json',reviews)
    add=cat/'ADDITIONAL_SOURCES.jsonl';rows=[json.loads(l) for l in add.read_text('utf8').splitlines() if l]
    for item in [{'dataset_id':'NASAL_HOLTER97','record_id':'GITHUB-796058118','title':'Nasal Holter97: Humans have nasal respiratory fingerprints','source_url':'https://github.com/TimnaSoroka/identification_paper','doi':'10.1016/j.cub.2025.05.008','license':'UNSPECIFIED_RAW_REHOST_HOLD','status':'THREE_ORIGINAL_NASAL_RECORDS_PARSED_PARTIAL','checked_date':'2026-12-06'},{'dataset_id':'CONTROLLED_BREATHING_STATS','record_id':'ZENODO-12806431','title':'Nonlinear method to assess autonomic modulation during controlled breathing: summary table only','source_url':'https://zenodo.org/records/12806431','doi':'10.5281/zenodo.12806431','license':'CC0-1.0','status':'ORIGINAL_SUMMARY_TABLE_READ_NOT_RAW_WAVEFORMS','checked_date':'2026-12-06'}]:rows=[r for r in rows if r.get('record_id')!=item['record_id']]+[item]
    add.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf8')
    summary={'status':'VERIFIED_PARTIAL_SOURCES_CONTINUE_ROUND008','batch_completion_is_not_stop':True,'new_catalog_source_identities':2,'new_nasal_raw_recordings':3,'same_night_BCG_modality_files_added':3,'new_nights_from_BCG_pairing':0,'summary_only_original_tables_added':1,'new_raw_recordings_from_summary_table':0,'new_public_original_files':4,'raw_nasal_files_kept_research_local':9,'new_strict_training_nights':0,'existing_1475_pool_repairs':0,'model_inference_performed':False,'full_training_dedup_completed':False,'next_round':'round008'};dump(out/'SUMMARY.json',summary)
    (out/'README.md').write_text('''# 第七批：连续鼻压力、同夜 BCG 和汇总表分流

[Nasal Holter97](../../../partially_compatible/NASAL_HOLTER97/README.md) 是新定位的原始论文来源，固定 3 人的约 24 小时双鼻孔压力已取得，睡眠子片段逐点包含关系已核；长平台段仍缺机制解释，不擅自称为真实掉线。

[BCG32](../../../partially_compatible/FIGSHARE_BCG32_212NIGHTS/README.md) 补齐原 3 夜的 BCG，核对了各自起点和名义重叠，没有新增 3 夜。[控制呼吸汇总表](../../../partially_compatible/CONTROLLED_BREATHING_STATS/README.md) 只作为统计资料归档，不计原始波形。

Dreem 当前入口重核后仍指向先前已审计的同一发布，已有 74 份 HDF 架构结论为缺模型呼吸四路及事件；没有重复下载 58 GB。继续下一批 Dryad 热敏来源、机构仓库的带/加速度呼吸来源核查。

[统计](SUMMARY.json) · [下一批](../round008/WORKLIST.json) · [连续工作清单](../WORKLIST.json)
''',encoding='utf8')
    dump(out/'WORKLIST.json',{'status':'CHECKPOINT_CONTINUE_ROUND008','batch_completion_is_not_stop':True,'tasks':[{'source':'NASAL_HOLTER97','status':'3_RAW_RECORDS_AND_SLEEP_CONTAINMENT_VERIFIED_PARTIAL_ONLY'},{'source':'BCG32_PAIRING','status':'3_EXISTING_NIGHTS_MODALITY_REPAIRED_NO_NEW_NIGHTS'},{'source':'CONTROLLED_BREATHING_STATS','status':'SUMMARY_ONLY_NOT_RAW_RECORDS'},{'source':'DREEM_DOD','status':'SAME_RELEASE_ALREADY_74_SCHEMA_REVIEWS_NO_REDOWNLOAD'}]})
    queue=[{'priority':1,'source':'DRYAD_THERMISTOR','action':'Read source README and fixed small MAT pilots; distinguish processed trial/phase arrays from continuous original thermistor; no 374 MB statistics download.'},{'priority':2,'source':'GDANSK_RESPIRATORY_RHYTHM','action':'Inspect institutional original release, rights and per-point noise/phase label provenance; paired sensors not independent recordings.'},{'priority':3,'source':'MENDELEY_THERMISTOR7','action':'Check original thermal source and file formats; no medical efficacy inference or full quartet assumption from device list.'}]
    work=json.loads((cat/'WORKLIST.json').read_text('utf8'));work.update(current_round='round008/WORKLIST.json',latest_completed_round='round007/SUMMARY.json',latest_checkpoint='round007/SUMMARY.json',next_batch=queue);dump(cat/'WORKLIST.json',work);dump(cat/'round008/WORKLIST.json',{'status':'RUNNING','batch_completion_is_not_stop':True,'tasks':[dict(x,status='RUNNING' if x['priority']==1 else 'QUEUED') for x in queue]})
    print(json.dumps(summary),flush=True)


if __name__=='__main__':main()
