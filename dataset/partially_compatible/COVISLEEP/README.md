# COVISLEEP: A sleep dataset to investigate the impact of long-COVID on chronic insomnia.

归档：**部分符合／待核查**。本页保留此前的排除理由，不代表已经下载或能直接训练。

| 项目 | 当前记录 |
|---|---|
| 来源标识 | `COVISLEEP` |
| 条目类型 | `reviewed_source`；不是独立队列数量证明 |
| 尚缺条件 | 来源或模型适配证据未完成核查 |
| 历史质量候选 | 0 条；不等于最终准入数量 |
| 当前最终准入 | 未通过完整终审，不计入 2,000 条严格目标 |
| 目录整理日期 | 2026-12-06；不是重新验证日期 |

## 来源与访问

- [来源入口 1](https://zenodo.org/records/10527276)
- [来源入口 2](https://zenodo.org/doi/10.5281/zenodo.10527276)

许可与访问依据保存在 [metadata.json](metadata.json)。有入口或许可证名称不等于已经满足下载、培训或再分发条件。受限来源只保留说明及已有合法材料。

## 通道、标签、时间轴和可用性

目前没有为本条目签发完整模型准入。四通道、事件起止、信号时钟、有效时长、读取代码和训练集去重分别按下面的已有核查记录判断；没有原文件证据的字段保持未核实。来源名称、论文样本量或元数据关键词不能代替验证。

可能用途需在取得并核查原件后确认；仅代码、论文、特征表或无关命中保留为搜索审计，不算已收集的原始数据。

## 已有逐项结论

- **EXCLUDED_ALL_RELEASED_ANNOTATION_STREAMS_NO_RESPIRATORY_EVENT_REFERENCE**：All93nativeEDFheaders were reviewed:37have EDF annotation channels and56do not. All37annotation-channel originals now have complete member SHA256/CRC/header/TAL rechecks by an independent parser (16252775914bytes;107973TALentries). All annotations contain only timekeeping, with zero nonempty text and zero timekeeping-step error. The entire released annotationZIP is also verified and contains93non-checkpoint sleep-stage CSVs. No respiratory-event reference exists in these inspected released streams. This is not a claim of apnea-free physiology; quartet signal quality, waveform dedup and CURRENT windows were not validated, so no experiment admission.

原始记录、别名依据、检查日期及证据文件路径均在 [metadata.json](metadata.json)；同一来源的镜像/版本不额外计原始夜。目录合并仅用于导航，并未完成波形或受试者去重。

## 后续处理

先明确本来源能支持的具体实验，再核对访问条件与文件清单。合法公开且有明确用途的部分模态数据也可抽样、适配并保留；只因缺少完整四通道或标签不再丢弃目录条目。已证实为重复、纯代码或无关资料的来源不反复下载。晋升完整类别必须附逐记录通过清单和完整证据。

[返回部分符合目录](../README.md) · [分类标准](../../catalog/two_tier/POLICY.md)
