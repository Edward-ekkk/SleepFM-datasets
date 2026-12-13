# A crosslinked eutectogel for ultrasensitive pressure and temperature monitoring from nostril airflow

## 原件下载

[实验图源数据 41467_2025_58631_MOESM9_ESM.xlsx](<https://pmc-oa-opendata.s3.amazonaws.com/PMC11978763.1/41467_2025_58631_MOESM9_ESM.xlsx>)

原工作簿含实验鼻气流压力与温度传感器的配对数值响应，可用于短时传感器分析。无整夜 PSG、独立胸腹带或人工临床事件。

[发布方说明](<https://doi.org/10.1038/s41467-025-58631-7>) · [项目文件清单或核查记录](<PUBLISHER_SUPPLEMENT.json>)

[从 GitHub 下载出版方原附件](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/respiratory-sensor-publisher-originals-20261214/41467_2025_58631_MOESM9_ESM.xlsx) · [出版方下载地址](https://pmc-oa-opendata.s3.amazonaws.com/PMC11978763.1/41467_2025_58631_MOESM9_ESM.xlsx) · [两份附件的校验回执](../../catalog/cloud_archive/downloads/sensor_supplements.json)。

## 能取得的材料

同一个贴在鼻孔下方的传感器以电容变化表示压力、以电阻变化表示温度。图 8a 有 6,024 个压力点和 6,048 个温度点，共有时间范围约 75.1 秒。作者实验有主动模仿的暂停和快慢呼吸。它适合比较传感器的响应，缺少睡眠中的人工呼吸暂停／低通气真值、血氧和双带。

论文补充图 S16 还提供 18 ℃、室温和 40 ℃ 下的数值，两路各有独立的时间列。图 8a 两路首时间相差约 28.9 毫秒且长度不同。读取器保留原始时间和顺序。S16 中有相等或回退的时间戳，不能当作连续均匀时钟。图 8b 是水滴台架试验。[读取代码](../../catalog/two_tier/round081/read_bimodal.py) · [逐条件点数与时间范围](../../catalog/two_tier/round081/bimodal_trace_summary.json)

[论文](https://doi.org/10.1038/s41467-025-58631-7) · [出版方原附件](https://pmc-oa-opendata.s3.amazonaws.com/PMC11978763.1/41467_2025_58631_MOESM9_ESM.xlsx) · [文件身份和署名](PUBLISHER_SUPPLEMENT.json)

归档：**部分符合／待核查**。本次已取得公开附件，原始临床记录的准入情况见上。

| 项目 | 当前记录 |
|---|---|
| 来源标识 | `PRIMARY277_EUTECTOGEL_SENSOR` |
| 条目类型 | `adapted_or_downloaded_dataset`；不是独立队列数量证明 |
| 尚缺条件 | 来源或模型适配证据未完成核查 |
| 历史质量候选 | 0 条；不等于最终准入数量 |
| 当前最终准入 | 未通过完整终审，不计入 2,000 条严格目标 |
| 目录整理日期 | 2026-12-06；不是重新验证日期 |

## 来源与访问

- [来源入口 1](https://pmc.ncbi.nlm.nih.gov/articles/PMC11978763/)

许可与访问依据保存在 [metadata.json](metadata.json)。有入口或许可证名称不等于已经满足下载、培训或再分发条件。受限来源只保留说明及已有合法材料。

## 通道、标签、时间轴和可用性

目前没有为本条目签发完整模型准入。四通道、事件起止、信号时钟、有效时长、读取代码和训练集去重分别按下面的已有核查记录判断；没有原文件证据的字段保持未核实。来源名称、论文样本量或元数据关键词不能代替验证。

可能用途需在取得并核查原件后确认；仅代码、论文、特征表或无关命中保留为搜索审计，不算已收集的原始数据。

## 已有逐项结论

- **STOP_OPEN_DEMONSTRATION_NO_VERIFIED_OXYGEN_EVENT_REFERENCE**：Open source-data workbook accompanies demonstrations of nostril pressure/temperature, chest, abdomen and pulse. Figure 9 and the data availability statement do not establish original complete PSG nights, matched measured SpO2, or expert event timings. Pulse rate is a different channel from oxygen saturation. Supplement link checked; no individual raw night met the preflight gate.

原始记录、别名依据、检查日期及证据文件路径均在 [metadata.json](metadata.json)；同一来源的镜像/版本不额外计原始夜。目录合并仅用于导航，并未完成波形或受试者去重。

## 后续处理

先明确本来源能支持的具体实验，再核对访问条件与文件清单。合法公开且有明确用途的部分模态数据也可抽样、适配并保留；只因缺少完整四通道或标签不再丢弃目录条目。已证实为重复、纯代码或无关资料的来源不反复下载。晋升完整类别必须附逐记录通过清单和完整证据。

[返回部分符合目录](../README.md) · [分类标准](../../catalog/two_tier/POLICY.md)
