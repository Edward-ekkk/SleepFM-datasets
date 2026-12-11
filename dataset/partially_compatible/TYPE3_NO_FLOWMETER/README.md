# Dataset related to the article "Validation of a new wearable device for type 3 sleep test without flowmeter" 2021

归档：**部分符合／待核查**。本页保留此前的排除理由，不代表已经下载或能直接训练。

| 项目 | 当前记录 |
|---|---|
| 来源标识 | `TYPE3_NO_FLOWMETER` |
| 条目类型 | `reviewed_source`；不是独立队列数量证明 |
| 尚缺条件 | 访问或资质条件未满足 |
| 历史质量候选 | 0 条；不等于最终准入数量 |
| 当前最终准入 | 未通过完整终审，不计入 2,000 条严格目标 |
| 目录整理日期 | 2026-12-06；不是重新验证日期 |

## 来源与访问

- [来源入口 1](https://zenodo.org/record/5840886)

许可与访问依据保存在 [metadata.json](metadata.json)。有入口或许可证名称不等于已经满足下载、培训或再分发条件。受限来源只保留说明及已有合法材料。

## 通道、标签、时间轴和可用性

目前没有为本条目签发完整模型准入。四通道、事件起止、信号时钟、有效时长、读取代码和训练集去重分别按下面的已有核查记录判断；没有原文件证据的字段保持未核实。来源名称、论文样本量或元数据关键词不能代替验证。

可能用途需在取得并核查原件后确认；仅代码、论文、特征表或无关命中保留为搜索审计，不算已收集的原始数据。

## 已有逐项结论

- **EXCLUDED_RESTRICTED_VALIDATION_RELEASE**：Official API reports restricted access and no downloadable files. The40 patients and580 evaluation periods in the article do not establish public original records.

原始记录、别名依据、检查日期及证据文件路径均在 [metadata.json](metadata.json)；同一来源的镜像/版本不额外计原始夜。目录合并仅用于导航，并未完成波形或受试者去重。

## 后续处理

先明确本来源能支持的具体实验，再核对访问条件与文件清单。合法公开且有明确用途的部分模态数据也可抽样、适配并保留；只因缺少完整四通道或标签不再丢弃目录条目。已证实为重复、纯代码或无关资料的来源不反复下载。晋升完整类别必须附逐记录通过清单和完整证据。

[返回部分符合目录](../README.md) · [分类标准](../../catalog/two_tier/POLICY.md)

## 能直接下载的五份呼吸信号质量示例

研究中受试者同夜在家佩戴 SOMNOtouch RESP 和 X10X/Y。参考设备有鼻导管、胸腹传感器及指脉氧；衣服用三条呼吸应变传感器记录胸部、剑突和腹部运动。软件先标记呼吸事件，再由两名操作人员确认。专家对两台设备的呼吸总和信号分级，每半小时选取 8 分钟评估可读性。评分对象和模型的呼吸事件标签不同。[期刊方法](https://doi.org/10.1371/journal.pone.0249470)

S1 至 S5 是五个等级的原版 Word 附图。每份内含一张 PNG，五份均已完整下载并校验，共 657,659 字节。图中给出的等级可用于讨论什么样的信号仍可判读，没有发布同夜四通道数值、逐秒故障或人工事件时间表。从仓库根目录运行 `python dataset/scripts/fetch_source_originals.py dataset/partially_compatible/TYPE3_NO_FLOWMETER` 可按校验值取得附图。[分级和下载清单](ORIGINALS_SOURCE_DOWNLOAD.json)

Zenodo 5840885 是概念 DOI，5840886 是其当前发布版本，二者返回同一条受限记录。两个历史入口共对应一个来源，独立实验夜新增 0。[旧入口](../PRIMARY-FLOWMETER_FREE_5840885/README.md) · [发布方回执](../../catalog/two_tier/round045/quality_grades_and_identity.json)
