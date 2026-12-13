# DriveDB — Stress Recognition in Automobile Drivers

## 原件下载

[18 段驾驶记录的 WFDB 信号与头文件目录](<https://physionet.org/files/drivedb/1.0.0/>)

驾驶压力实验含呼吸、ECG 等监护信号；18 段中的两条五路信号完全相同。缺整夜 PSG 及临床呼吸事件。

[驾驶记录波形示例](<https://physionet.org/files/drivedb/1.0.0/drive01.dat>) · [同一波形的 WFDB 头](<https://physionet.org/files/drivedb/1.0.0/drive01.hea>) · [发布方说明](<https://physionet.org/content/drivedb/1.0.0/>) · [项目文件清单或核查记录](<PAYLOADS.json>)

<!-- task-usability-current -->
**用途排查（2026-12-07）：其他模态/监护时序：辅助研究或读取诊断。**

按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：完整18段驾驶原件已核；drive13/14五路整段重复，保守合并16组；无四路PSG及临床事件

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

**部分符合：官方全部18段原始波形已下载、逐点核对。发现重复发布的信号视图；按分段和波形重复合并为16个保守记录组，不能当作16名参与者或睡眠夜。**

[PhysioNet 官方来源](https://physionet.org/content/drivedb/1.0.0/) · [数据 DOI](https://doi.org/10.13026/C2SG6B) · [原始研究](https://doi.org/10.1109/TITS.2005.848368) · [许可和引用](NOTICE.md)。Jennifer Healey、Rosalind Picard 的健康志愿者驾驶研究，包含波士顿城市及高速道路条件，原始数据库许可 ODC-By 1.0。

| 核查项目 | 实际结果 |
|---|---|
| 原件 | 全部18组hea/dat及官方RECORDS、SHA256SUMS，共38个文件；有官方哈希的文件全部匹配 |
| 数值读取 | 所有通道全部数字样本与独立WFDB解码一致，头部校验和和初始值通过；原始值未滤波、补齐或重采样 |
| 时轴 | 各路按WFDB帧率×每帧样本数分别展开；呼吸15.5、30或31Hz，心电多数496Hz，但drive12为356.5Hz、drive15为480.5Hz、drive17a为480Hz |
| 通道 | ECG、RESP、部分记录含EMG、手/足皮电、设备HR和marker；各记录通道集合不同，缺模型气流/SpO2/独立胸腹完整组合 |
| 标签 | marker不是临床呼吸事件。官方未发布研究压力评分；也无睡眠分期或人工apnea/hypopnea起止 |
| 质量 | 全部数字样本无WFDB缺失哨兵，但不等于没有采集异常。drive10呼吸存在约171.39秒完全相同值，保留并标记，不认证成因或当作呼吸暂停 |
| 单位 | 保留头部增益；多数通道未显式提供物理单位，不能擅自把呼吸数值解释成流量或容积 |

## 实际去重发现

drive17a/17b是同一次实验的两个分段，不计两个独立实验。进一步逐通道比较发现，drive13与drive14的ECG、EMG、足皮电、marker、RESP共5路完整波形及采样参数相同，持续约80.47分钟；二者其余通道集合不同，完整文件SHA256因此不同。**单靠文件哈希会漏掉这组重复。** 原文件全部保留，实验划分必须使用同组映射。

全部文件合计约22.24小时，包含上述重复；不能把它直接解释为去重后的独立时长。已与本库既有公开原件清单比较完整dat哈希，无额外精确匹配；仍未完成跨库裁剪/平移、受试者及完整训练集去重。

用途是呼吸采样差异、真实驾驶扰动与长平直段研究；严格训练新增、临床监督窗口和新模型实验均为0。

```python
from dataset.scripts.drivedb_native_reader import read_drivedb_native
r = read_drivedb_native('dataset/partially_compatible/DRIVEDB/data/drive10')
# r['signals'] 每路分别保留 digital、values、sampling_hz、relative_seconds。
```

[原件清单](PAYLOADS.json) · [记录组映射](RECORD_GROUPS.json) · [逐记录审计](../../catalog/two_tier/round016/DRIVEDB_native_audit.json) · [读取器](../../scripts/drivedb_native_reader.py) · [来源身份](metadata.json)
