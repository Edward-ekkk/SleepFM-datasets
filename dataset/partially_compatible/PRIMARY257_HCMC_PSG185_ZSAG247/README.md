# Multimodal respiratory event detection leveraging signal complementarity under intermittent SpO₂ loss

## 原件下载

[作者补充材料 supplementary_zsag247.docx](<https://pmc-oa-opendata.s3.amazonaws.com/PMC13855187.1/supplementary_zsag247.docx>)

公开附件含9张表，汇总血氧质量和呼吸事件相关统计。临床逐夜 PSG 需申请，表格不含连续波形和逐事件时间轴。

[发布方原始记录（可能需要浏览器打开）](<https://doi.org/10.1093/sleep/zsag247>) · [项目文件清单或核查记录](<PUBLISHER_SUPPLEMENT.json>)

## 已取得的公开材料（2026-12-14）

作者将血氧平线、异常值及突然中断纳入低质量判据，留出集 27,193 个 30 秒时段中有 8,351 个被标记为低质量（30.7%）。作者表中 50,891 个可分析事件里，29,859 个的最低血氧出现在事件结束后的下一个时段（58.7%）。这些汇总说明按照事件结束的时段即时查找血氧最低点会漏掉部分反应。公开附件有 9 张表，逐夜原始 PSG 需申请，暂时无法用这批资料实测 TimeBase 在掉线时的表现。

[研究说明](https://doi.org/10.1093/sleep/zsag247) · [作者附件](https://pmc-oa-opendata.s3.amazonaws.com/PMC13855187.1/supplementary_zsag247.docx) · [GitHub 原件](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/clinical-figure-tables-20261214/supplementary_zsag247.docx) · [核验范围和文件身份](PUBLISHER_SUPPLEMENT.json) · [读取代码](../../catalog/two_tier/round079/read_publisher_files.py)

归档：**部分符合／待核查**。已核对作者公开附件，逐夜训练资格见下方记录。

| 项目 | 当前记录 |
|---|---|
| 来源标识 | `PRIMARY257_HCMC_PSG185_ZSAG247` |
| 条目类型 | `adapted_or_downloaded_dataset`；不是独立队列数量证明 |
| 尚缺条件 | 来源或模型适配证据未完成核查 |
| 历史质量候选 | 0 条；不等于最终准入数量 |
| 当前最终准入 | 未通过完整终审，不计入 2,000 条严格目标 |
| 目录整理日期 | 2026-12-06；不是重新验证日期 |

## 来源与访问

- [来源入口 1](https://academic.oup.com/sleep/advance-article/doi/10.1093/sleep/zsag247/8817199)

许可与访问依据保存在 [metadata.json](metadata.json)。有入口或许可证名称不等于已经满足下载、培训或再分发条件。受限来源只保留说明及已有合法材料。

## 通道、标签、时间轴和可用性

目前没有为本条目签发完整模型准入。四通道、事件起止、信号时钟、有效时长、读取代码和训练集去重分别按下面的已有核查记录判断；没有原文件证据的字段保持未核实。来源名称、论文样本量或元数据关键词不能代替验证。

可能用途需在取得并核查原件后确认；仅代码、论文、特征表或无关命中保留为搜索审计，不算已收集的原始数据。

## 已有逐项结论

- **EXCLUDED_ORIGINALS_REQUIRE_QUALIFIED_INVESTIGATOR_REQUEST**：The primary study describes 185 adults and respiratory-event scoring by trained technologists. Its Data availability section explicitly withholds public access and says qualified investigators may request data from the corresponding author. This publication does not provide an authorized public native waveform and label release.

原始记录、别名依据、检查日期及证据文件路径均在 [metadata.json](metadata.json)；同一来源的镜像/版本不额外计原始夜。目录合并仅用于导航，并未完成波形或受试者去重。

## 后续处理

先明确本来源能支持的具体实验，再核对访问条件与文件清单。合法公开且有明确用途的部分模态数据也可抽样、适配并保留；只因缺少完整四通道或标签不再丢弃目录条目。已证实为重复、纯代码或无关资料的来源不反复下载。晋升完整类别必须附逐记录通过清单和完整证据。

[返回部分符合目录](../README.md) · [分类标准](../../catalog/two_tier/POLICY.md)
