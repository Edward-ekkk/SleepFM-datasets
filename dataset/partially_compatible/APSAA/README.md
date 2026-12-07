# Audio-Polygraphy Dataset for Sleep Apnea Analysis

<!-- task-usability-current -->
**用途排查（2026-12-07）：成人四通道及人工事件对照：已有限定条件模型实验。**

同夜鼻压/热敏窗口事件比较；无逐夜人工TST或临床AHI，记录时长指数不能称临床AHI。

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

归档：**部分符合／待核查**。本页保留此前的排除理由，不代表已经下载或能直接训练。

| 项目 | 当前记录 |
|---|---|
| 来源标识 | `APSAA` |
| 条目类型 | `adapted_or_downloaded_dataset`；不是独立队列数量证明 |
| 尚缺条件 | 已有数据/适配材料，最终完整准入未通过；包含别名/重复发布，不能计新增记录 |
| 历史质量候选 | 31 条；不等于最终准入数量 |
| 当前最终准入 | 未通过完整终审，不计入 2,000 条严格目标 |
| 目录整理日期 | 2026-12-06；不是重新验证日期 |

## 来源与访问

- [来源入口 1](https://zenodo.org/records/14096541)
- [来源入口 2](https://zenodo.org/records/22102106)
- [来源入口 3](https://zenodo.org/doi/10.5281/zenodo.14096541)

许可与访问依据保存在 [metadata.json](metadata.json)。有入口或许可证名称不等于已经满足下载、培训或再分发条件。受限来源只保留说明及已有合法材料。

## 采集内容与目前用途

西班牙 Jaén 的整夜呼吸多导与音频；鼻压和热敏可做同夜比较。

**未完全符合的原因：**已适配事件窗口；没有 EEG 人工睡眠时长，不能据此直接计算标准整夜 AHI。质量候选仍待训练准入终审。

**可以研究的方向：**鼻压/热敏的冻结模型配对评估、有效覆盖比较。

## 已有通道证据

| 模型输入 | 已核实的原始名称/类型 | 原生 Hz |
|---|---|---:|
| Flow | Flow_EG（鼻压力） | 50 |
| SpO2 | SpO2_EG | 3 |
| Thor | Thorax_EG | 50 |
| Abdo | Abdomen_EG | 50 |

这里只描述历史已核子集，不能推广到整个发布。模型始终是气流、SpO2、胸带、腹带四路；来源原生存储频率与统一重采样率不是一回事。

## 读取、时间轴、标签及去重

[逐来源详细说明与读取代码](../../experiment_ready/datasets/APSAA/README.md)。旧文档中的历史准入数字须结合当前暂停状态解读。

训练完整门槛：32 Hz、80 秒四通道上下文、10 秒目标；至少 4 小时不重复有效监督、1,440 窗、输入覆盖 ≥80%、已知标签比例 ≥80%，并完成原件、时钟、模型读取和完整去重审查。专项外部评估可使用另外明确核验的子集，不能替代全库训练准入。

## 已有逐项结论

- **TRAINING_V2_RESCREENED**：Historical one-window admission superseded. Current v2 source count=31; immutable record registry is authoritative; do not sum duplicate source worklist rows.
- **ALIAS_APSAA_ANALYSIS_CODE_AND_AGGREGATES_NO_NEW_ORIGINALS**：Official concept22102105/version22102106 has one34885B ZIP; full publisherMD5/independentSHA and all28member CRC checks pass. README explicitly excludes original audio, polygraphy, manual annotations,SpO2 and RMS caches and links existing APSAA source10.5281/zenodo.14096541. All5 resultCSV schemas checked: aggregate endpoints/detector/threshold summaries, not new waveform files. Author-detected acoustic intervals are algorithmic segments and are explicitly not PSG-scored apneas/hypopneas. Code was read, never executed. Existing APSAA31 admitted originals retained, no new count.

原始记录、别名依据、检查日期及证据文件路径均在 [metadata.json](metadata.json)；同一来源的镜像/版本不额外计原始夜。目录合并仅用于导航，并未完成波形或受试者去重。

## 后续处理

先明确本来源能支持的具体实验，再核对访问条件与文件清单。合法公开且有明确用途的部分模态数据也可抽样、适配并保留；只因缺少完整四通道或标签不再丢弃目录条目。已证实为重复、纯代码或无关资料的来源不反复下载。晋升完整类别必须附逐记录通过清单和完整证据。

[返回部分符合目录](../README.md) · [分类标准](../../catalog/two_tier/POLICY.md)
