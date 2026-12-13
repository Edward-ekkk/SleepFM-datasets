# RRest-MIMIC — impedance pneumography SQI excerpts

## 原件下载

[mimic_imp_sqi_data.mat（100份 ICU 一小时摘录）](<https://zenodo.org/api/records/5211463/files/mimic_imp_sqi_data.mat/content>)

MIMIC-III 衍生的心电、光电容积与阻抗呼吸波形及监护数值。95份具有部分时段的人工逐次呼吸标注，缺鼻气流、独立双带和睡眠暂停/低通气事件。

[作者人工逐次呼吸标注 ZIP](<https://zenodo.org/api/records/5211463/files/2019_annotations.zip/content>) · [发布方原始记录（可能需要浏览器打开）](<https://zenodo.org/records/5211463>) · [项目文件清单或核查记录](<PAYLOADS.json>)

<!-- task-usability-current -->
**用途排查（2026-12-07）：其他模态/监护时序：辅助研究或读取诊断。**

按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：100 条 ICU 一小时片段已核；95 条有逐次呼吸标注，无临床 apnea 标签且缺四路

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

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
