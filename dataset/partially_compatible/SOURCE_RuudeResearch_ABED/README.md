# RuudeResearch/ABED

## 原件下载

[论文 Source Data（11 张 CSV 的 ZIP）](<https://pmc-oa-opendata.s3.amazonaws.com/PMC12999980.1/41467_2026_69163_MOESM4_ESM.zip>)

公开表含统计、事件区间及预测概率；作者另给经过预处理的测试样例。论文所用临床队列的整夜原始 PSG 不在两者之中。

[作者提供的预处理测试数据目录](<https://github.com/RuudeResearch/ABED/tree/main/test_data>) · [发布方说明](<https://github.com/RuudeResearch/ABED>)

**2026-12-13 已取得论文 Source Data。** 官方 ZIP 共 11 张 CSV。图 2a 的 1,617 行均有正时长，只涉及 MESA 的 4 名受试者。图 2c 的 63,817 行是类别与概率。这批表可用于理解作者的事件与 AHI 分析；其中没有配套 PSG 波形，不能生成新的四通道实验记录。[论文](https://doi.org/10.1038/s41467-026-69163-z) · [官方附件下载](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC12999980/supplementaryFiles) · [原件校验与队列分布](../../catalog/two_tier/round052/abed_source_data.json)

用 `python read_paper_figures.py 下载的文件.zip` 可直接读取 Europe PMC 附件整包，或传入解出的 Source Data ZIP。读取器校验原件并汇总计数。下方保留早先对作者 GitHub 示例的检查。[读取器](read_paper_figures.py)

归档：**部分符合／待核查**。本页保留此前的排除理由，不代表已经下载或能直接训练。

| 项目 | 当前记录 |
|---|---|
| 来源标识 | `SOURCE_RuudeResearch_ABED` |
| 条目类型 | `adapted_or_downloaded_dataset`；不是独立队列数量证明 |
| 尚缺条件 | 来源或模型适配证据未完成核查 |
| 历史质量候选 | 0 条；不等于最终准入数量 |
| 当前最终准入 | 未通过完整终审，不计入 2,000 条严格目标 |
| 目录整理日期 | 2026-12-06；不是重新验证日期 |

## 来源与访问

- [来源入口 1](https://github.com/RuudeResearch/ABED)

许可与访问依据保存在 [metadata.json](metadata.json)。有入口或许可证名称不等于已经满足下载、培训或再分发条件。受限来源只保留说明及已有合法材料。

## 通道、标签、时间轴和可用性

目前没有为本条目签发完整模型准入。四通道、事件起止、信号时钟、有效时长、读取代码和训练集去重分别按下面的已有核查记录判断；没有原文件证据的字段保持未核实。来源名称、论文样本量或元数据关键词不能代替验证。

可能用途需在取得并核查原件后确认；仅代码、论文、特征表或无关命中保留为搜索审计，不算已收集的原始数据。

## 已有逐项结论

- **HOLD_PREPROCESSED_EXAMPLE_NATIVE_SOURCE_UNRESOLVED**：Current author tree, README, preprocessing code and example CSV still establish a preprocessed 8 Hz example, not a separately identified native recording. Preprocessing transforms SpO2 and respiratory signals and adds arousal/wake probabilities. Prior full binary verification is retained; binaries were not downloaded again.
- **HOLD_PREPROCESSED_TEST_RECORD_UNRESOLVED_ORIGIN**：Complete36-entry code tree and all6test files6889231B checked against Git blobs. One7channel8Hz float32 record spans30750s, allfinite;4metadata rows denote event classes,124positive-duration intervals fit the stated length. It is already filtered/resampled, with derived arousal/wake probabilities. Native clocks, rawEDF, adult identity, manual annotation lineage and baseline uniqueness remain unverified. Complete paper source-data archive has11CSV tables of metrics/predictions/clinical summaries, not new originalPSGs. DREEM paper claims do not override independently inspected release schemas. No new cohort or training credit.

原始记录、别名依据、检查日期及证据文件路径均在 [metadata.json](metadata.json)；同一来源的镜像/版本不额外计原始夜。目录合并仅用于导航，并未完成波形或受试者去重。

## 后续处理

先明确本来源能支持的具体实验，再核对访问条件与文件清单。合法公开且有明确用途的部分模态数据也可抽样、适配并保留；只因缺少完整四通道或标签不再丢弃目录条目。已证实为重复、纯代码或无关资料的来源不反复下载。晋升完整类别必须附逐记录通过清单和完整证据。

[返回部分符合目录](../README.md) · [分类标准](../../catalog/two_tier/POLICY.md)

## 补充材料与原始采集条件

本次从 PMC 的另一个官方入口下载的 ZIP 与已登记原件 SHA-256 一致。容器中有 20 个以 .csv 结尾的条目，其中 9 个为 macOS 资源条目，实际仍为 11 张数据表。没有新增队列。 [已有原件校验](../../catalog/two_tier/round052/abed_source_data.json)
