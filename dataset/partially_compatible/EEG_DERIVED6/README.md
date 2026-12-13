# Harmonised derived overnight EEG features across six PSG cohorts

归档：**部分符合／待核查**。本页保留此前的排除理由，不代表已经下载或能直接训练。

| 项目 | 当前记录 |
|---|---|
| 来源标识 | `EEG_DERIVED6` |
| 条目类型 | `reviewed_source`；不是独立队列数量证明 |
| 尚缺条件 | 来源或模型适配证据未完成核查 |
| 历史质量候选 | 0 条；不等于最终准入数量 |
| 当前最终准入 | 未通过完整终审，不计入 2,000 条严格目标 |
| 目录整理日期 | 2026-12-06；不是重新验证日期 |

## 来源与访问

- [来源入口 1](https://data.mendeley.com/datasets/tcsh9j9wgf/1)
- [来源入口 2](https://data.mendeley.com/datasets/tcsh9j9wgf/2)

许可与访问依据保存在 [metadata.json](metadata.json)。有入口或许可证名称不等于已经满足下载、培训或再分发条件。受限来源只保留说明及已有合法材料。

## 通道、标签、时间轴和可用性

目前没有为本条目签发完整模型准入。四通道、事件起止、信号时钟、有效时长、读取代码和训练集去重分别按下面的已有核查记录判断；没有原文件证据的字段保持未核实。来源名称、论文样本量或元数据关键词不能代替验证。

可能用途需在取得并核查原件后确认；仅代码、论文、特征表或无关命中保留为搜索审计，不算已收集的原始数据。

## 已有逐项结论

- **EXCLUDED_DERIVED_FEATURES_EXISTING_COHORTS**：Currentauthorlandingpage explicitlyexcludesrawsignals: sixcohortEEGfeatures andderivedmodelconcepts only.1293reportedsubjects and14.7millionwindows are notnew originalPSGacquisitions; knownPhysioNetcohorts reused.

原始记录、别名依据、检查日期及证据文件路径均在 [metadata.json](metadata.json)；同一来源的镜像/版本不额外计原始夜。目录合并仅用于导航，并未完成波形或受试者去重。

## 后续处理

先明确本来源能支持的具体实验，再核对访问条件与文件清单。合法公开且有明确用途的部分模态数据也可抽样、适配并保留；只因缺少完整四通道或标签不再丢弃目录条目。已证实为重复、纯代码或无关资料的来源不反复下载。晋升完整类别必须附逐记录通过清单和完整证据。

[返回部分符合目录](../README.md) · [分类标准](../../catalog/two_tier/POLICY.md)

## 哪些队列实际提供了呼吸事件

从作者第 2 版 ZIP 的目录定向读取受试者表和完整事件表，两个 CSV 均匹配包内 SHA-256 清单。全表共 210,196 行，包含觉醒、呼吸及 CAP 的不同类别。CAP 的 84 名受试者中，有 0 名在此表出现呼吸类事件。不能把六队列事件总量当作 CAP 的逐次暂停标签。各队列具体条数见分项表。[逐队列结果](../../catalog/two_tier/round061/README.md) · [作者发布的第 2 版](https://doi.org/10.17632/tcsh9j9wgf.2)

## MGH 的事件是否来自同一批原始记录

是。二次发布的 994 个 MGH 标识与官方公开训练分区全部对应，114,905 行呼吸事件在原始 200 Hz 网格上逐条对回，包括类别、起点、终点和重复次数。10 夜在两边均无呼吸类事件。该附件可交叉检查标注转换；作为新独立夜的贡献为 0。[逐项结果](../../catalog/two_tier/round063/README.md) · [作者第 2 版](https://doi.org/10.17632/tcsh9j9wgf.2)
