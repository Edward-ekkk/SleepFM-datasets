# Scoring tools for infant respiratory inductive plethysmography

归档：**部分符合／待核查**。本页保留此前的排除理由，不代表已经下载或能直接训练。

| 项目 | 当前记录 |
|---|---|
| 来源标识 | `DRYAD_72DK5` |
| 条目类型 | `reviewed_source`；不是独立队列数量证明 |
| 尚缺条件 | 来源或模型适配证据未完成核查 |
| 历史质量候选 | 0 条；不等于最终准入数量 |
| 当前最终准入 | 未通过完整终审，不计入 2,000 条严格目标 |
| 目录整理日期 | 2026-12-06；不是重新验证日期 |

## 来源与访问

- [来源入口 1](https://datadryad.org/dataset/doi:10.5061/dryad.72dk5)

许可与访问依据保存在 [metadata.json](metadata.json)。有入口或许可证名称不等于已经满足下载、培训或再分发条件。受限来源只保留说明及已有合法材料。

## 通道、标签、时间轴和可用性

目前没有为本条目签发完整模型准入。四通道、事件起止、信号时钟、有效时长、读取代码和训练集去重分别按下面的已有核查记录判断；没有原文件证据的字段保持未核实。来源名称、论文样本量或元数据关键词不能代替验证。

可能用途需在取得并核查原件后确认；仅代码、论文、特征表或无关命中保留为搜索审计，不算已收集的原始数据。

## 已有逐项结论

- **EXCLUDED_PUBLISHER_DOCUMENTED_INFANT_POSTANESTHESIA_COHORT**：Complete current publisher metadata and single-file manifest reviewed: StudyData.zip1346006393B, publisher MD5ad446c03c47774eed826b7fffcf1f45d. Original/preprocessed MATLAB data and4 scorers documented for infants at risk of postoperative apnea. Population and protocol fail the frozen adult sleep-study scope. Archive not downloaded/native signals and event clocks not independently checked; no checksum/body-verification or absence-of-label claim.

原始记录、别名依据、检查日期及证据文件路径均在 [metadata.json](metadata.json)；同一来源的镜像/版本不额外计原始夜。目录合并仅用于导航，并未完成波形或受试者去重。

## 后续处理

先明确本来源能支持的具体实验，再核对访问条件与文件清单。合法公开且有明确用途的部分模态数据也可抽样、适配并保留；只因缺少完整四通道或标签不再丢弃目录条目。已证实为重复、纯代码或无关资料的来源不反复下载。晋升完整类别必须附逐记录通过清单和完整证据。

[返回部分符合目录](../README.md) · [分类标准](../../catalog/two_tier/POLICY.md)

## 原件可访问性与核验范围

公开说明给出婴儿术后胸腹 RIP、血氧及四名评分者。Dryad 与 DataCite 的许可同为 CC0。官方原包标为 1,346,006,393 字节；本次匿名网页入口返回 403，下载 API 返回 401，未取得或转存原件。保留来源链接和发布方 MD5。 [逐项核验](../../catalog/two_tier/round076/README.md)

## 补充材料与原始采集条件

期刊另有免申请下载的评分软件与示例原包。2 个预处理 MAT 各含 57,120 行、5 列，表头依次为时间、胸带、腹带、PPG、SpO₂。另 3 个 MAT 属于模拟参数、模型或界面设置。示例未给出鼻压或热敏，也未建立与 Dryad 整批原始记录的身份对应。适用于检查呼吸运动评分工具。 [期刊原包](https://pmc-oa-opendata.s3.amazonaws.com/PMC4517879.1/pone.0134182.s010.zip)
