# Sleep Time Series Data

<!-- verified-originals-wave-4 -->
## 原件逐文件下载 · 第 4 批

1 个原始路径，对应 1 份不同内容，共 17,135,517 字节。所有下列 GitHub 地址都已完成匿名整件下载与 SHA-256 核验。

[逐文件校验回执](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-04/DIRECT_READBACK.json) · [带 SHA-256 的清单](../../catalog/cloud_archive/20261210/supplementary_originals.json)

此 MAT 文件含作者提供的脑区时间序列，可供派生时序分析。

Juan Piccinini — Sleep Time Series Data, doi:10.6084/m9.figshare.20372172.v1 [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/) · [作者发布](https://figshare.com/articles/dataset/Sleep_Time_Series_Data/20372172/1)

| 原文件 | 字节 | 作者发布 |
| --- | ---: | --- |
| [Sleep_Data.mat](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-04/Sleep_Data.mat) | 17,135,517 | [来源](https://ndownloader.figshare.com/files/36414096) |

<!-- end-verified-originals-wave-4 -->

归档：**部分符合／待核查**。本页保留此前的排除理由，不代表已经下载或能直接训练。

| 项目 | 当前记录 |
|---|---|
| 来源标识 | `SLEEP_TIME_SERIES` |
| 条目类型 | `reviewed_source`；不是独立队列数量证明 |
| 尚缺条件 | 通道不齐或没有四通道发布证据 |
| 历史质量候选 | 0 条；不等于最终准入数量 |
| 当前最终准入 | 未通过完整终审，不计入 2,000 条严格目标 |
| 目录整理日期 | 2026-12-06；不是重新验证日期 |

## 来源与访问

- [来源入口 1](https://figshare.com/articles/dataset/Sleep_Time_Series_Data/20372172/1)

许可与访问依据保存在 [metadata.json](metadata.json)。有入口或许可证名称不等于已经满足下载、培训或再分发条件。受限来源只保留说明及已有合法材料。

## 通道、标签、时间轴和可用性

目前没有为本条目签发完整模型准入。四通道、事件起止、信号时钟、有效时长、读取代码和训练集去重分别按下面的已有核查记录判断；没有原文件证据的字段保持未核实。来源名称、论文样本量或元数据关键词不能代替验证。

可能用途需在取得并核查原件后确认；仅代码、论文、特征表或无关命中保留为搜索审计，不算已收集的原始数据。

## 已有逐项结论

- **EXCLUDED_BRAIN_TIMESERIES_NO_RESPIRATORY_QUARTET**：Complete MAT passed publisher MD5. Its only variables are SC(90x90), TS(72 cells of90-row time series), and subject_class(72 entries;18 each of four classes). The description concerns simultaneous fMRI/EEG; the released matrix file contains no separately identifiable Flow/SpO2/Thor/Abdo streams or respiratory-event intervals.

原始记录、别名依据、检查日期及证据文件路径均在 [metadata.json](metadata.json)；同一来源的镜像/版本不额外计原始夜。目录合并仅用于导航，并未完成波形或受试者去重。

## 后续处理

先明确本来源能支持的具体实验，再核对访问条件与文件清单。合法公开且有明确用途的部分模态数据也可抽样、适配并保留；只因缺少完整四通道或标签不再丢弃目录条目。已证实为重复、纯代码或无关资料的来源不反复下载。晋升完整类别必须附逐记录通过清单和完整证据。

[返回部分符合目录](../README.md) · [分类标准](../../catalog/two_tier/POLICY.md)
