# PSG-Audio

## [第 118 批核对](../../catalog/two_tier/round118/README.md)

重读 19 份既有窗口计划，确认 33,651 个监督窗口，其中 5,854 个阳性，按互不重叠的目标段计 93.47 小时。有 1 条涉及公开参考连续性缺口。[逐条监督与缺口清单](../../catalog/two_tier/round118/candidates.csv)按公开序号列出。窗口核对不替代完整的去重和来源质控。 本批未新增严格准入记录。

## [第 116 批核对](../../catalog/two_tier/round116/README.md)

本来源 19 条历史候选对应 34 组同键对照。用原时钟核对 204 个片段，原检索与双精度检索均找回，每段至少两路呼吸信号绝对相关大于 0.995。其中 15 组为同夜额外参考版本。这项对照只验证相同记录能否被识别。 本批未新增严格准入记录。

## [第 114 批核对](../../catalog/two_tier/round114/README.md)

19 条历史候选已全部完成既定反向补查，18 条暂未见异常，1 条仍有参考侧连续性缺口。气流版本不重复计数。 本批未新增严格准入记录。

## [第 113 批核对](../../catalog/two_tier/round113/README.md)

19 条原始候选对应 34 个同键参考对照，版本不重复计数。18 条首轮暂未见异常，1 条与 PSG-IPA 分期版的比较缺少连续信号。补查支持保留该缺口，未新增告警。 本批未新增严格准入记录。

## [第 105 批候选与去重复核](../../catalog/two_tier/round105/README.md)

原有技术清单登记 278 条，其中 19 条进入历史质量候选。按每窗中央 10 秒计，共 33,651 个已知监督窗口，含 5,854 个阳性窗口，合计 93.5 小时。最短一条有 14,430 秒有效监督。原鼻压版本 4 条达标，另有 15 个相同记录键按热敏版本纳入历史候选。1 条标签对故障时段处理不同，保守复核仍有 1,576 个共同已知窗口。

这 19 条在三个历史训练参考范围均有完整批次回执。实际换用气流的复核结果见下方第 106 批。[历史批次覆盖](../../catalog/two_tier/round103/coverage.json) · [第 105 批分项进度](../../catalog/two_tier/round105/comparison_status.json) 本次严格新增 0 条。

## [第 91 批复核](../../catalog/two_tier/round091/README.md)

公开去重参考中有 15 夜各存压力、热敏两种输入。记录标识、原件、时间轴、事件区间及其余三通道散列对应。质量候选中这 15 夜各只取热敏版本。30 份计划共同保留 20,703 个输入窗，逐窗标签一致，含 20,702 个可监督目标。一个夜的压力版标注另将全部 ChannelFail 区间设为未知。仅比较可用窗口，未计算新的 AHI 或模型性能。[逐夜口径与结果](../../catalog/two_tier/round091/athens_by_night.csv)

## [第 90 批核查](../../catalog/two_tier/round090/README.md)

[声音降噪项目](../NDR_APNEA_AUDIO_FEATURES/README.md)中另附的 RML 与已存 A001 评分的 241,848 字节及 SHA-256 完全相同。文件散列为 `717154eaada649c78d8b1c5b17d5a7f4c253bc487a61f0a9addb1b5bcad1e770`。[核对明细](../../catalog/two_tier/round090/publication.json)。该副本不计新记录。特征表中的其他标识与原夜的关系仍未查明。

## 原件下载

[雅典 V3 第一组记录的第1个原始 EDF 分段](<https://china.scidb.cn/download?fileId=61a0ca3f89f14b48842cf1ef>)

同一夜分为多个 EDF，需要同时下载同组其余分段和匹配的人工 RML 评分。V3 文件目录可配出287个记录编号；原件可能有床旁音频和临床字段。

[同组的原始 RML 评分](<https://china.scidb.cn/download?fileId=61a0ca3f89f14b48842cee7f>) · [发布方说明](<https://doi.org/10.11922/sciencedb.00345>) · [项目文件清单或核查记录](<../../catalog/cloud_archive/downloads/athens_isleeps/athens_v3.md>)

[逐组点击下载 EDF 与 RML：V3](../../catalog/cloud_archive/downloads/athens_isleeps/athens_v3.md) · [旧版已核子集](../../catalog/cloud_archive/downloads/athens_isleeps/athens_legacy.md)。

[作者 ScienceDB 数据门户](https://doi.org/10.11922/sciencedb.00345) · [下载一个原始 EDF 分段](https://china.scidb.cn/download?fileId=60704c3beec2af7e8d0033e1)。同一夜需要取齐该次采集的各 EDF 分段及匹配的 RML 人工评分。

<!-- public-historical-migration -->
补归档已匿名逐件回读，共 1 条原始文件路径、1 份不同内容。本次补件是出版方的研究说明 CSV。[逐件直接下载及校验值](../../catalog/cloud_archive/20261210/chat_files.md#src-psg_audio)
<!-- /public-historical-migration -->

<!-- task-usability-current -->
**用途排查（2026-12-07）：成人四通道及人工事件对照：已有限定条件模型实验。**

诊断段鼻压/热敏比较、覆盖与AHI误差分析；低覆盖和质控敏感性版本分开，不能推广全夜。

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

归档：**部分符合／待核查**。本页保留此前的排除理由，不代表已经下载或能直接训练。

| 项目 | 当前记录 |
|---|---|
| 来源标识 | `PSG_AUDIO` |
| 条目类型 | `adapted_or_downloaded_dataset`；不是独立队列数量证明 |
| 尚缺条件 | 已有数据/适配材料，最终完整准入未通过；包含别名/重复发布，不能计新增记录 |
| 历史质量候选 | 19 条；不等于最终准入数量 |
| 当前最终准入 | 未通过完整终审，不计入 2,000 条严格目标 |
| 目录整理日期 | 2026-12-06；不是重新验证日期 |

## 来源与访问

- [来源入口 1](https://doi.org/10.11922/sciencedb.00345)
- [来源入口 2](https://api.figshare.com/v2/articles/14611581)
- [来源入口 3](https://www.scidb.cn/en/detail?dataSetId=778740145531650048)

许可与访问依据保存在 [metadata.json](metadata.json)。有入口或许可证名称不等于已经满足下载、培训或再分发条件。受限来源只保留说明及已有合法材料。

## 采集内容与目前用途

雅典临床 PSG 与音频；原始 EDF 分段及人工 RML 标注。

**未完全符合的原因：**原始信号存在与通过质控是两回事；部分气流覆盖不足，短暂触顶放宽仅为敏感性实验。质量候选仍待终审。

**可以研究的方向：**鼻压/热敏比较、质控覆盖与 AHI 误差归因。

## 已有通道证据

| 模型输入 | 已核实的原始名称/类型 | 原生 Hz |
|---|---|---:|
| Flow | Flow Patient；依据 transducer 区分 Pressure / Thermistor | 100 |
| SpO2 | SpO2 | 1 |
| Thor | Effort THO | 100 |
| Abdo | Effort ABD | 100 |

这里只描述历史已核子集，不能推广到整个发布。模型始终是气流、SpO2、胸带、腹带四路；来源原生存储频率与统一重采样率不是一回事。

## 读取、时间轴、标签及去重

[逐来源详细说明与读取代码](../../experiment_ready/datasets/PSG_AUDIO/README.md)。旧文档中的历史准入数字须结合当前暂停状态解读。

训练完整门槛：32 Hz、80 秒四通道上下文、10 秒目标；至少 4 小时不重复有效监督、1,440 窗、输入覆盖 ≥80%、已知标签比例 ≥80%，并完成原件、时钟、模型读取和完整去重审查。专项外部评估可使用另外明确核验的子集，不能替代全库训练准入。

## 已有逐项结论

- **TRAINING_V2_RESCREENED**：19unique original records pass strict quality:4pressure15thermal. Same original file sets, full manual masks and grouping preserved; no additional acquisitions. Complete waveform dedup/source/wrapper readers and anonymous payload publication verified.
- **TRAINING_V2_RESCREENED**：Historical one-window admission superseded. Current v2 source count=0; immutable record registry is authoritative; do not sum duplicate source worklist rows.
- **ALIAS_PSG_AUDIO_METADATA_ONLY_NO_NEW_ORIGINALS**：Both public files fully downloaded,3111B, publisher MD5/independent SHA and JSON/CSV parse pass. data.json explicitly names repository DOI10.11922/sciencedb.00345 and paper10.1038/s41597-021-00977-w, the existing PSG_AUDIO source. metadata summary.csv contains three metadata rows. Exact source alias, not a waveform duplicate calculation or new cohort.

原始记录、别名依据、检查日期及证据文件路径均在 [metadata.json](metadata.json)；同一来源的镜像/版本不额外计原始夜。目录合并仅用于导航，并未完成波形或受试者去重。

## 后续处理

先明确本来源能支持的具体实验，再核对访问条件与文件清单。合法公开且有明确用途的部分模态数据也可抽样、适配并保留；只因缺少完整四通道或标签不再丢弃目录条目。已证实为重复、纯代码或无关资料的来源不反复下载。晋升完整类别必须附逐记录通过清单和完整证据。

[返回部分符合目录](../README.md) · [分类标准](../../catalog/two_tier/POLICY.md)

## 仓库中的实际文件

历史已发布文件现已按来源归入本目录的 `data/previous_publication/`，由 Git LFS 保存。原始文件与处理后的信号在路径和 [PAYLOADS.json](PAYLOADS.json) 中分别标明；同一内容继续复用原 LFS SHA256，不重复增加 sample。此次是归档位置整理，不代表重新通过波形质控或训练准入。旧路径保留以兼容历史读取器。

## ECG2PSG 镜像来源

Kaggle 上的 ECG2PSG 数据卡明确标为本来源的处理副本，作者标示 286 条记录。本轮按上游来源归并，未把镜像再计为独立原始夜。[Kaggle 数据卡](https://www.kaggle.com/datasets/monjurul1/ecg2psg-psgaudio)

ScienceDB V3 原始 EDF 和 RML 文件名可配对出 287 个记录编号，270 个已在项目旧质量表，另 5 个在旧登记表，余下 12 个均有既往暂缓记录。本次只比对目录编号。镜像未提供本次可用的逐条对应关系，286 与 287 的差额未归因。[清单对账](../../catalog/two_tier/round039/athens_identifier_audit.json)

## 仓储目录与队列关系

2026 年 Frontiers 呼吸事件识别论文明确将其原始研究数据标为 PSG-Audio。另一个使用该库的模型和切窗实验保留为研究引用，不新增采集夜。[论文数据与方法](https://doi.org/10.3389/fneur.2026.1929036) [仓储核查](../../catalog/two_tier/round078/README.md)

## [第 106 批复核](../../catalog/two_tier/round106/README.md)

训练实际换用热敏气流的 472 条均已复查，对 1,108 条历史候选共 522,976 对，未检出整段相同或达到复核阈值的峰。该范围含本来源进入历史候选的记录。公开来源之间仍有待核对照，继续保留在部分符合。
