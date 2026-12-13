# VitalDB — 三病例CO2与SpO2部分模态试读

## 原件下载

[下载一条 VitalDB 术中监护轨迹](<https://api.vitaldb.net/c39466fa9b7f231e1f26cdccb8ccf8fbde782459>)

官方接口按轨迹 ID 返回监护时序，可从轨迹索引选择病例和通道。CO₂ 及 SpO₂ 是术中记录，没有整夜睡眠人工呼吸事件真值。

[官方轨迹索引](<https://api.vitaldb.net/trks>) · [发布方说明](<https://vitaldb.net/dataset/>)

<!-- task-usability-current -->
**用途排查（2026-12-07）：其他模态/监护时序：辅助研究或读取诊断。**

按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：3个手术病例的CO2和SpO2原件已逐值核；CO2不是气流，缺胸腹带和人工睡眠事件

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

**部分符合：已下载并核查3个手术病例、6条CO2/SpO2记录。不具备TimeBase目标四通道和人工睡眠事件，不能直接做既定监督训练或整夜AHI评估。**

[官方数据与使用条款](https://vitaldb.net/dataset/) · [API格式](https://vitaldb.net/dataset/?query=api) · [论文](https://doi.org/10.1038/s41597-022-01411-5)。Lee HC、Park Y、Yoon SB、Yang SM、Park D、Jung CW及首尔大学医院团队发布的术中监护资料。本次使用公开Open Dataset API，未调用需要账户的个人云API。

| 核查项 | 结果 |
|---|---|
| 固定选样 | 6,361个同时列有CO2与SpO2的病例，按数字caseid固定首/下中位/末：1、3200、6388；3人均为全身麻醉手术病例 |
| 设备和通道 | Dräger Primus的CO2波形、GE Solar8000的SpO2数值；CO2不是鼻压或热敏气流。FLOW_AIR/FLOW_O2等是数值参数，不能按名称当连续呼吸波形 |
| 已取得范围 | 6个原始gzip轨迹、2份全库病例/轨迹元数据。只有选中3例的信号被取得；6,388行病例元数据不等于下载6,388条波形 |
| 人员去重 | 全部病例表有6,388个caseid、6,090个去标识subjectid，重复人员带来298次额外病例；本次3例subjectid不同。划分时应按subjectid分组 |
| 完整数值核查 | 6条文件的所有数值及原时间列，与独立CSV解析逐值一致；同通道三例的完整值哈希无精确重复；本次未完成完整训练集或跨库人员去重 |
| 缺失处理 | 保留NaN、间隔和零值，不插值、不前向填充、不删首尾；有限数值不自动认定为临床有效数据 |

| caseid | CO2样本非缺失支持时长（秒，非质量合格时长） | SpO2行数 | SpO2最大记录间隔（秒） |
|---|---:|---:|---:|
| 1 | 11,539.680 | 5,496 | 416.10 |
| 3200 | 9,525.120 | 4,436 | 35.99 |
| 6388 | 10,240.336 | 4,836 | 13.99 |

CO2按API声明的0.016秒间隔重建62.5Hz轴。原CSV时间列只在首、第二和末行写值，其余时间空格不是波形缺失。末行时间经小数取舍，与按间隔算出的末点相差最多36ms；保留两者，不用末值强行重拉时间轴。API波形已用均匀轴表达，无法据此还原设备原始采样抖动。

6388号CO2内部有535个缺失样本，对应8.56秒；其余缺失在记录边缘。三例CO2最长零段约633、218、606秒，没有独立故障或人工呼吸事件标注，不能直接认定为暂停、脱落或削顶。SpO2原行值均有限且在0–100范围，但API会省略缺失数值行，因此最大间隔保留，连续有效时长未知。病例共享起点是发布格式约定，本次未独立复核硬件同步。

适用于缺测表示、异步数值监护及跨设备读取研究；麻醉通气不等同自然睡眠。缺少独立胸腹带、目标气流与人工睡眠呼吸事件，临床监督窗口不适用，严格准入、旧1475条修复和新TimeBase推理均为0。

```python
from dataset.scripts.vitaldb_native_reader import read_track
co2 = read_track('data/case0001_Primus_CO2.csv.gz', 'waveform')
spo2 = read_track('data/case0001_Solar8000_PLETH_SPO2.csv.gz', 'numeric')
# time_seconds分别使用声明间隔和原逐行时钟；不把不同长度的两列按行拼接。
```

8份原件按[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)原字节保留，文件名整理，内容未改；保留上述作者、来源和论文引用，不尝试重新识别人。[原件清单](PAYLOADS.json) · [逐病例审计](../../catalog/two_tier/round028/VITALDB_native_audit.json) · [许可核查](../../catalog/two_tier/round028/VITALDB_PRIMARY_TERMS.json) · [选样与人员统计](../../catalog/two_tier/round028/VITALDB_SOURCE_GATE.json) · [读取器](../../scripts/vitaldb_native_reader.py) · [来源身份](metadata.json)

[公开文件体核验](../../catalog/two_tier/round028/PUBLIC_BODY_READBACK.json)：固定提交08ac5491的3个完整代表文件SHA256通过；范围不扩大为全部8个。
