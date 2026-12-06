# BMC CPAP machine therapy reports

归档：**部分符合／待核查**。本页保留此前的排除理由，不代表已经下载或能直接训练。

| 项目 | 当前记录 |
|---|---|
| 来源标识 | `PRIMARY-BMC_CPAP_25ET7Q91` |
| 条目类型 | `non_dataset_or_derivative_search_hit`；不是独立队列数量证明 |
| 尚缺条件 | 可能仅文档/衍生物/无关搜索命中，不能当作已取得的数据集 |
| 历史质量候选 | 0 条；不等于最终准入数量 |
| 当前最终准入 | 未通过完整终审，不计入 2,000 条严格目标 |
| 目录整理日期 | 2026-12-06；不是重新验证日期 |

## 来源与访问

- [来源入口 1](https://ieee-dataport.org/documents/bmc-cpap-machine-sleep-apnea-dataset)

许可与访问依据保存在 [metadata.json](metadata.json)。有入口或许可证名称不等于已经满足下载、培训或再分发条件。受限来源只保留说明及已有合法材料。

## 通道、标签、时间轴和可用性

目前没有为本条目签发完整模型准入。四通道、事件起止、信号时钟、有效时长、读取代码和训练集去重分别按下面的已有核查记录判断；没有原文件证据的字段保持未核实。来源名称、论文样本量或元数据关键词不能代替验证。

可能用途需在取得并核查原件后确认；仅代码、论文、特征表或无关命中保留为搜索审计，不算已收集的原始数据。

## 已有逐项结论

- **EXCLUDED_SUBSCRIPTION_REPORTS_AND_MISSING_OXIMETRY**：The ordinary official page was read successfully. It requires a DataPort subscription/login for files. The author describes nine consecutive therapy reports with overlapping trailing-day summaries, not nine native PSG nights; SpO2/ODI/respiratory-rate zeros reflect unavailable device measurement. No file access workaround, report-window count or waveform admission was made.
- **EXCLUDED_THERAPY_SUMMARIES_NO_OXIMETER_AND_SUBSCRIPTION_REQUIRED**：Official full landing HTML describes nine reports from one CPAP device and63 overlapping report/window summaries. Oxygen/ODI/respiration-rate zero fields are explicitly absent-sensor placeholders, not physiological zero measurements. The page requires login/subscription for files. No native waveform body downloaded or manual respiratory-event source established. Report windows are not63 original PSGs. Device serial and report subject-name strings are not republished.

原始记录、别名依据、检查日期及证据文件路径均在 [metadata.json](metadata.json)；同一来源的镜像/版本不额外计原始夜。目录合并仅用于导航，并未完成波形或受试者去重。

## 后续处理

先明确本来源能支持的具体实验，再核对访问条件与文件清单。合法公开且有明确用途的部分模态数据也可抽样、适配并保留；只因缺少完整四通道或标签不再丢弃目录条目。已证实为重复、纯代码或无关资料的来源不反复下载。晋升完整类别必须附逐记录通过清单和完整证据。

[返回部分符合目录](../README.md) · [分类标准](../../catalog/two_tier/POLICY.md)
