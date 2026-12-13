# ASPEN wearable sleep recordings

## 原件下载

[G-ID001.dat 原始穿戴波形](<https://ndownloader.figshare.com/files/68077837>)

7 个发布编号中 6 组波形与头文件匹配。传感器含衣带形变、心电、加速度、皮温。配套临床 PSG 和人工呼吸事件未随该包公开。

[G-ID001.hea 配套记录头](<https://ndownloader.figshare.com/files/68077798>) · [Figshare 作者发布元数据](<https://api.figshare.com/v2/articles/33399838/versions/1>) · [发布方原始记录（可能需要浏览器打开）](<https://doi.org/10.6084/m9.figshare.33399838>) · [项目文件清单或核查记录](<ORIGINALS.json>)

**可用于穿戴设备信号质控。** 在 Figshare v1 的 7 个编号中，6 对 WFDB 记录头和波形通过完整校验，合计 59.80 小时。作者保留了部分传感器接触不良、调整设备和身体移动造成的干扰，未提供这些干扰的时间标记。正式的呼吸事件监督准入为 0 夜。[作者论文的采集与处理方法](https://doi.org/10.3390/sci8090233) · [公开原件](https://doi.org/10.6084/m9.figshare.33399838.v1)

| 发布编号 | 原头声明时长（小时） | 实际波形（小时） | 配对检查 | 下载 |
|---|---:|---:|---|---|
| G-ID001 | 9.86 | 9.86 | 通过 | [头](https://raw.githubusercontent.com/Edward-ekkk/SleepFM-datasets/verified-original-files-20261210-04/ASPEN_7/G-ID001.hea) · [波形](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/aspen-wearable-figshare-v1/G-ID001.dat) |
| G-ID002 | 8.17 | 8.17 | 通过 | [头](https://raw.githubusercontent.com/Edward-ekkk/SleepFM-datasets/verified-original-files-20261210-04/ASPEN_7/G-ID002.hea) · [波形](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/aspen-wearable-figshare-v1/G-ID002.dat) |
| G-ID003 | 8.31 | 8.31 | 通过 | [头](https://raw.githubusercontent.com/Edward-ekkk/SleepFM-datasets/verified-original-files-20261210-04/ASPEN_7/G-ID003.hea) · [波形](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/aspen-wearable-figshare-v1/G-ID003.dat) |
| G-ID004 | 8.96 | 8.96 | 通过 | [头](https://raw.githubusercontent.com/Edward-ekkk/SleepFM-datasets/verified-original-files-20261210-04/ASPEN_7/G-ID004.hea) · [波形](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/aspen-wearable-figshare-v1/G-ID004.dat) |
| G-ID005 | 12.46 | 11.46 | 与 007 的波形字节完全相同，与 005 头不符 | [头](https://raw.githubusercontent.com/Edward-ekkk/SleepFM-datasets/verified-original-files-20261210-04/ASPEN_7/G-ID005.hea) · [波形](https://raw.githubusercontent.com/Edward-ekkk/SleepFM-datasets/verified-original-files-20261210-04/ASPEN_7/G-ID005.dat) |
| G-ID006 | 13.04 | 13.04 | 通过 | [头](https://raw.githubusercontent.com/Edward-ekkk/SleepFM-datasets/verified-original-files-20261210-04/ASPEN_7/G-ID006.hea) · [波形](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/aspen-wearable-figshare-v1/G-ID006.dat) |
| G-ID007 | 11.46 | 11.46 | 通过 | [头](https://raw.githubusercontent.com/Edward-ekkk/SleepFM-datasets/verified-original-files-20261210-04/ASPEN_7/G-ID007.hea) · [波形](https://raw.githubusercontent.com/Edward-ekkk/SleepFM-datasets/verified-original-files-20261210-04/ASPEN_7/G-ID007.dat) |

**采集与信号。** 作者招募了 7 名已诊断睡眠呼吸暂停的成年男性，在阿德莱德的睡眠实验室同步使用 ASPEN 衣带和临床 PSG。衣带采集两路弹性位移、单导 ECG、三轴加速度和皮肤温度，发布帧率为 100 Hz。皮温为重采样数据。作者移除了首尾准备和拆卸段，保留中间的干扰。公开包不含配套 Compumedics PSG 或人工呼吸事件。两路位移的独立胸部与腹部位置未获文件证实，皮温也未测量气流。[大学资料与访问说明](https://doi.org/10.26183/j6by-k507)

**如何读取。** 下载表格中同一行的 `.hea` 和 `.dat`，保持发布文件名。运行 `python read_wfdb.py 下载目录 G-ID007` 核对完整字节、帧数、七列首样本和七列 WFDB 校验和。可用 `read_span(目录, "G-ID007", 0, 6000)` 读取首 60 秒的校准数值和物理单位。原头内部使用另一组文件名，导出信号列没有文字名称。读取器按文件列顺序和各列增益、基线换算，遇到不匹配的 005 将拒绝生成波形，避免把同一波形分配给两人。[读取代码](read_wfdb.py) · [逐条结果](../../catalog/two_tier/round053/pair_audit.json)

**归档与版本。** 本次补齐了 5 个 DAT 和 9 个作者说明文件，新增 243,624,464 字节。加上此前归档的 9 个原始路径，23 个文件名均可从 GitHub 匿名下载，合计 22 份不同内容。大学的同名 ZIP 在本次下载时返回 HTTP 403，其内部文件身份仍待核实。本页读取结论对应作者的 Figshare v1。原件按 CC BY 4.0 署名复用，保留作者字节。[全部 23 个文件、作者、许可与校验值](ORIGINALS.json) · [本次 Release](https://github.com/Edward-ekkk/SleepFM-datasets/releases/tag/aspen-wearable-figshare-v1) · [匿名回读结果](../../catalog/two_tier/round053/public_readback.json)

<!-- verified-originals-wave-4 -->
## 原件逐文件下载 · 第 4 批

9 个原始路径，对应 8 份不同内容，共 57,776,562 字节。所有下列 GitHub 地址都已完成匿名整件下载与 SHA-256 核验。

[逐文件校验回执](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-04/DIRECT_READBACK.json) · [带 SHA-256 的清单](../../catalog/cloud_archive/20261210/supplementary_originals.json)

G-ID005.dat 与 G-ID007.dat 在原发布中内容相同。保留原始命名和技术头，头声明的时长差异详见本来源已有核查记录。

Ben Brandwood et al. ASPEN wearable sleep recordings, Figshare v1, doi:10.6084/m9.figshare.33399838.v1. [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/) · [作者发布](https://doi.org/10.6084/m9.figshare.33399838.v1)

| 原文件 | 字节 | 作者发布 |
| --- | ---: | --- |
| [G-ID001.hea](https://raw.githubusercontent.com/Edward-ekkk/SleepFM-datasets/verified-original-files-20261210-04/ASPEN_7/G-ID001.hea) | 404 | [来源](https://ndownloader.figshare.com/files/68077798) |
| [G-ID002.hea](https://raw.githubusercontent.com/Edward-ekkk/SleepFM-datasets/verified-original-files-20261210-04/ASPEN_7/G-ID002.hea) | 394 | [来源](https://ndownloader.figshare.com/files/68077804) |
| [G-ID003.hea](https://raw.githubusercontent.com/Edward-ekkk/SleepFM-datasets/verified-original-files-20261210-04/ASPEN_7/G-ID003.hea) | 399 | [来源](https://ndownloader.figshare.com/files/68077810) |
| [G-ID004.hea](https://raw.githubusercontent.com/Edward-ekkk/SleepFM-datasets/verified-original-files-20261210-04/ASPEN_7/G-ID004.hea) | 403 | [来源](https://ndownloader.figshare.com/files/68077816) |
| [G-ID005.dat](https://raw.githubusercontent.com/Edward-ekkk/SleepFM-datasets/verified-original-files-20261210-04/ASPEN_7/G-ID005.dat) | 57,773,772 | [来源](https://ndownloader.figshare.com/files/68077858) |
| [G-ID005.hea](https://raw.githubusercontent.com/Edward-ekkk/SleepFM-datasets/verified-original-files-20261210-04/ASPEN_7/G-ID005.hea) | 394 | [来源](https://ndownloader.figshare.com/files/68077825) |
| [G-ID006.hea](https://raw.githubusercontent.com/Edward-ekkk/SleepFM-datasets/verified-original-files-20261210-04/ASPEN_7/G-ID006.hea) | 399 | [来源](https://ndownloader.figshare.com/files/68077831) |
| [G-ID007.dat](https://raw.githubusercontent.com/Edward-ekkk/SleepFM-datasets/verified-original-files-20261210-04/ASPEN_7/G-ID007.dat) | 57,773,772 | [来源](https://ndownloader.figshare.com/files/68077864) |
| [G-ID007.hea](https://raw.githubusercontent.com/Edward-ekkk/SleepFM-datasets/verified-original-files-20261210-04/ASPEN_7/G-ID007.hea) | 397 | [来源](https://ndownloader.figshare.com/files/68077834) |

<!-- end-verified-originals-wave-4 -->

归档：**部分符合／待核查**。本页保留此前的排除理由，不代表已经下载或能直接训练。

| 项目 | 当前记录 |
|---|---|
| 来源标识 | `ASPEN_7` |
| 条目类型 | `adapted_or_downloaded_dataset`；不是独立队列数量证明 |
| 尚缺条件 | 包含别名/重复发布，不能计新增记录 |
| 历史质量候选 | 0 条；不等于最终准入数量 |
| 当前最终准入 | 未通过完整终审，不计入 2,000 条严格目标 |
| 目录整理日期 | 2026-12-06；不是重新验证日期 |

## 来源与访问

- [来源入口 1](https://doi.org/10.6084/m9.figshare.33399838)

许可与访问依据保存在 [metadata.json](metadata.json)。有入口或许可证名称不等于已经满足下载、培训或再分发条件。受限来源只保留说明及已有合法材料。

## 通道、标签、时间轴和可用性

目前没有为本条目签发完整模型准入。四通道、事件起止、信号时钟、有效时长、读取代码和训练集去重分别按下面的已有核查记录判断；没有原文件证据的字段保持未核实。来源名称、论文样本量或元数据关键词不能代替验证。

可能用途需在取得并核查原件后确认；仅代码、论文、特征表或无关命中保留为搜索审计，不算已收集的原始数据。

## 已有逐项结论

- **EXCLUDED_NO_PSG_OR_ANNOTATIONS_AND_DUPLICATE_EXPORT**：Author DOI metadata explicitly describes seven wearable WFDB recordings with no annotations and no reference PSG in the deposit. This is the known ASPEN source under another repository DOI, not seven additional recordings.
- **EXCLUDED_NO_REFERENCE_PSG_OR_EVENT_ANNOTATIONS**：Primary ASPEN paper describes seven volunteers and links the already reviewed Figshare33399838 release. This is not a new source; prior all-seven-header proof and omission of reference PSG/event labels remain unresolved.

原始记录、别名依据、检查日期及证据文件路径均在 [metadata.json](metadata.json)；同一来源的镜像/版本不额外计原始夜。目录合并仅用于导航，并未完成波形或受试者去重。

## 后续处理

先明确本来源能支持的具体实验，再核对访问条件与文件清单。合法公开且有明确用途的部分模态数据也可抽样、适配并保留；只因缺少完整四通道或标签不再丢弃目录条目。已证实为重复、纯代码或无关资料的来源不反复下载。晋升完整类别必须附逐记录通过清单和完整证据。

[返回部分符合目录](../README.md) · [分类标准](../../catalog/two_tier/POLICY.md)
