"""Persist verified acquisition, unresolved clock semantics, and access failures separately."""
import json
from stage_two_tier_payloads import REPO,dump

CAT=REPO/'dataset/catalog/two_tier';OUT=CAT/'round008'


def main():
    reviews=json.loads((CAT/'source_reviews.json').read_text('utf8'))
    texts={
    'DC-6058989292ce':'''# Gdańsk Respiratory Rhythm Phases Classification

**部分符合：46 组原始传感器/标签文件均可读；原始波形与相位标签的时间支持仍须核实，不能直接用于 TimeBase 呼吸事件训练。**

[大学原始仓库](https://mostwiedzy.pl/en/open-research-data/respiratory-rythm-phases-classifiction-dataset,40910301641618-0) · DOI 10.34808/ray2-4g53 · [论文](https://doi.org/10.1038/s41597-025-04625-5)。CC0；本轮官方文件可以直接下载，替代此前访问失败状态。

| 项目 | 实际核查 |
|---|---|
| 采集 | Gdańsk University of Technology；作者报告 3 人、张力计和两类加速度计；受控呼吸动作、咳嗽及暂停，不是睡眠 PSG |
| 原件 | 完整 27,027,204 字节 ZIP 通过发布者 multipart ETag 和所有成员 CRC；GitHub 只发布唯一的 data 子树 92 文件 |
| 数量 | 46 原始 CSV + 46 标签 TXT；包含同步传感器及处理版本，不能计成 46 人或 46 独立睡眠夜 |
| 波形 | 12 个 iNode 加速度记录标称 25 Hz；11 个 WitMotion 加速度及 23 个张力计记录标称 10 Hz；单条实际跨度 120.449–603.920 秒 |
| 时钟 | 46 个原始及标签时间轴均严格递增；保留逐点不等间隔时间，标称频率不用于替换时间戳 |
| 标签 | 处理后数值、相位码、时间三列；原码 -1、0、1、2、999 全保留；999 为来源噪声标记，不等于设备掉线或削顶真值 |
| 关键缺项 | 没有气流/SpO2/独立胸腹带四路，没有人工睡眠 apnea/hypopnea 起止及分期 |
| 当前用途 | 原生呼吸运动、采样不均匀、相位/噪声方法研究；训练前须另核相位时钟及标签产生方式 |

## 时间与标签为什么暂不直接配给原始采样点

46 个标签序列都比原始序列短。44 个标签时间表对应原时间表前缀；另外 2 个原 CSV 无表头，标签时间表从原始第 2 点开始。读取器明确识别这两个文件并保留真正的第 1 个样本。

所附代码采用 valid 平滑、滑窗归一化，写标签时使用原时间表前缀；另有自动标注、模型标注、人工修改及按 0.1 秒最近时间转移标签的路径。代码证据提示处理后数值的时间支持可能不同于同一行原始值，但尚不能确认每个文件的全部处理来源，也未做物理时延修正。因此原始波形、处理后波形及来源标签分别返回，标签映射统一保持 HOLD，不自动平移、补尾或构造临床阴性窗口。

## 去重与可用计数

代码目录重复保存了同一套 92 文件；这些镜像不再上传、不再计数。46 个完整原始时间/数值数组没有精确重复，但这不证明独立受试者或无裁剪/时移重叠。作者宣称同步的传感器仍按配对模态处理，完整训练集去重未完成。

本批新增严格训练夜、事件监督时长和窗口均为 0；没有运行 TimeBase 或新增 AHI ACC。

## 文件与读取

原件在本目录 data/，Git LFS 保存内容。[PAYLOADS.json](PAYLOADS.json) 列出每个文件、哈希及来源。压缩包中的应用程序、密钥库及代码数据镜像不属于发布数据子集。

```python
from dataset.scripts.gdansk_rhythm_native_reader import read_gdansk_pair
r = read_gdansk_pair(
    'dataset/partially_compatible/DC-6058989292ce',
    'data/inode_acc/raw/acc_normal.csv')
# raw_values / source_raw_time_seconds 为原始数据。
# source_normalized_values / source_phase_labels 使用自己的来源时间表。
# apnea_event_truth is None；不生成未经核实的四通道或事件窗口。
```

[46 组逐条审计](../../catalog/two_tier/round008/GDANSK_native_audit.json) · [处理代码证据](../../catalog/two_tier/round008/GDANSK_label_semantics_evidence.json) · [读取验证](../../catalog/two_tier/round008/READER_VERIFICATION.json) · [来源身份](metadata.json)
''',
    'DC-1d8b0cc669c3':'''# Respiration shapes response speed and accuracy with a systematic time lag

**部分符合、仅元数据已核；本轮文件下载被站点拒绝，不能写成已取得热敏原始波形。**

[Dryad 数据页](https://datadryad.org/dataset/doi:10.5061/dryad.4mw6m90mz) · [论文](https://doi.org/10.1098/rspb.2024.2566)。官方元数据为 CC0，最新核对版本 346505（v6），20 个文件约 424.8 MB。

论文采用面罩内热敏电阻与 BioSemi 采集，属于清醒行为实验。来源 README 描述的是复现实验的处理后 trial/phase 数据，不能根据论文设备清单推断 MAT 包里含连续原始热敏波形。12 个实验的参与人数不可直接累计为独立睡眠夜。

计划固定读取 README、代码及 Dataset_1/7/12 三个小 MAT。实际官方 API 文件路由返回 401，公开页面文件下载路由返回 403，因此没有取得这些文件；约 374 MB 的 Alignment_data 是对齐及替代统计材料，未盲目下载。保留访问回执后切换来源，不重复耗时尝试同一路由。

缺四通道、人工睡眠呼吸事件及原始文件验证。当前可用于追溯热敏采集文献，尚不能用于波形实验。新增原始记录、有效事件时长、监督窗口和严格准入均为 0；未做训练集波形去重。只有公开下载路径恢复或有新原始发布证据时再打开下载任务。

[官方元数据](../../catalog/two_tier/round008/DRYAD_THERMISTOR_primary.json) · [版本/文件清单](../../catalog/two_tier/round008/DRYAD_THERMISTOR_files.json) · [下载回执](../../catalog/two_tier/round008/DRYAD_download_manifest.json) · [来源身份](metadata.json)
''',
    'MENDELEY_THERMISTOR7':'''# Acupuncture impedance and thermistor respiration — seven participants

**部分符合、待原件验证；当前仅确认来源描述，实际文件未下载。**

[作者 Mendeley Data V1](https://data.mendeley.com/datasets/xzjbv2h943/1)，DOI 10.17632/xzjbv2h943.1，Fletcher Kovich。官方来源标注 CC-BY-4.0；研究描述 7 名清醒参与者，鼻部热敏和阻抗分别记录，标称 1 kHz。

这是热敏测量条件的候选来源，不是睡眠 PSG。说明中的指端血氧仪每 10 秒记录的是脉率，不能据此认定发布了连续 SpO2。没有已核四通道、人工睡眠 apnea/hypopnea 或整夜睡眠时间；不对原研究医疗效用作推断。

本轮官方 API 与页面下载访问返回 403；保留访问问题，停止重复同一路由。尚未看到实际波形格式、采样时钟、长度和标注。7 人是作者报告人数，不是本库新增 7 条可用原始记录；严格准入、监督时长、窗口均为 0，训练集去重未完成。

[访问回执](../../catalog/two_tier/round008/MENDELEY_THERMISTOR7_access_issue.json) · [来源身份](metadata.json)
'''}
    for key,text in texts.items():
        reviews[key]={'entry_kind':'adapted_or_downloaded_dataset' if key=='DC-6058989292ce' else 'reviewed_source','reason_labels':['46 原始/标签对已核；时间支持未定，缺四路和临床事件'] if key=='DC-6058989292ce' else ['来源描述可参考；实际公开下载失败，未计入波形库存'],'latest_review':{'date':'2026-12-06','round':'catalog/two_tier/round008','evidence':['GDANSK_native_audit.json','GDANSK_label_semantics_evidence.json'] if key=='DC-6058989292ce' else ['DRYAD_download_manifest.json' if key.startswith('DC-') else 'MENDELEY_THERMISTOR7_access_issue.json'],'strict_training_nights_added':0,'full_training_dedup_completed':False},'readme_markdown':text}
    dump(CAT/'source_reviews.json',reviews)
    p=CAT/'ADDITIONAL_SOURCES.jsonl';entries=[json.loads(l) for l in p.read_text('utf8').splitlines() if l.strip()]
    if not any(e['dataset_id']=='MENDELEY_THERMISTOR7' for e in entries):
        entries.append({'dataset_id':'MENDELEY_THERMISTOR7','record_id':'MENDELEY-xzjbv2h943-v1','title':'Acupuncture impedance and thermistor respiration — seven participants','source_url':'https://data.mendeley.com/datasets/xzjbv2h943/1','doi':'10.17632/xzjbv2h943.1','license':'CC-BY-4.0','status':'ACCESS_403_METADATA_ONLY','checked_date':'2026-12-06'})
    p.write_text(''.join(json.dumps(e,ensure_ascii=False)+'\n' for e in entries),encoding='utf8')
    w=json.loads((OUT/'WORKLIST.json').read_text('utf8'));w['status']='CHECKPOINT_COMPLETE_CONTINUE_ROUND009'
    for t in w['tasks']:t['status']='NATIVE_AUDIT_COMPLETE_PARTIAL_ONLY' if t['source']=='GDANSK_RESPIRATORY_RHYTHM' else 'ACCESS_FAILED_SWITCH_SOURCE'
    dump(OUT/'WORKLIST.json',w)
    summary={'status':'ONE_ORIGINAL_SOURCE_RECOVERED_TWO_ACCESS_FAILURES_CONTINUE','batch_completion_is_not_stop':True,'new_catalog_source_identities':1,'new_original_sensor_files':46,'paired_label_files':46,'source_reported_people':3,'independent_original_recordings_not_certified':True,'duplicate_embedded_files_not_republished':92,'new_public_original_files':92,'new_strict_training_nights':0,'existing_1475_pool_repairs':0,'model_inference_performed':False,'full_training_dedup_completed':False,'next_round':'round009'}
    dump(OUT/'SUMMARY.json',summary)
    (OUT/'README.md').write_text('''# 第八批：恢复格但斯克原件并保留标签时钟问题

格但斯克官方 CC0 包已下载，全部 CRC 通过；46 组原始/标签文件逐条可读，92 个唯一数据文件进入部分符合目录。此前代码目录的 92 份重复副本不重复上传计数。两份无表头 CSV 保留第一个真实样本。

标签序列均比原波形短。所附处理代码未明确修正平滑后的时间支持，因此原始数据与处理标签分别返回，不把相位/噪声当成临床呼吸暂停标签，不自动做未经验证的时间平移。

Dryad 热敏行为数据和 Mendeley 七人热敏来源本轮实际下载被拒，分别保留来源说明及回执，没有计为已下载原件。未运行 TimeBase；新增严格训练夜、既有 1475 池修复均为 0。

[格但斯克 README](../../../partially_compatible/DC-6058989292ce/README.md) · [逐文件审计](GDANSK_native_audit.json) · [读取验证](READER_VERIFICATION.json) · [本批统计](SUMMARY.json)

此处是检查点，随后继续 MARSH 原始热敏/阻抗波形及新的论文附件线索。
''',encoding='utf8')
    tasks=[{'priority':1,'source':'MARSH','action':'Download official thermistor/impedance/ECG/PPG release; inspect native clocks and breath-mark provenance, recover useful previously excluded data.','status':'DOWNLOADING'}, {'priority':2,'source':'RESPIRATION_PERCEPTUAL_REVERSALS','action':'Inspect Zenodo 17868201 primary metadata and smallest fixed pilots; distinguish native respiratory waveforms from processed behavioral arrays.','status':'QUEUED'}, {'priority':3,'source':'PRIMARY_SOURCE_SEARCH','action':'Continue paper/institutional search for real acquisition faults, paired airflow, or independently scored sleep events; screen before bulk download.','status':'QUEUED'}]
    dump(CAT/'round009/WORKLIST.json',{'status':'RUNNING','batch_completion_is_not_stop':True,'tasks':tasks})
    w=json.loads((CAT/'WORKLIST.json').read_text('utf8'));w.update({'current_round':'round009/WORKLIST.json','latest_completed_round':'round008/SUMMARY.json','latest_checkpoint':'round008/SUMMARY.json','next_batch':[{k:v for k,v in t.items() if k!='status'} for t in tasks]});dump(CAT/'WORKLIST.json',w)
    print('Round008 persisted; continuous queue advanced to round009.')


if __name__=='__main__':main()
