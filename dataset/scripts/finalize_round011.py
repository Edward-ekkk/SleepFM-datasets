"""Persist native-record audits, partial eligibility and the next continuous work queue."""
import json
from stage_two_tier_payloads import REPO,dump


def main():
    cat=REPO/'dataset/catalog/two_tier';out=cat/'round011'
    reviews=json.loads((cat/'source_reviews.json').read_text('utf8'))
    content={
    'github:1358907762':('adapted_or_downloaded_dataset','原生 RESP/ECG 长静息记录已抽样核验；心搏标签不是呼吸事件','FANTASIA_native_audit.json','''# Fantasia — native resting respiration and ECG

**部分符合：已下载并独立核验 3 条约两小时的原生记录；没有模型四通道和人工睡眠呼吸事件。**

[PhysioNet 官方版本](https://physionet.org/content/fantasia/1.0.0/) · DOI 10.13026/C2RG61 · ODC Attribution 1.0。Iyengar、Peng、Morin、Goldberger、Lipsitz 等。原有 GitHub 镜像与官方发布属于同一来源，不重复计数。

| 项目 | 核查结果 |
|---|---|
| 来源采集 | 全库 40 名健康受试者，年轻和老年各 20 名；仰卧、清醒观看电影，约两小时 |
| 固定抽样 | 官方记录排序首/中/末：f1o01、f2o01、f2y10；本库不是全量 40 条 |
| 实际信号 | 250 Hz RESP、ECG；后两条另有未校准 BP。RESP 传感器细分类和物理单位未由原头文件证实 |
| 时长 | 分别 7251.612、7011.232、7175.488 秒（样本数/250）；相对名义时轴，不宣称设备时钟抖动已测 |
| 文件与编码 | 9 个原始 hea/dat/ecg 文件；涵盖 WFDB 16 与 212，两种编码均通过完整校验和、首样本和独立 WFDB 首/中/末解码比较 |
| 标签 | 心搏标记在记录范围内且递增；不是 apnea/hypopnea 或睡眠分期 |

三条完整波形没有精确重复；未完成与完整训练集的人员、裁剪或时移去重。缺少连续 SpO2 和分别实测胸带、腹带，不能直接输入当前 TimeBase。严格准入夜及临床监督窗口新增均为 0，没有运行模型。

## 文件和读取

原件在 data/；[文件哈希](PAYLOADS.json)。

```python
from dataset.scripts.fantasia_native_reader import read_fantasia_native
r = read_fantasia_native('dataset/partially_compatible/github_1358907762/data/f1o01')
# 返回原生信号、通道名称和校验结果；没有临床事件标签。
```

[读取器](../../scripts/fantasia_native_reader.py) · [逐记录验证](../../catalog/two_tier/round011/FANTASIA_native_audit.json) · [来源身份](metadata.json)
'''),
    'RREST_MIMIC_SQI':('adapted_or_downloaded_dataset','100 条 ICU 一小时片段已核；95 条有逐次呼吸标注，无临床 apnea 标签且缺四路','RREST_native_audit.json','''# RRest-MIMIC — impedance pneumography SQI excerpts

**部分符合：100 条一小时 ICU 原生波形摘录已全部下载核查；有逐次呼吸标注，不能直接用于当前 TimeBase 睡眠事件监督。**

[作者发布 5211463](https://zenodo.org/records/5211463) · [较早版本 3973770](https://zenodo.org/records/3973770) · [论文](https://doi.org/10.1016/j.bspc.2020.102339)。Peter H. Charlton 等，从 Beth Israel Deaconess Medical Center 的 MIMIC-III matched waveform 提取。两版本核心 MAT 和标注包字节相同，仅作为一个来源；最初误命中的 3937770 是无关论文，未录入为呼吸数据。

| 项目 | 实测结果 |
|---|---|
| 原生波形 | 每条 ECG II、PPG、阻抗呼吸 ImP；125 Hz，每路 450001 点，首末点跨度 3600 秒，保留末端样本 |
| 数值监护 | 作者提供 HR、PR、RR、SpO2 及原时间向量；缺失不补零。RR 是监护仪估计，不能当人工呼吸事件 |
| 人工标注 | 95 条有人工逐次呼吸；共 518 个 32 秒区间、按记录合计 16576 秒标注支持；不是整段一小时都有人工监督 |
| 独立读取复核 | 从原始 95 份人工标注重新按作者规则转换：一基样本 = round(秒×125+1)，全部样本位置、区间和 RR 重建一致 |
| 血氧问题 | 8、11、35、57、71、77、98 完全无有效 SpO2；其中 35、57、71、77、98 的 SpO2 值为空、时间向量却非空且为 NaN，读取器明确标记时轴无效 |
| 与模型差距 | ImP 不是鼻气流，也不是独立胸/腹两路；没有睡眠分期、临床 apnea/hypopnea 标签，且只有一小时 |

100 个原始来源 ID 和波形 URL 不重复，完整三路数组没有精确重复。它们仍属于 MIMIC-III 衍生摘录；与 BIDMC 等 MIMIC 衍生源以及完整训练集的跨版本、片段和人员去重尚未完成，不能当作一个全新独立队列。

每条时长、缺失比例、人工区间数和完整去重结果见审计。人工呼吸支持区间不能换算为 TimeBase 临床事件窗口；新增严格准入夜和事件监督窗口为 0，没有运行模型。

## 许可、文件与读取

7 个作者原件在 data/，全部通过官方 MD5 和本地 SHA256，包括 MAT、标注 ZIP、README、LICENSE 及源脚本。保留作者的 MIMIC 派生声明；数据遵循随附 [LICENSE](data/LICENSE) 引用的 [PhysioNet 旧版数据再分发条款](https://archive.physionet.org/copying.shtml#data)，脚本各自保留 GPL 声明。本库没有修改原始字节，也没有执行作者下载/分析脚本。

```python
from dataset.scripts.rrest_mimic_native_reader import load_rrest_mimic, read_rrest_mimic_record
data = load_rrest_mimic('dataset/partially_compatible/RREST_MIMIC_SQI/data/mimic_imp_sqi_data.mat')
r = read_rrest_mimic_record(data, 1)  # 作者的 1 基记录序号；MAT 只需加载一次
# r['numeric_clock_validity'] 标记数值通道的时间向量是否有效。
```

[逐记录审计](../../catalog/two_tier/round011/RREST_native_audit.json) · [文件与哈希](PAYLOADS.json) · [来源身份](metadata.json)
'''),
    'VITASTRESS':('adapted_or_downloaded_dataset','3 人可穿戴抽样已核，实测时间缺口；无原生气流及胸腹双带、无呼吸事件','VITASTRESS_native_audit.json','''# VitaStress — wearable stress experiment pilot

**部分符合：已取得 3 名参与者的 15 个原始 CSV 导出，并核对时轴与任务标签；不具备当前模型的四通道和人工呼吸事件。**

[Zenodo v1.1](https://zenodo.org/records/22206150) · [作者 GitHub v1.1](https://github.com/paulvincenz/VitaStress/tree/v1.1)。Schreiber、Cinar、Mackert、Burbach、Maleshkova，Helmut Schmidt University 等；全库说明为 21 人的实验室压力任务。固定提交 d3d308cffe4bfe95a17a406cfdf90ac54e6cab5b 与 v1.1 标签一致，不把 GitHub 与 Zenodo 算两个队列。

| 项目 | 实测结果 |
|---|---|
| 抽样 | 21 个原 UUID 排序首/中/末，取 0a73…、87bf…、f951…；每人 bioz、activity、emography、rr_interval、annotation 各一份 |
| 采集条件 | Corsano 腕部设备；基线、身体活动、认知任务、公开演讲等阶段。没有夜间 PSG |
| bioz 时间轴 | 正常步长 40 ms（25 Hz），三条跨度约 90、84.25、90 分钟；分别 10、6、10 个超过 60 ms 的间隔，最大 10.04、16.04、13.04 秒 |
| 信号语义 | bioz 字段为 metric_id=0x3d 的原值，不能仅凭名称认定为呼吸波形；rr_interval 是心搏间期 |
| 呼吸/血氧字段 | activity 每人 180 行，包含设备计算 respiration_rate、spo2 和质量字段；大量 0/缺失，不能视为连续原生气流，也不据此诊断暂停 |
| 标签 | 53、51、65 个时间标记是任务和备注；前两人各有 1 个标记超出 bioz 时段。没有临床呼吸事件或睡眠分期 |

三个 bioz 全数组没有精确重复，时间均单调；保留实际缺口、空字段、原阶段名称和来源日期。发布日期值落在 2035 年，本库不假设它是真实采集日，也不擅自平移日历或校准设备。时间缺口可以研究数据不连续，不能直接称为已确认的硬件掉线。

新增已取得参与者抽样为 3，严格训练夜、临床事件监督窗口均为 0；完整训练集去重未完成。没有运行 TimeBase。

## 许可和读取

Zenodo 元数据标 CC-BY-4.0，但相同版本作者 README 写 **CC-BY-NC-4.0**。本库保留作者非商业限制及完整说明，不把它改写为无限制许可。[作者说明](data/AUTHOR_README.md)。原始 15 个 CSV 均验证 Git blob 哈希及 SHA256；data/ 保留原 UUID 层级。

```python
from dataset.scripts.vitastress_native_reader import read_vitastress_csv
# r = read_vitastress_csv('...原始 CSV 路径...')
# 返回原始行和精确微秒时间；不插值，不自动生成睡眠或呼吸标签。
```

[逐文件时钟和数值核查](../../catalog/two_tier/round011/VITASTRESS_native_audit.json) · [原件清单](PAYLOADS.json) · [来源身份](metadata.json)
'''),
    'DC-acb04cc12c51':('reviewed_source','已确认公开老年人智能背心原始数据来源；大包原件尚未下载','WWBS_primary.json','''# WWBS Metrics — older adults smart-vest recordings

**部分符合，来源与下载条件已核；原始数据尚未取得，不能标成已验证实验数据。**

[官方 Zenodo](https://zenodo.org/records/2671608)，DOI 10.5281/zenodo.2671608，CC-BY-4.0，SMARTEX 的 Roberto Orselli 及合作机构。此前的“可能非数据集”搜索判断已纠正。

作者描述为老年人日常活动时穿戴 SMARTEX 智能背心：ECG 250 Hz、胸部 RespPiezo 25 Hz、运动和姿态传感器；每路是时间戳/数值对，另有呼吸率和设备质量指标。描述同时使用 piezoresistive 和 piezoelectric 措辞，尚未靠实际文件/设备说明进一步确认，不能据此写成鼻压或热敏气流。

公开 RAR 为 1086722597 字节，下载无需申请。因当前本地存储有限，先保留固定发布元数据，后续按容量再取得并验证；未确认实际记录数、时间连续性、数值质量或跨来源重复。设备质量值不是人工睡眠事件。原件下载数、严格训练夜和临床监督窗口均为 0。

[发布清单快照](../../catalog/two_tier/round011/WWBS_primary.json) · [来源身份](metadata.json)
'''),
    'VISIBLE_THERMAL_APNEA_STUDY':('reviewed_source','论文为实验室自主屏气；尚未找到公开原始波形发布','VISIBLE_THERMAL_APNEA_review.json','''# Visible-thermal apnea imaging study

**部分符合、论文线索保留；尚未找到可公开下载的原始数据，实际下载记录为 0。**

[原论文](https://link.springer.com/article/10.1007/s11760-025-03959-2)，Maurya、Zwiggelaar、Chawla、Mahapatra，2025；[机构全文](https://pure.port.ac.uk/ws/portalfiles/portal/101684372/Contactless_apnea_event_detection_using_visible-thermal_imaging.pdf)。

使用 FLIR E60 热像、Logitech C922 可见光相机和 Go Direct 呼吸带，健康志愿者完成正常呼吸、动作/说话和自主屏气。论文中的 apnea 是实验条件下的呼吸停止，不能当作经过整夜 PSG 确认的临床睡眠暂停；热成像也不等于接触式热敏通道。

核对正文链接和作者/标题定向检索后，尚未定位独立原始数据发布。论文报告的 168、58 个采集片段不能计作已下载记录或独立人数。保留来源和未满足条件，只有发现明确的新发布证据才重新开启下载核查；不能据此断言数据永远不公开。

没有模型四通道、原始时轴或训练集去重的实际验证，也未运行模型。

[来源核查](../../catalog/two_tier/round011/VISIBLE_THERMAL_APNEA_review.json) · [来源身份](metadata.json)
''')}
    for key,(kind,reason,evidence,txt) in content.items():
        reviews[key]={'entry_kind':kind,'reason_labels':[reason],'latest_review':{'date':'2026-12-06','round':'catalog/two_tier/round011','evidence':[evidence],'strict_training_nights_added':0,'full_training_dedup_completed':False},'readme_markdown':txt}
    dump(cat/'source_reviews.json',reviews)
    p=cat/'ADDITIONAL_SOURCES.jsonl';rows=[json.loads(x) for x in p.read_text('utf8').splitlines() if x]
    for rid,title,url,license in [('RREST_MIMIC_SQI','RRest-MIMIC impedance pneumography SQI excerpts','https://zenodo.org/records/5211463','LEGACY_PHYSIONET_DATA_TERMS;SOURCE_SCRIPTS_GPL'),('VITASTRESS','VitaStress wearable stress experiment','https://zenodo.org/records/22206150','AUTHOR_CC-BY-NC-4.0;ZENODO_METADATA_CC-BY-4.0_CONFLICT_RETAIN_NC'),('VISIBLE_THERMAL_APNEA_STUDY','Visible-thermal imaging instructed apnea study','https://link.springer.com/article/10.1007/s11760-025-03959-2','RAW_RELEASE_NOT_IDENTIFIED')]:
        if not any(x['dataset_id']==rid for x in rows):rows.append({'dataset_id':rid,'record_id':rid,'title':title,'source_url':url,'license':license,'status':'PARTIAL_NATIVE_AUDIT' if rid!='VISIBLE_THERMAL_APNEA_STUDY' else 'PAPER_ONLY_NO_PUBLIC_RAW_RELEASE_IDENTIFIED','checked_date':'2026-12-06'})
    p.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf8')
    dump(out/'SUMMARY.json',{'status':'NATIVE_EXCERPTS_AND_WEARABLE_PILOTS_AUDITED_CONTINUE','batch_completion_is_not_stop':True,'new_catalog_source_identities':3,'resting_Fantasia_native_records_acquired':3,'MIMIC_derived_ICU_hour_excerpts_acquired':100,'MIMIC_excerpts_not_independent_new_cohort':True,'VitaStress_participant_pilots_acquired':3,'public_original_or_author_notice_files_staged':32,'strict_training_nights_added':0,'existing_1475_repaired':0,'full_training_dedup_completed':False,'new_TimeBase_evaluations':0,'storage_duplicate_cache_bytes_reclaimed':1119740599,'raw_files_removed':0})
    dump(out/'WORKLIST.json',{'status':'CHECKPOINT_COMPLETE_CONTINUE_ROUND012','batch_completion_is_not_stop':True,'tasks':[{'source':key,'status':'METADATA_ONLY_RAW_NOT_ACQUIRED' if kind=='reviewed_source' else 'NATIVE_AUDIT_COMPLETE_PARTIAL_ONLY'} for key,(kind,*_) in content.items()]})
    tasks=[{'priority':1,'source':'EMOWEAR','action':'Audit fixed native BH3/E4 pilot clocks, respiratory chest belt and event-marker meaning; avoid duplicate synchronized formats.','status':'PILOT_MEMBERS_DOWNLOADED'},{'priority':2,'source':'RESPIRATOR_TRAINING','action':'Inspect small author tables and provenance; keep synthetic/control rows separate from physiological originals.','status':'FILES_DOWNLOADED'},{'priority':3,'source':'WWBS_METRICS','action':'Obtain raw smart-vest archive when local headroom allows, retain capacity and hash guards.','status':'AWAITING_STORAGE_HEADROOM'},{'priority':4,'source':'PUBLIC_RESPIRATION_SEARCH','action':'Continue paper supplements and institutional repositories; prioritize measured respiration and clear source clocks; retain restricted or partial leads with explicit status.','status':'QUEUED'}]
    dump(cat/'round012/WORKLIST.json',{'status':'RUNNING','batch_completion_is_not_stop':True,'tasks':tasks})
    w=json.loads((cat/'WORKLIST.json').read_text('utf8'));w.update({'current_round':'round012/WORKLIST.json','latest_completed_round':'round011/SUMMARY.json','latest_checkpoint':'round011/SUMMARY.json','next_batch':[{k:v for k,v in t.items() if k!='status'} for t in tasks]});dump(cat/'WORKLIST.json',w)
    print('Round011 checkpoint persisted; round012 continues.')


if __name__=='__main__':main()
