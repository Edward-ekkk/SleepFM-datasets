# FDU-HSH cohort in interpretable sleep-apnea assessment study

## 原件下载

[华山研究图表源数据工作簿（MOESM8）](<https://pmc-oa-opendata.s3.amazonaws.com/PMC12354915.1/41467_2025_62864_MOESM8_ESM.xlsx>)

34 个工作表含队列入排及实验结果。院内逐夜 PSG 和人工事件需另行申请，附件不能复跑原始波形模型。

[发布方说明](<https://www.nature.com/articles/s41467-025-62864-x>) · [项目文件清单或核查记录](<PUBLISHER_SUPPLEMENT.json>)

## 已取得的公开材料（2026-12-14）

华山医院的两批测试数据分别有 350 和 297 人。出版方公开的 34 页工作簿记录回顾组 327 人、前瞻组 265 人进入分析。两组分别有 21 人和 30 人因睡眠时长不足 4 小时排除，各有 2 人因未满 18 岁排除。这个图表把两组因缺通道排除的人数均列为 0。可以复算研究的入组流程；院内逐夜 PSG 和人工事件文件需另行申请。

[研究说明](https://doi.org/10.1038/s41467-025-62864-x) · [作者附件](https://pmc-oa-opendata.s3.amazonaws.com/PMC12354915.1/41467_2025_62864_MOESM8_ESM.xlsx) · [GitHub 原件](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/clinical-figure-tables-20261214/41467_2025_62864_MOESM8_ESM.xlsx) · [核验范围和文件身份](PUBLISHER_SUPPLEMENT.json) · [读取代码](../../catalog/two_tier/round079/read_publisher_files.py)

归档：**部分符合／待核查**。已核对作者公开附件，逐夜训练资格见下方记录。

| 项目 | 当前记录 |
|---|---|
| 来源标识 | `FDU_HSH_TRANSPARENT_AI_62864` |
| 条目类型 | `adapted_or_downloaded_dataset`；不是独立队列数量证明 |
| 尚缺条件 | 来源或模型适配证据未完成核查 |
| 历史质量候选 | 0 条；不等于最终准入数量 |
| 当前最终准入 | 未通过完整终审，不计入 2,000 条严格目标 |
| 目录整理日期 | 2026-12-06；不是重新验证日期 |

## 来源与访问

- [来源入口 1](https://www.nature.com/articles/s41467-025-62864-x)

许可与访问依据保存在 [metadata.json](metadata.json)。有入口或许可证名称不等于已经满足下载、培训或再分发条件。受限来源只保留说明及已有合法材料。

## 通道、标签、时间轴和可用性

目前没有为本条目签发完整模型准入。四通道、事件起止、信号时钟、有效时长、读取代码和训练集去重分别按下面的已有核查记录判断；没有原文件证据的字段保持未核实。来源名称、论文样本量或元数据关键词不能代替验证。

可能用途需在取得并核查原件后确认；仅代码、论文、特征表或无关命中保留为搜索审计，不算已收集的原始数据。

## 已有逐项结论

- **EXCLUDED_HOSPITAL_AUTHOR_REQUEST_AND_FORMAL_DUA_REQUIRED**：Primary publisher-indexed Data Availability explicitly states FDU-HSH sleep-study data are not publicly available and require author contact, institutional evaluation and formal hospital data-use agreements. This is outside application-free scope. SHHS/MESA/MrOS/CFS references in the paper are existing NSRR sources, not new original cohorts. No request, agreement, original file or restricted download performed. Native quartet/event schemas remain unverified.

原始记录、别名依据、检查日期及证据文件路径均在 [metadata.json](metadata.json)；同一来源的镜像/版本不额外计原始夜。目录合并仅用于导航，并未完成波形或受试者去重。

## 后续处理

先明确本来源能支持的具体实验，再核对访问条件与文件清单。合法公开且有明确用途的部分模态数据也可抽样、适配并保留；只因缺少完整四通道或标签不再丢弃目录条目。已证实为重复、纯代码或无关资料的来源不反复下载。晋升完整类别必须附逐记录通过清单和完整证据。

[返回部分符合目录](../README.md) · [分类标准](../../catalog/two_tier/POLICY.md)
