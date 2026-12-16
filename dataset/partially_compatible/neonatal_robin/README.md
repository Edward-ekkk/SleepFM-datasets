# Cardiorespiratory polysomnography recordings of neonates with Robin sequence

## [第 115 批核对](../../catalog/two_tier/round115/README.md)

作为参考端有 4 对不同记录键告警。原时移上，触发导联中间 594 秒均为常值。身份和采集来源需单独核实。保留为新生儿参考材料，未加入成人样本数。 本批未新增严格准入记录。

## [第 114 批核对](../../catalog/two_tier/round114/README.md)

本来源有 4 对作为参考时的不同键告警。临床来源和年龄段不同，极长的恒值片段会影响相关。合并复核后仍保留待核。此处只作去重参考，不计为成人事件监督记录。 本批未新增严格准入记录。

## [第 107 批复核](../../catalog/two_tier/round107/README.md)

作为参考与 MGH 比较时有 3 对腹带单路告警。双方触发片段几乎全平，避开原片段后未复现。新生儿记录保留作参考，不进入成人计数。本次未新增严格准入记录。

## [第 105 批候选与去重复核](../../catalog/two_tier/round105/README.md)

原有技术清单登记 19 条，其中 0 条进入历史质量候选。19 条均为新生儿记录，不属于成人目标，保留在部分符合目录。

这一轮没有可计入成人训练目标的记录。 本次严格新增 0 条。

## 原件下载

[19份原始 EDF 与配套事件 TXT 压缩包](<https://zenodo.org/api/records/7711137/files/neonatal_robin_polysomnography.zip/content>)

Robin 序列新生儿心肺整夜记录，包含气流、血氧及胸腹。EDF 头与作者协议时钟存在差异，新生儿事件规则不适用于成人训练目标。

[发布方说明](<https://zenodo.org/records/7711137>) · [项目文件清单或核查记录](<../../catalog/cloud_archive/20261210/direct_files.json>)

## 原件归档 · 2026-12-10 第二批

作者原始 ZIP，内含 19 份 EDF 与配对的 19 份标注 TXT。使用信号和标注前请核对本页既有的采样率与时间轴说明。本批收录 1 份不同内容，共 961,250,582 字节。

署名为 Julius Vetter、Kathleen Lim、Tjeerd M. H. Dijkstra、Peter A. Dargaville、Oliver Kohlbacher、Jakob H. Macke、Christian F. Poets。原件保留来源许可。[原始发布](https://doi.org/10.5281/zenodo.7711137) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

在仓库根目录运行 `python dataset/scripts/restore_release_originals.py --source neonatal_robin --output restored` 即可按原文件名下载并校验。[批次清单与恢复说明](../../catalog/cloud_archive/20261210/README.md)

<!-- public-original-files:start -->
### 逐文件下载

点击左列文件名即可单独下载。右列追溯到作者的原始发布；若标有 ZIP 名称，可在该包中按列出的路径找到同一文件。每件的完整 SHA-256 见[逐文件清单](../../catalog/cloud_archive/20261210/direct_files.json)。

1 个作者压缩包均能从 GitHub 单独下载，已匿名回读并核验大小和 SHA-256。[归档回执](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/originals-20261210-02/PUBLIC_READBACK.json)

| 原始文件名和下载链接 | 字节 | 作者发布 |
| --- | ---: | --- |
| [neonatal_robin_polysomnography.zip](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/originals-20261210-02/neonatal_robin--neonatal_robin_polysomnography.zip) | 961,250,582 | [作者原文件](https://zenodo.org/api/records/7711137/files/neonatal_robin_polysomnography.zip/content) |
<!-- public-original-files:end -->

<!-- task-usability-current -->
**用途排查（2026-12-07）：已有模型推理：参考、时钟或人群限制需单列。**

19条新生儿四通道推理和历史事件适配；使用作者协议时钟，人群与短事件规则不得混入成人实验，无整夜AHI参考。

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

归档：**部分符合／待核查**。本页保留此前的排除理由，不代表已经下载或能直接训练。

| 项目 | 当前记录 |
|---|---|
| 来源标识 | `neonatal_robin` |
| 条目类型 | `adapted_or_downloaded_dataset`；不是独立队列数量证明 |
| 尚缺条件 | 已有数据/适配材料，最终完整准入未通过；包含别名/重复发布，不能计新增记录 |
| 历史质量候选 | 0 条；不等于最终准入数量 |
| 当前最终准入 | 未通过完整终审，不计入 2,000 条严格目标 |
| 目录整理日期 | 2026-12-06；不是重新验证日期 |

## 来源与访问

- [来源入口 1](https://zenodo.org/record/7711137)
- [来源入口 2](https://zenodo.org/records/7711137)

许可与访问依据保存在 [metadata.json](metadata.json)。有入口或许可证名称不等于已经满足下载、培训或再分发条件。受限来源只保留说明及已有合法材料。

## 采集内容与目前用途

Robin 序列新生儿心肺多导；原始 EDF 与作者标注。

**未完全符合的原因：**新生儿不属于成人目标；EDF 头部与作者协议采样率相差 10 倍，必须显式使用已审计的作者时钟。

**可以研究的方向：**单独的新生儿域方法研究；不能并入成人 2,000 夜。

## 已有通道证据

| 模型输入 | 已核实的原始名称/类型 | 原生 Hz |
|---|---|---:|
| Flow | Nasal Pressure | 200（作者协议） |
| SpO2 | SpO2 Radical | 2（作者协议） |
| Thor | Thorax | 50（作者协议） |
| Abdo | Abdomen | 50（作者协议） |

这里只描述历史已核子集，不能推广到整个发布。模型始终是气流、SpO2、胸带、腹带四路；来源原生存储频率与统一重采样率不是一回事。

## 读取、时间轴、标签及去重

[逐来源详细说明与读取代码](../../experiment_ready/datasets/neonatal_robin/README.md)。旧文档中的历史准入数字须结合当前暂停状态解读。

训练完整门槛：32 Hz、80 秒四通道上下文、10 秒目标；至少 4 小时不重复有效监督、1,440 窗、输入覆盖 ≥80%、已知标签比例 ≥80%，并完成原件、时钟、模型读取和完整去重审查。专项外部评估可使用另外明确核验的子集，不能替代全库训练准入。

## 已有逐项结论

- **ALIAS_PREVIOUSLY_ADMITTED_NEONATAL_ROBIN**：Robin sequence neonatal dataset description says 19 whole-night recordings, with apnea/hypopnea/hypoxia/movement timestamps. ZIP directory confirms 19 EDF and 19 TXT annotation files. Nineteen recordings is not independently confirmed to mean nineteen unique infants; the neonatal population differs from adult OSA.

原始记录、别名依据、检查日期及证据文件路径均在 [metadata.json](metadata.json)；同一来源的镜像/版本不额外计原始夜。目录合并仅用于导航，并未完成波形或受试者去重。

## 后续处理

先明确本来源能支持的具体实验，再核对访问条件与文件清单。合法公开且有明确用途的部分模态数据也可抽样、适配并保留；只因缺少完整四通道或标签不再丢弃目录条目。已证实为重复、纯代码或无关资料的来源不反复下载。晋升完整类别必须附逐记录通过清单和完整证据。

[返回部分符合目录](../README.md) · [分类标准](../../catalog/two_tier/POLICY.md)

## 仓库中的实际文件

历史已发布文件现已按来源归入本目录的 `data/previous_publication/`，由 Git LFS 保存。原始文件与处理后的信号在路径和 [PAYLOADS.json](PAYLOADS.json) 中分别标明；同一内容继续复用原 LFS SHA256，不重复增加 sample。此次是归档位置整理，不代表重新通过波形质控或训练准入。旧路径保留以兼容历史读取器。
