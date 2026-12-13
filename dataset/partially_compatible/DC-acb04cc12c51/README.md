# WWBS Metrics — older adults smart-vest recordings

## 原件下载

[背心呼吸和 ECG 原始 RAR](<https://zenodo.org/records/2671608/files/WWBS%20Metrics%20Datasets.rar?download=1>)

原包含 30 个背心数据文件；已有 3 条逐值复核。胸部呼吸 25 Hz、ECG 250 Hz，缺气流、血氧和独立腹带。

[发布方说明](<https://zenodo.org/records/2671608>) · [项目文件清单或核查记录](<PAYLOADS.json>)

<!-- task-usability-current -->
**用途排查（2026-12-07）：其他模态/监护时序：辅助研究或读取诊断。**

按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：30 个背心原始文件已取得，3 条完整数值抽样已核；无气流/血氧/独立腹带及临床事件

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

**部分符合：完整原始 RAR 已下载，30 个 CSV 在包内保留；固定 3 条已完整读取核查，不能把其余 27 条写成验证通过。**

[Zenodo 官方发布](https://zenodo.org/records/2671608)，Roberto Orselli / SMARTEX 等，CC-BY-4.0。老年人日常活动的智能背心采集，不是鼻气流 PSG。

| 项目 | 核查结果 |
|---|---|
| 原件 | 1,086,722,597 字节 RAR，官方 MD5 通过；包含 30 个 CSV，解压总量约 20.05 GB，本库按成员流式读取 |
| 固定抽样 | 按文件名排序首/中/末：1084.csv、2082.csv、2584.csv；三个成员均完整读完，解压字节数及 SHA256 留存 |
| 文件格式 | UTF-16、制表符分隔；首行是设备与日期，次行 60 列即 30 路时间/数值对 |
| 实测呼吸 | RespPiezo 25 Hz；首末点跨度 9217.28、10302.04、20039.96 秒，均有限值、时间递增 |
| ECG / 时钟 | 官方 ECG 250 Hz、呼吸 25 Hz；原始时戳步长分别 4 和 40，据此按毫秒解释，保留原始 ticks |
| 不同频率 | 通道按各自序号并排列出；尾部空格是较短通道的填充，不是同一时刻掉线，不能按表格行同步 |
| 呼吸率 BR | 实际每 15 秒更新，和描述中的 5 秒不同；三条分别有 491/542、6/603、582/1336 个零，不能当人工呼吸事件 |
| 信号质量 | RespQuality 与 Markers 三条均为空；1084 呼吸有约 197.16 秒连续相同值，不据此断言为已确认硬件削顶 |

胸部传感器在作者描述中同时出现 piezoresistive / piezoelectric 措辞，具体技术未独立认证。该通道不是鼻压或热敏气流；缺少 SpO2、独立腹部呼吸带和人工 apnea/hypopnea，不能直接输入当前 TimeBase 或计算受验证的整夜 AHI。

三条完整呼吸时间/数值数组没有精确重复；跨来源、人员和完整训练集去重尚未完成。30 个文件不是已确认的 30 人或 30 夜。新增严格准入夜、临床监督窗口、旧 1475 池修复、新模型实验均为 0。

## 文件与读取

原始压缩包保留在 data/，通过 Git LFS 分发。[文件与哈希](PAYLOADS.json)。读取器需要 Python、NumPy 和支持 RAR 的 tar；不展开全部 20 GB。

```python
from dataset.scripts.wwbs_native_reader import read_wwbs_channels
r = read_wwbs_channels(
    'dataset/partially_compatible/DC-acb04cc12c51/data/WWBS Metrics Datasets.rar',
    '1084.csv', channels=('RespPiezo', 'BR'))
# 各通道使用各自时间向量；不自动插值或生成临床标签。
```

[读取器](../../scripts/wwbs_native_reader.py) · [逐条核查](../../catalog/two_tier/round012/WWBS_native_audit.json) · [官方元数据](../../catalog/two_tier/round011/WWBS_primary.json) · [来源身份](metadata.json)
