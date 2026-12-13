# 三种可穿戴呼吸带：RIP、PZT、Force

## 原件下载

[下载作者新版三呼吸带数据包](<https://zenodo.org/api/records/23023871/files/Dataset%20updated%202.zip/content>)

包含 104 份信号工作簿。两个版本的 104 份信号内容相同，新版更新说明和队列描述表。

[原登记版本的 ZIP](<https://zenodo.org/api/records/22101287/files/Dataset%20updated.zip/content>) · [发布方说明](<https://zenodo.org/records/22101287>)

<!-- public-historical-migration -->
补归档已匿名逐件回读，共 1 条原始文件路径、1 份不同内容。本次补件是新版作者说明，104 份呼吸带信号此前已归档。[逐件直接下载及校验值](../../catalog/cloud_archive/20261210/chat_files.md#src-three_belt_respiration)
<!-- /public-historical-migration -->

**版本核对（2026-12-10）**　新版与仓库已收录旧版的 104 份信号工作簿逐件 SHA-256 一致。新版更新了采集说明和两份队列描述表。说明书位于作者 ZIP 内的 `Dataset updated/Documentation/README.txt`，长度 4,383 字节，SHA-256 为 `7d861f7a1db7ae9784f4f8028673cfe72f70bc9679c4993a72e11f8970f04bb8`。[作者新版发布](https://zenodo.org/records/23023871) · [作者原始 ZIP](https://zenodo.org/api/records/23023871/files/Dataset%20updated%202.zip/content)

<!-- task-usability-current -->
**用途排查（2026-12-07）：其他模态/监护时序：辅助研究或读取诊断。**

按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：104 原始三带工作簿全核；无实测时间戳/睡眠事件，2 份身份或组别标签待核

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

**部分符合：原始包完整下载，104 个参与者文件全部读取；发现人员 ID 和人群标签各有一处需要暂停使用，不能直接作为当前 TimeBase 的四通道睡眠数据。**

[Zenodo 原始来源](https://zenodo.org/records/22101287) · DOI 10.5281/zenodo.22101287 · CC-BY-4.0，无需申请。作者 Reem Alsagri、Neil M. White、Adriana Wilde、Katayoun Farrahi、Dushianthan Ahilanandan，来自英国南安普顿大学及大学医院。

作者报告 104 名成人：53 名无症状志愿者、51 名接受临床呼吸评估的参与者。实验包括正常呼吸、控制呼吸、朗读、行走和肺量计动作；不是整夜 PSG。作者说明列出 RIP 感应带、PZT 压电带、Force 张力带及 EasyOne PC/医院肺量计参考。本次实际原始工作表只有三条带信号，未核到逐点肺量计流量/容积波形，不能把说明里的参考仪器当作已经取得第四路。

| 项目 | 实际核查结果 |
|---|---|
| 原件 | Dataset updated.zip，56,902,165 字节，作者 MD5、整包及每个工作簿 CRC 通过 |
| 记录范围 | 53 个 A_P 文件、51 个 P_P 文件，104 个原始工作簿全读；每个文件三路信号，不按传感器数增加记录 |
| 时间轴 | 作者给出 10 Hz；工作表无独立时间戳，保留行号和名义时间，不能证明设备无掉点或任务间无间隔 |
| 名义时长 | 479.5–3132.2 秒；不是已证实的连续真实时长，也不是可监督睡眠时长 |
| 波形 | 三路数值均有限，原始行号连续；完整三路数组未发现完全重复，不代表不存在异常波形 |
| 文件格式问题 | A_P_52 的 Task 写成 Tasl；P_P_21 的 Label 写成 label。读取器只对这两份已核文件做显式字段映射，原件不改 |
| 人员问题 | A_P_23 的 ID 列出现 12,600 个不同值，与单人文件名不一致；保留该列，不能据此生成 12,600 人或直接确认人员分组 |
| 人群问题 | A_P_39 的 Label 列全部缺失；不能用目录名静默补成源头真值 |
| 任务标签 | 保留原始任务字符串，包括多余空格；分组 0/1 指无症状招募/临床招募，不是呼吸暂停阴性/阳性 |
| 准入 | 缺气流、SpO2、独立胸腹组合和人工睡眠呼吸事件；严格训练新增、事件监督窗口均为 0 |

## 原件与读取

`data/Dataset updated.zip` 保存作者整个发布包，Git LFS 提供实际内容；[文件与哈希](PAYLOADS.json)。作者 MATLAB 分析脚本只作为来源文件保留，没有执行。

```python
from dataset.scripts.three_belt_native_reader import read_three_belt
r = read_three_belt(
    'dataset/partially_compatible/THREE_BELT_RESPIRATION/data/Dataset updated.zip',
    'Dataset updated/Raw Data/Asymptomatic_Participants/A_P_1.xlsx')
```

返回原始三路数值、人员列、任务列、人群列和名义行时钟，不插值、不补血氧、不构造睡眠事件。当前适合三种带传感器和活动条件比较；按人员/人群进行分析前，须排除或另核两份身份/标签有疑点的文件。文件名归组不等于完整训练集去重，跨研究同人和局部波形重叠尚未排除。

[104 个文件逐条审计](../../catalog/two_tier/round004/THREE_BELT_full_native_audit.json) · [读取器](../../scripts/three_belt_native_reader.py) · [返回目录](../README.md)

补充来源核对（2026-12-07）：[2026论文](https://doi.org/10.1038/s41597-026-08572-7)引用的22101287原包MD5与本库已持有版本一致，未重复下载或新增计数。**临床招募不等于确诊疾病**。概念DOI20597741下的23023871也是同一队列版本，见[旧版本来源卡](../WEARABLE_BELTS_20597741/README.md)。
