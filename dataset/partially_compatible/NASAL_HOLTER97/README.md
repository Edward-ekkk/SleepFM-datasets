# Nasal Holter97：约 24 小时的双鼻孔压力记录

## 原件下载

[原始全天双鼻孔压力 subj_001/All.mat](<https://raw.githubusercontent.com/TimnaSoroka/identification_paper/123c457b696247e0052fb8bbba3821815270ec6a/subj_001/All.mat>)

作者目录97人，139份全天 MAT 含复测；sleep 文件是原记录中的片段。约24小时连续鼻压，缺血氧、双带和人工呼吸事件。

[发布方说明](<https://github.com/TimnaSoroka/identification_paper>) · [项目文件清单或核查记录](<../../catalog/two_tier/round007/NASAL_HOLTER_download_manifest.json>)

<!-- task-usability-current -->
**用途排查（2026-12-07）：其他模态/监护时序：辅助研究或读取诊断。**

按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：3 人连续双鼻孔压力及睡眠子片段已读；无四通道/事件，名义时钟与平台段机制待核，原件再托管待核

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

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
