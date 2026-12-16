# Synchronized overnight PSG-radar dataset for 60 participants

## [第 117 批核对](../../catalog/two_tier/round117/README.md)

[登记说明](https://doi.org/10.57760/sciencedb.010gz)写有胸腹努力。核对同一 ScienceDB 记录的作者说明和两份 MATLAB 脚本，三份文件的 MD5 均与清单一致。公开说明列出了腹带，提取脚本在 PSG 侧使用 ABD、BR、HR、EventsN、SleepStage 和 Time_Compensated。现有公开证据不足以确认实测胸带、气流和血氧。暂不把雷达估计当作实测气流。本批没有逐个重读 60 个 MAT。[说明和脚本的下载地址、哈希及字段](../../catalog/two_tier/round117/radar.json) 本批未新增严格准入记录。

## 原件下载

[作者发布的 PolysomnographyDataset_912_d230426.mat](<https://ndownloader.figshare.com/files/62900329>)

ScienceDB 有60个同步雷达/PSG 参考 MAT；作者 Figshare 的34个已与其中的同名文件匹配。已核参考结构有腹带、分期和呼吸事件。实测气流、胸带与血氧仍待证实。

[同一文件在 ScienceDB 的地址](<https://china.scidb.cn/download?fileId=fb4c98cd2dd221cf0ba2f1d44ea0c29d>) · [发布方说明](<https://www.scidb.cn/detail?dataSetId=4d3cecbb86504334829bd31142a6732f>) · [项目文件清单或核查记录](<../../catalog/two_tier/round080/radar_downloads.json>)

[逐文件选择 ScienceDB、Figshare 或已有 GitHub 镜像](../../catalog/cloud_archive/downloads/radar.md)。

[60 个 MAT 的作者下载地址、大小与 MD5](../../catalog/two_tier/round080/radar_downloads.json) · [GitHub 已镜像的一份 MAT](https://github.com/Edward-ekkk/SleepFM-datasets/releases/tag/psg-radar-reference-20261214)。两版 60 个原件的名称、大小及发布方 MD5 逐个相同，一版共 38.59 GB。

**部分符合。** 韩国的接触式 PSG 与非接触雷达同步采集。ScienceDB 的 V1 清单有 60 个原始 MAT，共 38.59 GB。Figshare 的 V1 当前逐文件清单有 34 个 MAT，34 个均能按文件名、字节数、发布方 MD5 对上 ScienceDB。仓储简介提到 35 人；这里按实际文件清单登记，两处合计仍为 60 个 MAT。 [ScienceDB](https://www.scidb.cn/detail?dataSetId=4d3cecbb86504334829bd31142a6732f) · [Figshare](https://doi.org/10.6084/m9.figshare.31771096.v1) · [60 个原件逐文件下载](../../catalog/two_tier/round080/radar_downloads.json)

作者发布的参考数据结构提供腹带、心率、呼吸率、睡眠分期、呼吸事件和校正时间。取回一份完整 MAT 后，读到同一时间轴上 182,900 个点，约 5.08 小时，时间严格递增，中位间隔约 0.1 秒。简化事件码 0、1、2 分别表示正常、低通气、暂停。这个参考结构里缺少实测气流、胸带和血氧，雷达运动不能代替这些输入。原始事件名使用 MATLAB 特有对象，所附 Python 读取代码只解码作者简化标签，样点数不能当作事件数。 [抽查原件](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/psg-radar-reference-20261214/PolysomnographyDataset_912_d230426.mat) · [可复用读取代码](../../catalog/two_tier/round080/read_radar_reference.py) · [读出字段](../../catalog/two_tier/round080/reference_schema.json)

归档：**部分符合／待核查**。已取得本页所列完整原件并核实它能提供的模型输入。

| 项目 | 当前记录 |
|---|---|
| 来源标识 | `RADAR_PSG60` |
| 条目类型 | `adapted_or_downloaded_dataset`；不是独立队列数量证明 |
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
