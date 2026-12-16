# Bitbrain Open Access Sleep (BOAS)

## [第 117 批核对](../../catalog/two_tier/round117/README.md)

[作者主分支说明](https://github.com/OpenNeuroDatasets/ds005555/blob/main/README)、[参与者表](https://github.com/OpenNeuroDatasets/ds005555/blob/main/participants.tsv)和[通道表](https://github.com/OpenNeuroDatasets/ds005555/blob/main/channels.tsv)对应 128 夜、100 人。按通道组筛出 49 夜、31 人，逐份读 EDF 文件头。热敏、胸带、腹带与血氧四路定标范围均非零的有 47 夜、30 人。其中鼻压和热敏均有的 19 夜、12 人与此前已核双气流记录完全重合。另 28 夜只有热敏气流，尚未核实信号有效时长。sub-23 和 sub-127 的血氧定标上下限均为 0。人工分期和断开标记可用于采集条件研究，未确认人工呼吸事件起止。[49 份原件及文件头结果](../../catalog/two_tier/round117/boas.json) · [复核代码](../../catalog/two_tier/round117/boas_headers.py) 本批未新增严格准入记录。

## 原件下载

[sub-103 原始整夜 PSG（EDF）](<https://s3.amazonaws.com/openneuro.org/ds005555/sub-103/eeg/sub-103_task-Sleep_acq-psg_eeg.edf>)

20 夜原生 PSG、19 夜有双气流。另有分期和部分断开标记。项目未找到相配的人工呼吸事件起止。

[sub-103 导联字典](<https://s3.amazonaws.com/openneuro.org/ds005555/sub-103/eeg/sub-103_task-Sleep_acq-psg_channels.tsv>) · [发布方说明](<https://openneuro.org/datasets/ds005555>) · [项目文件清单或核查记录](<PAYLOADS.json>)

<!-- public-historical-migration -->
补归档已匿名逐件回读，共 192 条原始文件路径、113 份不同内容。其中包括相对时间的睡眠分期与通道说明表。[逐件直接下载及校验值](../../catalog/cloud_archive/20261210/chat_files.md#src-boas)
<!-- /public-historical-migration -->

<!-- task-usability-current -->
**用途排查（2026-12-07）：原生四通道已核：尚未完成当前模型适配。**

20夜原生PSG，19夜双气流；配对气流/分期研究，读取器未实现当前TimeBase窗口，缺人工呼吸事件。

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

**部分符合：已下载 20 个完整 PSG 夜，19 夜可读取鼻压/热敏两种四通道输入；没有人工呼吸事件真值，事件监督和 AHI ACC 尚不可评。**

[OpenNeuro ds005555](https://openneuro.org/datasets/ds005555) · [作者说明](https://github.com/OpenNeuroDatasets/ds005555/blob/main/README) · CC0，无需申请。作者元数据 DOI：10.18112/openneuro.ds005555.v1.1.3，下载体以 SHA256/MD5 固定。

作者使用 Micromed Brain Quick Plus Evolution PSG 与 Bitbrain EEG 头带同步采集；全库 128 个采集夜来自 100 人。本目录实际持有 20 夜、13 个作者 pid，其中双气流的 19 夜来自 12 人。多夜来自同一个人的情况必须按 pid 分组；鼻压、热敏和同步头带不增加独立夜数。

| 记录 | 作者 pid | 原始小时 | 人工标记断开秒数 | 尾部未分期秒数 |
|---|---|---:|---:|---:|
| sub-23 | 15 | 9.333 | 0 | 28 |
| sub-103 | 71 | 7.151 | 0 | 3 |
| sub-104 | 72 | 6.992 | 0 | 0 |
| sub-105 | 73 | 8.110 | 240 | 6 |
| sub-106 | 74 | 7.322 | 0 | 19 |
| sub-107 | 75 | 7.938 | 0 | 17 |
| sub-108 | 76 | 8.342 | 180 | 3 |
| sub-110 | 96 | 7.947 | 0 | 19 |
| sub-111 | 96 | 8.013 | 0 | 18 |
| sub-112 | 97 | 7.662 | 0 | 14 |
| sub-113 | 97 | 7.810 | 0 | 7 |
| sub-114 | 97 | 7.781 | 0 | 23 |
| sub-115 | 98 | 7.152 | 180 | 8 |
| sub-116 | 98 | 7.279 | 270 | 14 |
| sub-117 | 98 | 6.611 | 0 | 9 |
| sub-118 | 99 | 7.451 | 270 | 5 |
| sub-119 | 99 | 7.489 | 0 | 21 |
| sub-120 | 99 | 6.575 | 0 | 1 |
| sub-121 | 100 | 7.445 | 0 | 11 |
| sub-125 | 104 | 8.148 | 60 | 21 |

## 核查结论

- 模型输入始终是气流、SpO2、胸带、腹带四路。`PSG_CAN` 与 `PSG_THER` 是同一夜的两种气流测量，分别读取；存储频率 256 Hz 不能当成硬件有效带宽。
- 首批 3 夜后，其余 17 个双气流候选逐夜通过头部、完整字节数、全文件 MD5/固定 HTTP ETag、SHA256 校验。有效导联定标与 MNE 首/中/末片段对照通过。表中只报告原始跨度，尚不是训练质控有效时长。
- sub-23 的 SpO2 物理上下限均为 0，原数字恒定；保留原件但拒绝作为有效四路输入。其余 19 夜具有有效标定，仍须后续按模型窗口做质量检查。
- `stage_hum` 为人工共识分期；`stage_ai` 是模型输出。人工代码 8 表示 PSG 断开，保持该条件，不能改成清醒或呼吸阴性。未分期尾部保持 unknown。
- 人工分期不是 apnea/hypopnea 起止真值，因此事件监督时长、窗口、严格训练新增均为 0。没有在本批运行 TimeBase 或产生新的模型性能。
- 20 夜内没有完整 EDF 字节重复；逐通道哈希和同人多夜分组见去重审计。未完成完整训练集、时移、裁剪重叠去重，不能写成“与训练集无重复”。数字端点占比也不直接证明硬件削顶。

## 文件与读取

所有取得的原始 EDF 和配套文件就在 `data/`，Git LFS 保存实际内容；[逐文件清单与哈希](PAYLOADS.json)。

```python
from dataset.scripts.partial_signal_readers import load_boa_native
r = load_boa_native('dataset/partially_compatible/BOAS/data', 'sub-103', airflow='PSG_CAN')
# 改用 PSG_THER 读取同夜热敏；sub-23 因无有效血氧而拒绝四路读取。
```

读取器保留原生波形和分期，尚不执行 TimeBase 的重采样、监督窗口或 AHI 计算。当前用途是配对气流波形、分期和人工断开条件研究。

[新增 17 夜逐夜结果](../../catalog/two_tier/round002/BOAS_expansion.json) · [20 夜去重与人员分组](../../catalog/two_tier/round002/BOAS_selected20_dedup.json) · [首批原件核验](../../catalog/two_tier/round001/BOAS_pilot.json) · [返回目录](../README.md)

## 可直接定位的真实 PSG 断开时段

19 个已核实双气流且血氧定标有效的夜来自 12 人。6 夜、5 人有技师标记的整机断开，共 10 段、20 分钟。读取同一时钟下的鼻压、热敏、两条努力带和血氧，在 1,200 秒中有 751 秒，五路各自的 256 个原始读数整秒保持不变。附近有分期的 570 秒中，五路同时出现这种现象的时长为 0 秒。10 段中有些仍能读到变化信号，不能将整段一律当作全零或单个探头故障。这部分可直接用于采集质量研究；没有人工暂停／低通气真值。

[10 段的原始 EDF 地址、起止秒、同人分组和相邻参照](disconnection_intervals.jsonl) · [逐段结果与复核代码](../../catalog/two_tier/round067/README.md)
