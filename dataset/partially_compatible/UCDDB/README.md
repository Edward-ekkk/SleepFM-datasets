# St Vincent's / University College Dublin Sleep Apnea Database

## [第 118 批核对](../../catalog/two_tier/round118/README.md)

重读 25 份既有窗口计划，确认 57,093 个监督窗口，其中 6,196 个阳性，按互不重叠的目标段计 158.59 小时。该来源未发现公开参考连续性缺口。[逐条监督与缺口清单](../../catalog/two_tier/round118/candidates.csv)按公开序号列出。窗口核对不替代完整的去重和来源质控。 本批未新增严格准入记录。

[PhysioNet 原始来源](https://physionet.org/content/ucddb/1.0.0/)的 25 份事件表、25 份分期表和 25 份当前窗口计划均按完整文件哈希复核。对照 25 份 EDF 文件头，气流、血氧、胸带和腹带均为 8 Hz。24 份原文件有 14 路，另 1 份有 16 路，四路索引须按头部映射。原生时钟跨午夜处理后，3,428 个时间区间与登记一致。3,318 个为暂停或低通气，另 110 个为周期性呼吸或不确定区间。

两套规则都从 57,339 个有效输入窗口开始。早期联合试验要求中央 10 秒内至少有一秒呼吸标签已知且至少一秒睡眠分期可用，保留 57,247 个。当前事件任务要求中央 10 秒的呼吸标签全部明确，不要求睡眠分期，保留 57,093 个。两者共同保留 57,060 个。旧版独有的 187 个窗口只有部分呼吸标签可用，其中 154 个涉及周期性呼吸，33 个涉及不确定标注。当前独有的 33 个窗口呼吸标签全明确，但旧规则没有可用分期。另 59 个均无呼吸监督。当前 6,196 个阳性窗口逐一吻合。

复用既有信号质量掩码，重建了全部有效输入起点、已知标签标记和阳性判定。本次只重读 EDF 头部和标注、窗口文件。旧分期起点只用于还原早期筛选，仍未取得独立分期时钟依据。未解锁训练或整夜 AHI。[逐条结果](../../catalog/two_tier/round118/ucddb_compare.json) · [复核程序](../../catalog/two_tier/round118/ucddb_compare.py)

## [第 116 批核对](../../catalog/two_tier/round116/README.md)

本来源 25 条历史候选对应 25 组同键对照。用原时钟核对 150 个片段，原检索与双精度检索均找回，每段至少两路呼吸信号绝对相关大于 0.995。这项对照只验证相同记录能否被识别。 本批未新增严格准入记录。

## [第 114 批核对](../../catalog/two_tier/round114/README.md)

25 条历史候选已全部完成既定反向补查，现有范围内未见告警和缺口。仍需完成训练独立性和质量终审。 本批未新增严格准入记录。

## [第 113 批核对](../../catalog/two_tier/round113/README.md)

25 条候选均完成公开参考首轮比对，暂未发现不同键告警或连续性缺口。历史有标签窗口合计 57,093 个，按 10 秒目标区间计 158.59 小时。仍待反向极性补查及完整终审。 本批未新增严格准入记录。

## [第 110 批核对](../../catalog/two_tier/round110/README.md)

[mrpheus v0.3.0 发布包](https://zenodo.org/records/25017674)内有本库来源的 90 分钟 EDF 节选。Flow、ribcage、abdo、SpO2 均为 8 Hz。节选不作为新记录，也不能代替原夜评分。[头部检查](../../catalog/two_tier/round110/read_examples.py) 本批未新增严格准入记录。

## [第 105 批候选与去重复核](../../catalog/two_tier/round105/README.md)

原有技术清单登记 25 条，其中 25 条进入历史质量候选。按每窗中央 10 秒计，共 57,093 个已知监督窗口，含 6,196 个阳性窗口，合计 158.6 小时。最短一条有 19,430 秒有效监督。沿用人工事件读取规则，保留不确定标记的原意，未将其强行改成阳性。

这 25 条在三个历史训练参考范围均有完整批次回执。实际换用气流的复核结果见下方第 106 批。[历史批次覆盖](../../catalog/two_tier/round103/coverage.json) · [第 105 批分项进度](../../catalog/two_tier/round105/comparison_status.json) 本次严格新增 0 条。

## 原件下载

[下载一夜多导波形 ucddb002（REC/EDF）](<https://physionet.org/files/ucddb/1.0.0/ucddb002.rec>)

完整 PhysioNet 文件目录可逐夜下载多导波形、分期及呼吸事件标注；同一记录号的信号与评分需配套取得。

[该夜呼吸事件文字表](<https://physionet.org/files/ucddb/1.0.0/ucddb002_respevt.txt>) · [全部原始文件目录](<https://physionet.org/files/ucddb/1.0.0/>) · [发布方说明](<https://physionet.org/content/ucddb/1.0.0/>)

<!-- task-usability-current -->
**用途排查（2026-12-07）：成人四通道及人工事件对照：已有限定条件模型实验。**

25条已做事件窗口评估；可对照发布AHI，人工分期起点未核准，不能宣称手工TST复算已通过。

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

归档：**部分符合／待核查**。本页保留此前的排除理由，不代表已经下载或能直接训练。

| 项目 | 当前记录 |
|---|---|
| 来源标识 | `UCDDB` |
| 条目类型 | `adapted_or_downloaded_dataset`；不是独立队列数量证明 |
| 尚缺条件 | 已有数据/适配材料，最终完整准入未通过；包含别名/重复发布，不能计新增记录 |
| 历史质量候选 | 25 条；不等于最终准入数量 |
| 当前最终准入 | 未通过完整终审，不计入 2,000 条严格目标 |
| 目录整理日期 | 2026-12-06；不是重新验证日期 |

## 来源与访问

- [来源入口 1](https://physionet.org/content/ucddb/1.0.0/)
- [来源入口 2](https://osf.io/m8sz2/)
- [来源入口 3](https://physionet.org/content/ucddb/)

许可与访问依据保存在 [metadata.json](metadata.json)。有入口或许可证名称不等于已经满足下载、培训或再分发条件。受限来源只保留说明及已有合法材料。

## 采集内容与目前用途

爱尔兰都柏林成人睡眠呼吸暂停 PSG；25 个原始夜。

**未完全符合的原因：**四通道和事件窗口已有适配；人工分期起点仍有待证实，不能把窗口适配视为整夜 TST/AHI 通过。质量候选待终审。

**可以研究的方向：**原生人工事件窗口实验；低采样率、热敏采集条件研究。

## 已有通道证据

| 模型输入 | 已核实的原始名称/类型 | 原生 Hz |
|---|---|---:|
| Flow | Flow（口鼻热敏） | 8 |
| SpO2 | SpO2 | 8 |
| Thor | ribcage | 8 |
| Abdo | abdo | 8 |

这里只描述历史已核子集，不能推广到整个发布。模型始终是气流、SpO2、胸带、腹带四路；来源原生存储频率与统一重采样率不是一回事。

## 读取、时间轴、标签及去重

[逐来源详细说明与读取代码](../../experiment_ready/datasets/UCDDB/README.md)。旧文档中的历史准入数字须结合当前暂停状态解读。

训练完整门槛：32 Hz、80 秒四通道上下文、10 秒目标；至少 4 小时不重复有效监督、1,440 窗、输入覆盖 ≥80%、已知标签比例 ≥80%，并完成原件、时钟、模型读取和完整去重审查。专项外部评估可使用另外明确核验的子集，不能替代全库训练准入。

## 已有逐项结论

- **TRAINING_V2_RESCREENED**：Historical one-window admission superseded. Current v2 source count=25; immutable record registry is authoritative; do not sum duplicate source worklist rows.
- **ALIAS_UCDDB_ALGORITHM_PAPER_NO_NEW_ORIGINAL_RELEASE**：Complete public node/provider tree contains only one458482B paper PDF; full publisher SHA256 and text extraction checked. Methods explicitly identify St Vincent/UCD Sleep Apnea Database, the existing UCDDB source. This is not a new acquisition cohort or new sample release.

原始记录、别名依据、检查日期及证据文件路径均在 [metadata.json](metadata.json)；同一来源的镜像/版本不额外计原始夜。目录合并仅用于导航，并未完成波形或受试者去重。

## 后续处理

先明确本来源能支持的具体实验，再核对访问条件与文件清单。合法公开且有明确用途的部分模态数据也可抽样、适配并保留；只因缺少完整四通道或标签不再丢弃目录条目。已证实为重复、纯代码或无关资料的来源不反复下载。晋升完整类别必须附逐记录通过清单和完整证据。

[返回部分符合目录](../README.md) · [分类标准](../../catalog/two_tier/POLICY.md)

## 仓库中的实际文件

历史已发布文件现已按来源归入本目录的 `data/previous_publication/`，由 Git LFS 保存。原始文件与处理后的信号在路径和 [PAYLOADS.json](PAYLOADS.json) 中分别标明；同一内容继续复用原 LFS SHA256，不重复增加 sample。此次是归档位置整理，不代表重新通过波形质控或训练准入。旧路径保留以兼容历史读取器。

## 哪些质量候选有可追溯的 MESA/MrOS 历史去重结果

该来源的 25 夜都有历史去重回执。历史运行检查了 5,542 份 MESA/MrOS 参考，没有检出已确认的波形复用。我们逐份核对旧参考与当前计划的通道哈希、长度，并将候选的原始 EDF 身份对回现有登记。

进一步用当前公开的模型输入复查旧筛查选用的十分钟片段。同一夜同一起点只计一次，共 148 段，其中 142 段满足至少 99% 共同有效，四条通道的同位置波形均高度一致；每夜至少 3 段可核。另 6 段受现有质量掩码影响，未用于判断。旧筛查与当前统一模板流程使用不同规则，保留独立证据栏，当前严格准入没有增加。[比对方法、各库边界和逐记录结果](../../catalog/two_tier/round065/README.md)

## 可用于检查采集质量的公开时段

25 夜 EDF 的 `Flow` 是 8 Hz 口鼻热敏气流，胸、腹使用应变带。重新核对全队列 25 份 EDF 和 25 份呼吸事件表的官方 SHA-256。以连续至少 30 个完整秒的每一个原始读数完全相同为标准，6 夜共有 9 段，合计 49 分 33 秒，热敏通道在这些时段的数字读数均为 0。9 段均未达到该通道声明的数字量程上下限；与全队列 3,318 条在记录内的人工暂停和低通气事件重叠数为 0。这 9 段中，热敏、胸带和腹带的原始数字码均恒为 0，血氧恒为 −2048。按现有分期时钟，全部 2,973 秒标为清醒。9 段各自前后紧邻的 30 秒内，四路各自均有读数变化。该清单适合考察模型遇到长恒值段的行为。造成恒值的设备、患者行为或导出步骤尚未确定，这些时段也不能直接标为正常呼吸。[原始导联与评分](https://physionet.org/content/ucddb/1.0.0/) · [9 段的起止、四通道与分期](thermal_flat_intervals.jsonl) · [全库检查方法与结果](../../catalog/two_tier/round069/README.md)

另有研究报告编号 005 的气流失真而未将其纳入分析，论文称该信号为 nasal flow。传感器分组采用原发布方的口鼻热敏定义。该论文的质量判断没有给出逐秒故障真值。[后续研究](https://pmc.ncbi.nlm.nih.gov/articles/PMC7289775/)

## 原始信号与跨库复核

25 夜重新核对原始血氧与技师事件表。24 夜的最佳偏移在 ±15 秒内。ucddb018 只有 8 个可比事件，删除任一事件重算时有 4/8 次回到零偏移。原标注保留，单列时钟不确定性。 [逐来源数字与读取代码](../../catalog/two_tier/round075/README.md)

## [第 106 批复核](../../catalog/two_tier/round106/README.md)

训练实际换用热敏气流的 472 条均已复查，对 1,108 条历史候选共 522,976 对，未检出整段相同或达到复核阈值的峰。该范围含本来源进入历史候选的记录。公开来源之间仍有待核对照，继续保留在部分符合。
