"""Separate raw human excerpts, processed device exports, animal examples and restricted leads."""
import json
from stage_two_tier_payloads import REPO,dump


def main():
    cat=REPO/'dataset/catalog/two_tier';out=cat/'round010';reviews=json.loads((cat/'source_reviews.json').read_text('utf8'))
    content={
    'DC-f6e10cc88fb3':('adapted_or_downloaded_dataset','15 条人体原生鼻部呼吸/ECG 已核；另含 1 个动物示例，缺模型四路及睡眠事件','RSA_TOOLBOX_native_audit.json','''# Respiratory Sinus Arrhythmia toolbox — human and animal examples

**部分符合：15 个健康成人的原生鼻部呼吸/ECG 片段已全部下载核查；动物示例单列。没有四通道或人工睡眠呼吸事件。**

[Zenodo 官方发布](https://zenodo.org/records/8019849) · [论文](https://www.eneuro.org/content/10/10/ENEURO.0197-23.2023) · DOI 10.5281/zenodo.8019849。Valentin Ghibaudo 等，CRNL/CNRS；CC-BY-4.0。

| 项目 | 实测与来源说明 |
|---|---|
| 人体采集 | 15 名健康成人静坐放松；Sensortechnics 鼻部传感器和 ECG 接同一 actiCHamp Plus，来源标称 1000 Hz |
| 人体原件 | human.zip 中 S00–S14，15 个无表头 TSV，每个 300000 行、两列；第 1 列 ECG，第 2 列呼吸，名义时长均 300 秒 |
| 数据处理 | 作者从更长的 Brain Products 记录摘取这两个原生通道，说明未预处理；原有 EEG 和完整会话未包含 |
| 时间轴 | TXT 没有逐点时间戳；读取器按作者 1000 Hz 给名义相对轴，不宣称测到了设备时钟抖动或绝对开始时间 |
| 动物示例 | rat.zip 的 R00 为 1 只大鼠、30 秒、15000 点；ECG 发布率 500 Hz，呼吸硬件原为 200 Hz，作者线性插值至 500 Hz，单独标明 |
| 标签与缺项 | 没有临床 apnea/hypopnea、睡眠分期、SpO2 或分别实测的胸带/腹带；不能从未给标签推断整段呼吸阴性 |

两个 ZIP 和 README 均通过发布者 MD5；所有成员 CRC、数值与精确重复检查完成。全部值有限，完整两列数组没有精确重复组。动物、人、同一片段的两个通道不混计独立睡眠记录；与完整训练集的裁剪、时移和人员去重未完成。

新增人体原生短片段 15、动物示例 1；新增睡眠夜、严格准入及临床事件监督窗口均为 0。可用于原生鼻部呼吸/心肺方法核查，没有运行 TimeBase。

## 文件与读取

官方 human.zip、rat.zip 和 README 在 data/，直接从原压缩成员读取，避免再存展开副本。[PAYLOADS.json](PAYLOADS.json)。

```python
from dataset.scripts.rsa_toolbox_native_reader import read_rsa_toolbox
r = read_rsa_toolbox('dataset/partially_compatible/DC-f6e10cc88fb3/data/human.zip', 'S00')
# ECG、RESP、relative_nominal_seconds；没有实际采集时间戳和临床事件真值。
```

[逐记录审计](../../catalog/two_tier/round010/RSA_TOOLBOX_native_audit.json) · [读取验证](../../catalog/two_tier/round010/RSA_TOOLBOX_reader_checks.json) · [来源身份](metadata.json)
'''),
    'DC-6de02f22ce1c':('adapted_or_downloaded_dataset','3 个固定人/曲目导出、33 个 CSV 已核；500 Hz 为作者重采样，PPG 缺失不等于硬件故障真值','SONATA_native_audit.json','''# SONATA — paired medical and wearable device exports

**部分符合：固定抽取 3 个参与者/曲目、33 个配对信号 CSV 和 1 个参与者表；均为作者处理后的导出，不能直接用于当前 TimeBase 事件监督。**

[Zenodo 原始发布](https://zenodo.org/records/22641079)，DOI 10.5281/zenodo.22641079，v1.0，CC-BY-4.0。Alexia Suárez-Pérez、Pedro Álvarez、Raquel Bailón，Universidad de Zaragoza 等机构。

| 项目 | 采集与核查 |
|---|---|
| 全库背景 | 50 名健康成人、8 段情绪音乐任务；压缩目录实际有 400 个呼吸文件，不能说全库已经下载 |
| 固定抽样 | 按原 ID 数值和曲目排序，取首/中/末呼吸文件，再取同段全部设备；实际为 1/Song1、27/Song1、51/Song8，ID 不强行重编号 |
| 本次模态 | 每段 11 文件，含胸带呼吸、ECG、不同部位 PPG、EDA 和温度；Medicom、Empatica、Maxim、Polar 配对 |
| 呼吸传感器 | Medicom MTD ENCEPHALAN-EEGR-19/26 胸带，硬件 250 Hz；没有气流、SpO2、独立腹带 |
| 采样差异 | 原硬件 Medicom 250、Empatica 64、Maxim 256、Polar 55 Hz；作者统一 PCHIP 插值为 500 Hz，不能称为原生 500 Hz |
| 实际数组 | 33 个 CSV 均 60000 行、时间/数值两列，时间 0–119.998 秒；每段 11 路的发布时刻完全相同，时差约 0.002 秒 |
| 缺失 | 5 个 PPG 导出含非有限值，比例约 7.358%–20.833%；保留 NaN，不填零，不混成阴性事件 |

官方说明 PPG 已滤波并按作者算法剔除伪迹；这些导出适合研究处理后设备差异及缺失输入，不能据此认定原始设备真实掉线/削顶。发布时轴相同也不证明原始硬件零漂移。只有算法处理后的数值，没有人工睡眠呼吸事件或原始硬件波形。

## 获取、去重与计数

没有下载整个 2.37 GB ZIP。HTTP Range 支持完整成员获取，但站点不提供 ETag；本次以固定 Zenodo 版本、前后文件 ID/体积/官方 checksum 不变和全部所选成员 CRC 为依据，并保存逐文件 SHA256。**整包 MD5 未验证。** 初次工具将“缺 ETag”报成 entity changed，后续诊断已澄清，未观察到实际文件变化。

同一人/曲目的 11 个模态只算一组处理后导出。精确数值重复结果见审计；原生独立硬件记录新增、严格训练夜和临床监督窗口均为 0，完整训练集去重未完成。参与者工作簿仅完成容器 CRC，本轮没有把其每个临床字段宣称为已核。未运行 TimeBase。

## 文件与读取

所选完整文件在 data/，保留作者层级，Git LFS 保存内容。[清单与哈希](PAYLOADS.json)。

```python
from dataset.scripts.sonata_native_reader import read_sonata_csv
r = read_sonata_csv('dataset/partially_compatible/DC-6de02f22ce1c/data/1/Song1/Medicom/RESP_medicom_1_S1.csv')
# hardware_sampling_hz = 250；published_resampled_hz = 500。
# published_time_seconds 和缺失值原样返回。
```

[固定抽样](../../catalog/two_tier/round010/SONATA_pilot_selection.json) · [逐文件/配对审计](../../catalog/two_tier/round010/SONATA_native_audit.json) · [官方方法快照](../../catalog/two_tier/round010/SONATA_primary_page.html) · [来源身份](metadata.json)
'''),
    'NEURAL_BREATHING':('reviewed_source','公开发布为处理后相干结果和脑图；原始颅内数据要求联系作者及数据协议','NEURAL_BREATHING_review.json','''# NeuralBreathing — declared results and restricted original data

**部分符合、元数据及获取条件已核；本库没有下载原始呼吸/颅内波形。**

[作者代码与数据说明](https://github.com/rakib05/NeuralBreathing) · [Zenodo 19502572](https://zenodo.org/records/19502572) · [论文](https://doi.org/10.1038/s41467-026-73828-0)。Mowla、Rhone、Kumar 等，研究清醒、睡眠及机械通气下的神经与呼吸同步。

GitHub README 明确原始颅内数据需联系通讯作者并签数据共享协议；公开 Zenodo 包为 saved_results.zip（约 57 MB）和 MNI_map.zip（约 262 MB），来源声明是处理后相干结果/源数据。代码及该记录列 MIT 许可，不据此推断受限原始波形可直接再分发。

本轮核对公开文件清单、README 和数据角色后保留线索，没有把结果图、脑图或源码视为可训练 PSG，没有下载无原始信号依据的大包。实际四通道、原始时间轴、人工睡眠事件和独立原始记录数均未核验；原始下载、监督窗口、严格准入均为 0。后续只在出现新的公开原始信号发布时重新打开获取任务，不重复尝试受限原件。

[官方文件清单快照](../../catalog/two_tier/round010/NEURAL_BREATHING_primary.json) · [作者 README 核验](../../catalog/two_tier/round010/NEURAL_BREATHING_review.json) · [来源身份](metadata.json)
''')}
    for key,(kind,reason,evidence,txt) in content.items():
        reviews[key]={'entry_kind':kind,'reason_labels':[reason],'latest_review':{'date':'2026-12-06','round':'catalog/two_tier/round010','evidence':[evidence],'strict_training_nights_added':0,'full_training_dedup_completed':False},'readme_markdown':txt}
    dump(cat/'source_reviews.json',reviews)
    p=cat/'ADDITIONAL_SOURCES.jsonl';rows=[json.loads(l) for l in p.read_text('utf8').splitlines() if l]
    if not any(r['dataset_id']=='NEURAL_BREATHING' for r in rows):rows.append({'dataset_id':'NEURAL_BREATHING','record_id':'ZENODO-19502572','title':'NeuralBreathing: processed coherence results and restricted original recordings','source_url':'https://zenodo.org/records/19502572','doi':'10.1038/s41467-026-73828-0','status':'PROCESSED_RESULTS_PUBLIC_RAW_ACCESS_AGREEMENT_REQUIRED','license':'MIT_FOR_DECLARED_PUBLIC_MATERIAL_ONLY','checked_date':'2026-12-06'})
    p.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf8')
    dump(out/'SUMMARY.json',{'status':'HUMAN_NATIVE_EXCERPTS_AND_PAIRED_PROCESSED_DEVICES_CONTINUE','batch_completion_is_not_stop':True,'new_catalog_source_identities':1,'human_native_excerpts_added':15,'animal_example_excerpts_added':1,'processed_only_participant_song_exports':3,'paired_device_CSV_files':33,'public_original_or_author_export_files_added':37,'new_strict_training_nights':0,'existing_1475_pool_repairs':0,'model_inference_performed':False,'full_training_dedup_completed':False,'next_round':'round011'})
    (out/'README.md').write_text('''# 第十批：人体鼻部原件与多设备处理数据

| 来源 | 实际取得与核查 | 可用范围和限制 |
|---|---|---|
| [RSA toolbox](../../../partially_compatible/DC-f6e10cc88fb3/README.md) | 15 人各 5 分钟的鼻部呼吸/ECG 原生摘段；动物示例单列 | 无睡眠事件、SpO2/双带；名义轴不等于实际逐点时钟 |
| [SONATA](../../../partially_compatible/DC-6de02f22ce1c/README.md) | 3 个固定人/曲目，33 配对设备 CSV + 参与者表 | 作者统一重采样和处理；5 个 PPG 有 NaN，保留但不认定真实硬件故障 |
| [NeuralBreathing](../../../partially_compatible/NEURAL_BREATHING/README.md) | 公开结果包和作者访问说明已核，没有下载原始波形 | 原始数据要求联系作者和共享协议，结果包不算 PSG |

新增严格训练夜、旧 1475 池修复和模型实验均为 0；原生短片段、动物、处理后视图和元数据线索分别统计。每源独立 README、清单和适用读取代码已更新。第九批公开热敏实际文件回读通过。

[本批统计](SUMMARY.json) · [人体逐条审计](RSA_TOOLBOX_native_audit.json) · [多设备逐条审计](SONATA_native_audit.json)。此批完成后继续 Fantasia 原生长呼吸片段和论文附件来源核查。
''',encoding='utf8')
    w=json.loads((out/'WORKLIST.json').read_text('utf8'));w['status']='CHECKPOINT_COMPLETE_CONTINUE_ROUND011'
    for t in w['tasks']:t['status']='REVIEW_COMPLETE_METADATA_ONLY' if t['source']=='NEURAL_BREATHING' else 'AUDIT_COMPLETE_PARTIAL_ONLY'
    dump(out/'WORKLIST.json',w)
    tasks=[{'priority':1,'source':'FANTASIA','action':'Verify fixed first/middle/last native long respiration records, age groups, WFDB 16/212 decoding and heartbeat labels; no clinical apnea assumption.','status':'PRIMARY_HEADERS_VERIFIED'},{'priority':2,'source':'VISIBLE_THERMAL_APNEA_STUDY','action':'Trace original paper appendix or repository; distinguish instructed breath holding from clinically scored sleep events; stop if no public raw release.','status':'PRIMARY_PAPER_REVIEWED'},{'priority':3,'source':'PUBLIC_RESPIRATION_SOURCE_SEARCH','action':'Continue institutional/author repositories, prioritize sensor provenance and real missingness; keep processed summaries and native raw acquisitions separate.','status':'QUEUED'}]
    dump(cat/'round011/WORKLIST.json',{'status':'RUNNING','batch_completion_is_not_stop':True,'tasks':tasks})
    w=json.loads((cat/'WORKLIST.json').read_text('utf8'));w.update({'current_round':'round011/WORKLIST.json','latest_completed_round':'round010/SUMMARY.json','latest_checkpoint':'round010/SUMMARY.json','next_batch':[{k:v for k,v in t.items() if k!='status'} for t in tasks]});dump(cat/'WORKLIST.json',w)
    print('Round010 persisted; continuing round011.')


if __name__=='__main__':main()
