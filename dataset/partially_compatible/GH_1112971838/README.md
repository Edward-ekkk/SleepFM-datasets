# Bistable perception — processed thermistor respiration

## 原件下载

[作者发布的处理后热敏呼吸 Resp_data.mat](<https://raw.githubusercontent.com/lisa-st19/dataset-bistable-resp/c43468bed11724e97940ed0fbc83f53c9f2a9506/Resp_data.mat>)

20 人行为任务的热敏呼吸片段及感知状态，经作者处理；同一人的任务片段不计为独立临床记录。

[发布方说明](<https://github.com/lisa-st19/dataset-bistable-resp>) · [项目文件清单或核查记录](<PAYLOADS.json>)

<!-- task-usability-current -->
**用途排查（2026-12-07）：其他模态/监护时序：辅助研究或读取诊断。**

按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：20 人处理后热敏片段已核；行为片段不可计为独立 PSG 或临床事件监督

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

**部分符合：已下载并核查 20 位参与者的处理后热敏数据；不是原始连续 PSG，不能用 6,925 个行为事件片段累计独立 sample。**

[作者 GitHub](https://github.com/lisa-st19/dataset-bistable-resp) · [同一发布的 Zenodo](https://zenodo.org/records/17868201) · [论文](https://pmc.ncbi.nlm.nih.gov/articles/PMC13241498/)。Lisa Stetza、Christoph Kayser，Bielefeld University。GitHub 固定版本 c43468bed11724e97940ed0fbc83f53c9f2a9506，MIT 许可原文随文件保留。两个平台不计两个人群。

| 项目 | 实际核查 |
|---|---|
| 采集 | 清醒视觉知觉任务；面罩热敏电阻 Littelfuse GT102B1K、BioSemi ActiveTwo，任务以 TTL 同步 |
| 处理 | 原作者已滤波、降到 100 Hz、做 z-score，并提取呼吸周期/相位；不是未经处理的采集原件 |
| 人数 | 实际 MAT 为 20 个不同 SubjectID，与最终论文分析人数一致；代码旧注释写 21，不采用注释凑数；原研究招募 32 人 |
| 数组 | 456 个显示试验片段，每段 7801 点；6,925 个按键周围片段，每段 801 点，作者相对轴 -4 至 +4 秒 |
| 通道语义 | 三个变量是 RespSignal、RespCycle、RespPhase；后两者为派生值，不是额外呼吸传感器 |
| 缺失 | 不同参与者有 3 或 4 个块，每块 6 试验；没有第四块的保持缺失；周期和相位里的 NaN 不填零 |
| 标签 | 按键、行为试次和派生呼吸周期；没有人工睡眠呼吸事件、SpO2、胸带或腹带 |

按键片段和试验片段来自同一套测量，可能重叠；不能把二者相加得到独立记录数或累计监督时长。78 秒数组与论文 75 秒显示任务之间的前后边界本轮未重建，因此保留原数组，不擅自截掉 3 秒。20 位参与者的完整处理后呼吸组合没有精确重复，尚未做完整训练集波形去重。

当前可做处理后热敏形态/相位方法核查；真实设备掉线或削顶不能由这些预处理片段直接认定。新增原始连续记录、严格训练夜及临床事件监督窗口均为 0，没有运行 TimeBase。

## 文件与读取

本目录 data/ 内保存 Resp_data.mat、作者 README、MIT LICENSE 及用于核对语义的 Analysis_script.m；未执行作者脚本。原作者眼动包不是本次呼吸子集。[哈希清单](PAYLOADS.json)。

```python
from dataset.scripts.bistable_resp_reader import read_bistable_resp
people = read_bistable_resp('dataset/partially_compatible/GH_1112971838/data/Resp_data.mat')
r = people[1010]
# processed_button_epochs 是处理后视图；original_raw_signal 和 apnea_event_truth 为 None。
```

[20 人逐条统计](../../catalog/two_tier/round009/RESP_PERCEPT_native_audit.json) · [读取验证](../../catalog/two_tier/round009/RESP_PERCEPT_reader_checks.json) · [固定版本获取回执](../../catalog/two_tier/round009/RESP_PERCEPT_download_manifest.json) · [来源身份](metadata.json)
