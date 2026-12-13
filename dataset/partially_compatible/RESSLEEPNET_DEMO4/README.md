# ResSleepNet four public MAT examples

## 原件下载

[苏州演示记录 suzhou-sleep-0001.mat](<https://raw.githubusercontent.com/zhuangzx1127/ResSleepNet/9fcfda7d7d71efbb1c71486c4a3827e69473a703/data/suzhou-sleep-0001.mat>)

作者公开4份单通道演示 MAT，无法支持四通道人工呼吸事件监督。另有图表和分期预测工作簿；完整临床队列需机构及伦理审核并签订协议。

[作者目录中的全部演示 MAT](<https://github.com/zhuangzx1127/ResSleepNet/tree/9fcfda7d7d71efbb1c71486c4a3827e69473a703/data>) · [作者工作簿 ZIP](<https://pmc-oa-opendata.s3.amazonaws.com/PMC12546746.1/41467_2025_64340_MOESM8_ESM.zip>) · [发布方说明](<https://github.com/zhuangzx1127/ResSleepNet>) · [项目文件清单或核查记录](<PUBLISHER_SUPPLEMENT.json>)

## 已取得的公开材料（2026-12-14）

研究公开包列出四份科学工作簿，涉及研究图表、逐时段分期及预测、实时分期和注意力权重。已核对 ZIP 中央目录，并取回第一份工作簿的完整 6,639,817 字节，核实 CRC、SHA-256 和 9 个工作表。其余三份本次只核对目录。既有四个 MAT 演示文件为单通道，完整临床原件获取受限。

[研究说明](https://doi.org/10.1038/s41467-025-64340-y) · [作者附件](https://pmc-oa-opendata.s3.amazonaws.com/PMC12546746.1/41467_2025_64340_MOESM8_ESM.zip) · [核验范围和文件身份](PUBLISHER_SUPPLEMENT.json) · [读取代码](../../catalog/two_tier/round079/read_publisher_files.py)

归档：**部分符合／待核查**。已核对作者公开附件，逐夜训练资格见下方记录。

| 项目 | 当前记录 |
|---|---|
| 来源标识 | `RESSLEEPNET_DEMO4` |
| 条目类型 | `adapted_or_downloaded_dataset`；不是独立队列数量证明 |
| 尚缺条件 | 没有合适的精确人工呼吸事件标签 |
| 历史质量候选 | 0 条；不等于最终准入数量 |
| 当前最终准入 | 未通过完整终审，不计入 2,000 条严格目标 |
| 目录整理日期 | 2026-12-06；不是重新验证日期 |

## 来源与访问

- [来源入口 1](https://github.com/zhuangzx1127/ResSleepNet)

许可与访问依据保存在 [metadata.json](metadata.json)。有入口或许可证名称不等于已经满足下载、培训或再分发条件。受限来源只保留说明及已有合法材料。

## 通道、标签、时间轴和可用性

目前没有为本条目签发完整模型准入。四通道、事件起止、信号时钟、有效时长、读取代码和训练集去重分别按下面的已有核查记录判断；没有原文件证据的字段保持未核实。来源名称、论文样本量或元数据关键词不能代替验证。

可能用途需在取得并核查原件后确认；仅代码、论文、特征表或无关命中保留为搜索审计，不算已收集的原始数据。

## 已有逐项结论

- **EXCLUDED_ALL4_FILES_SINGLE_SIGNAL_NO_EVENT_INTERVALS**：The primary paper10.1038/s41467-025-64340-y states full ClinSuZhou/ClinHuaiAn/ClinRadar recordings require institutional/ethical review and an agreement. The small GitHub sample is the previously checked release; source-data tables and benchmark cohort sizes are not new original recordings.

原始记录、别名依据、检查日期及证据文件路径均在 [metadata.json](metadata.json)；同一来源的镜像/版本不额外计原始夜。目录合并仅用于导航，并未完成波形或受试者去重。

## 后续处理

先明确本来源能支持的具体实验，再核对访问条件与文件清单。合法公开且有明确用途的部分模态数据也可抽样、适配并保留；只因缺少完整四通道或标签不再丢弃目录条目。已证实为重复、纯代码或无关资料的来源不反复下载。晋升完整类别必须附逐记录通过清单和完整证据。

[返回部分符合目录](../README.md) · [分类标准](../../catalog/two_tier/POLICY.md)
