# Development of a Python Based Diagnostic Pipeline for Analyzing Polysomnographic Data in Neonates and Young Children

## 原件下载

[Pediatric_Sleep_Studies.zip（9份 EDF 与9份 XDF）](<https://zenodo.org/api/records/23222498/files/Pediatric_Sleep_Studies.zip/content>)

儿童整夜 PSG 原包，作者提供相应设备 XDF 评分。两种文件的时钟对齐仍待确认。仓库另有9份去标识 EDF，原包和 XDF 仅指向作者站。

[发布方说明](<https://zenodo.org/records/23222498>) · [项目文件清单或核查记录](<../../catalog/cloud_archive/20261210/chat_files.md>)

<!-- public-historical-migration -->
补归档已匿名逐件回读，共 9 条原始文件路径、9 份不同内容。九份均为去标识的原始整夜 EDF 波形。设备导出的九份 XDF 评分文件仍从作者原包取得，评分时间与 EDF 的对齐条件见下方用途说明。[逐件直接下载及校验值](../../catalog/cloud_archive/20261210/chat_files.md#src-pediatric_psg9)
<!-- /public-historical-migration -->

<!-- task-usability-current -->
**用途排查（2026-12-07）：已有模型推理：参考、时钟或人群限制需单列。**

9条儿童四通道推理；事件/分期到EDF时钟未证明，8条固定数值区间分析不能称儿童临床严重程度准确率。

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

归档：**部分符合／待核查**。本页保留此前的排除理由，不代表已经下载或能直接训练。

| 项目 | 当前记录 |
|---|---|
| 来源标识 | `pediatric_psg9` |
| 条目类型 | `adapted_or_downloaded_dataset`；不是独立队列数量证明 |
| 尚缺条件 | 已有数据/适配材料，最终完整准入未通过；包含别名/重复发布，不能计新增记录 |
| 历史质量候选 | 0 条；不等于最终准入数量 |
| 当前最终准入 | 未通过完整终审，不计入 2,000 条严格目标 |
| 目录整理日期 | 2026-12-06；不是重新验证日期 |

## 来源与访问

- [来源入口 1](https://zenodo.org/doi/10.5281/zenodo.23222498)
- [来源入口 2](https://zenodo.org/records/23222498)

许可与访问依据保存在 [metadata.json](metadata.json)。有入口或许可证名称不等于已经满足下载、培训或再分发条件。受限来源只保留说明及已有合法材料。

## 采集内容与目前用途

新生儿及儿童 PSG 发布，9 条原始记录。

**未完全符合的原因：**XDF 标注与 EDF 信号的时钟关系未完成严格证明；人群亦不属于成人目标。

**可以研究的方向：**四通道信号分析及儿童域适配准备。

## 已有通道证据

| 模型输入 | 已核实的原始名称/类型 | 原生 Hz |
|---|---|---:|
| Flow | Thermistor | 200 |
| SpO2 | SAO2 | 200（8 条）；25（1 条） |
| Thor | Chest | 200 |
| Abdo | Abdomen | 200 |

这里只描述历史已核子集，不能推广到整个发布。模型始终是气流、SpO2、胸带、腹带四路；来源原生存储频率与统一重采样率不是一回事。

## 读取、时间轴、标签及去重

[逐来源详细说明与读取代码](../../experiment_ready/datasets/pediatric_psg9/README.md)。旧文档中的历史准入数字须结合当前暂停状态解读。

训练完整门槛：32 Hz、80 秒四通道上下文、10 秒目标；至少 4 小时不重复有效监督、1,440 窗、输入覆盖 ≥80%、已知标签比例 ≥80%，并完成原件、时钟、模型读取和完整去重审查。专项外部评估可使用另外明确核验的子集，不能替代全库训练准入。

## 已有逐项结论

- **ALIAS_EXISTING_SOURCE_NOT_ADDITIONAL_RECORDS**：Original OpenXDF structure rechecked without exporting identity/date/free-text fields. No newly verified EDF exporter clock-correction rule established. Observed SyncDelta maximum is not a proven total error bound; native events remain unwarped and no extra event admission is made.
- **EXCLUDED_DECLARED_NEONATAL_PEDIATRIC_POPULATION_NO_ADULT_TRAINING**：Author release describes nine neonatal/young pediatric patients at Children's Mercy Hospital, Kansas City, exported with Polysmith. Concept23222497 resolves to version23222498. Public CC-BY4.0 manifest lists one 1,436,384,667-byte ZIP, but the population fails the frozen adult policy. Author-described channels/events are not a native waveform or label verification. No ZIP body downloaded, no record quality, timing, dedup or reader admission asserted.

原始记录、别名依据、检查日期及证据文件路径均在 [metadata.json](metadata.json)；同一来源的镜像/版本不额外计原始夜。目录合并仅用于导航，并未完成波形或受试者去重。

## 后续处理

先明确本来源能支持的具体实验，再核对访问条件与文件清单。合法公开且有明确用途的部分模态数据也可抽样、适配并保留；只因缺少完整四通道或标签不再丢弃目录条目。已证实为重复、纯代码或无关资料的来源不反复下载。晋升完整类别必须附逐记录通过清单和完整证据。

[返回部分符合目录](../README.md) · [分类标准](../../catalog/two_tier/POLICY.md)

## 仓库中的实际文件

历史已发布文件现已按来源归入本目录的 `data/previous_publication/`，由 Git LFS 保存。原始文件与处理后的信号在路径和 [PAYLOADS.json](PAYLOADS.json) 中分别标明；同一内容继续复用原 LFS SHA256，不重复增加 sample。此次是归档位置整理，不代表重新通过波形质控或训练准入。旧路径保留以兼容历史读取器。
