# Synchronized overnight PSG-radar dataset for 60 participants

归档：**部分符合／待核查**。本页保留此前的排除理由，不代表已经下载或能直接训练。

| 项目 | 当前记录 |
|---|---|
| 来源标识 | `RADAR_PSG60` |
| 条目类型 | `reviewed_source`；不是独立队列数量证明 |
| 尚缺条件 | 通道不齐或没有四通道发布证据 |
| 历史质量候选 | 0 条；不等于最终准入数量 |
| 当前最终准入 | 未通过完整终审，不计入 2,000 条严格目标 |
| 目录整理日期 | 2026-12-06；不是重新验证日期 |

## 来源与访问

- [来源入口 1](https://www.nature.com/articles/s41597-026-08474-8)
- [来源入口 2](https://www.scidb.cn/detail?dataSetId=4d3cecbb86504334829bd31142a6732f)

许可与访问依据保存在 [metadata.json](metadata.json)。有入口或许可证名称不等于已经满足下载、培训或再分发条件。受限来源只保留说明及已有合法材料。

## 通道、标签、时间轴和可用性

目前没有为本条目签发完整模型准入。四通道、事件起止、信号时钟、有效时长、读取代码和训练集去重分别按下面的已有核查记录判断；没有原文件证据的字段保持未核实。来源名称、论文样本量或元数据关键词不能代替验证。

可能用途需在取得并核查原件后确认；仅代码、论文、特征表或无关命中保留为搜索审计，不算已收集的原始数据。

## 已有逐项结论

- **HOLD_PUBLISHED_REFERENCE_SCHEMA_MISSING_FLOW_SPO2**：Current publisher-indexed Data Records and Figure3 list Alice_Array fields ABD, HR, BR, SleepStage, EventsN, Events_name and Time_Compensated, plus radar arrays. The description does not establish release of native Flow or SpO2; no raw MAT files were downloaded this round. This is the existing ScienceDB010gz source. Earlier34 publisher-MD5 matches to Figshare remain prior evidence, not a new dedup calculation.

原始记录、别名依据、检查日期及证据文件路径均在 [metadata.json](metadata.json)；同一来源的镜像/版本不额外计原始夜。目录合并仅用于导航，并未完成波形或受试者去重。

## 后续处理

先明确本来源能支持的具体实验，再核对访问条件与文件清单。合法公开且有明确用途的部分模态数据也可抽样、适配并保留；只因缺少完整四通道或标签不再丢弃目录条目。已证实为重复、纯代码或无关资料的来源不反复下载。晋升完整类别必须附逐记录通过清单和完整证据。

[返回部分符合目录](../README.md) · [分类标准](../../catalog/two_tier/POLICY.md)

## 两个 ScienceDB 版本有多少不同文件

已在发布方文件目录核对 V1 和 V2。每版均有 60 份 MAT 和 4 份附件。两个版本的 64 组文件名、字节数和发布者 MD5 逐项相同，60 份 MAT 一版合计 38,588,132,286 字节。目录证据支持两个版本共计一套原件，本次没有再次整包下载。[版本清单](../../catalog/two_tier/round069/radar_version_inventory.json)

DataCite 摘要写到胸、腹努力；论文逐字段说明的 `Alice_Array` 明列 `ABD`（腹部努力）、心率、呼吸率、睡眠分期、事件、补偿后时间，另有雷达数据。独立胸带字段待核，不能从摘要推断所有 60 人均公开了两条带。公开文件结构也未列出原生气流和连续血氧，尚不满足当前四路输入。[发布者记录](https://doi.org/10.57760/sciencedb.010gz) · [字段说明和图 3](https://doi.org/10.1038/s41597-026-08474-8)
