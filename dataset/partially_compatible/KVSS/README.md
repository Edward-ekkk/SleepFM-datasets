# Korea Video Sleep Study

## 原件下载

[作者图表源数据 ZIP（含事件时长及四份图例时间轴）](<https://pmc-oa-opendata.s3.amazonaws.com/PMC13396759.1/41467_2026_73915_MOESM4_ESM.zip>)

呼吸觉醒及暂停/低通气时长表没有可配对的夜编号和事件起点。四份分期与事件图例不带连续四路波形。整套临床原始记录需通过韩国 NIA 渠道取得。

[发布方说明](<https://doi.org/10.1038/s41467-026-73915-2>) · [项目文件清单或核查记录](<PUBLISHER_SUPPLEMENT.json>)

## 已取得的公开材料（2026-12-14）

作者的公开 ZIP 含呼吸觉醒（RA）和呼吸暂停／低通气（AH）两类时长，分别有 72,738 和 80,815 行正值。这张表没有每条事件的起点或可关联的夜编号。另有四份图例时间轴，分别含 832、815、803、847 个时段，可用于查看睡眠分期、体位和事件标记的关系。临床原始波形需经韩国 NIA 渠道取得。

[研究说明](https://doi.org/10.1038/s41467-026-73915-2) · [作者附件](https://pmc-oa-opendata.s3.amazonaws.com/PMC13396759.1/41467_2026_73915_MOESM4_ESM.zip) · [核验范围和文件身份](PUBLISHER_SUPPLEMENT.json) · [读取代码](../../catalog/two_tier/round079/read_publisher_files.py)

归档：**部分符合／待核查**。已核对作者公开附件，逐夜训练资格见下方记录。

| 项目 | 当前记录 |
|---|---|
| 来源标识 | `KVSS` |
| 条目类型 | `adapted_or_downloaded_dataset`；不是独立队列数量证明 |
| 尚缺条件 | 来源或模型适配证据未完成核查 |
| 历史质量候选 | 0 条；不等于最终准入数量 |
| 当前最终准入 | 未通过完整终审，不计入 2,000 条严格目标 |
| 目录整理日期 | 2026-12-06；不是重新验证日期 |

## 来源与访问

- [来源入口 1](https://www.nature.com/articles/s41467-026-73915-2)

许可与访问依据保存在 [metadata.json](metadata.json)。有入口或许可证名称不等于已经满足下载、培训或再分发条件。受限来源只保留说明及已有合法材料。

## 通道、标签、时间轴和可用性

目前没有为本条目签发完整模型准入。四通道、事件起止、信号时钟、有效时长、读取代码和训练集去重分别按下面的已有核查记录判断；没有原文件证据的字段保持未核实。来源名称、论文样本量或元数据关键词不能代替验证。

可能用途需在取得并核查原件后确认；仅代码、论文、特征表或无关命中保留为搜索审计，不算已收集的原始数据。

## 已有逐项结论

- **EXCLUDED_ORIGINALS_REQUIRE_NIA_CONTROLLED_ACCESS**：The primary paper describes 936 overnight cases with synchronized PSG and expert scoring. Its data availability statement requires controlled access approval through NIA AI Hub and data-use/security agreements for the clinical dataset. The paper and its code repository are open routes without an original PSG release. The related AI Hub 638 catalogue describes restricted MP4 and JSON; exact night-level overlap was not established.

原始记录、别名依据、检查日期及证据文件路径均在 [metadata.json](metadata.json)；同一来源的镜像/版本不额外计原始夜。目录合并仅用于导航，并未完成波形或受试者去重。

## 后续处理

先明确本来源能支持的具体实验，再核对访问条件与文件清单。合法公开且有明确用途的部分模态数据也可抽样、适配并保留；只因缺少完整四通道或标签不再丢弃目录条目。已证实为重复、纯代码或无关资料的来源不反复下载。晋升完整类别必须附逐记录通过清单和完整证据。

[返回部分符合目录](../README.md) · [分类标准](../../catalog/two_tier/POLICY.md)

## 采集和发布范围复核

韩国 KVSS 报告 936 名受试者、三个中心、同步红外视频和 PSG，并由认证技师评分。作者明确说明个体数据通过韩国 NIA AI Hub 受控申请；论文与训练代码可公开访问。按现有免申请口径严格新增 0。[作者的数据访问说明](https://doi.org/10.1038/s41467-026-73915-2)
