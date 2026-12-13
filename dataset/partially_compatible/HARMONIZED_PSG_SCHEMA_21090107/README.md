# Polysomnography harmonization schemes: A multi-institutional sleep research resource

## 原件下载

[作者仓库 v1.0.0 的八队列通道映射 ZIP](<https://codeload.github.com/DLabAMC/Harmonized-PSG-Schema/zip/refs/tags/v1.0.0>)

6 份通道映射工作簿与示例脚本，可核训练队列的气流、血氧和胸腹带名称。包内没有患者信号或逐事件评分。

[发布方原始记录（可能需要浏览器打开）](<https://zenodo.org/records/21090107>) · [项目文件清单或核查记录](<SOURCE_DOWNLOAD.json>)

归档：**部分符合／待核查**。本页保留此前的排除理由，不代表已经下载或能直接训练。

| 项目 | 当前记录 |
|---|---|
| 来源标识 | `HARMONIZED_PSG_SCHEMA_21090107` |
| 条目类型 | `reviewed_source`；不是独立队列数量证明 |
| 尚缺条件 | 来源或模型适配证据未完成核查 |
| 历史质量候选 | 0 条；不等于最终准入数量 |
| 当前最终准入 | 未通过完整终审，不计入 2,000 条严格目标 |
| 目录整理日期 | 2026-12-06；不是重新验证日期 |

## 来源与访问

- [来源入口 1](https://zenodo.org/records/21090107)

许可与访问依据保存在 [metadata.json](metadata.json)。有入口或许可证名称不等于已经满足下载、培训或再分发条件。受限来源只保留说明及已有合法材料。

## 通道、标签、时间轴和可用性

目前没有为本条目签发完整模型准入。四通道、事件起止、信号时钟、有效时长、读取代码和训练集去重分别按下面的已有核查记录判断；没有原文件证据的字段保持未核实。来源名称、论文样本量或元数据关键词不能代替验证。

可能用途需在取得并核查原件后确认；仅代码、论文、特征表或无关命中保留为搜索审计，不算已收集的原始数据。

## 已有逐项结论

- **EXCLUDED_SCHEMA_AND_CODE_NO_ORIGINAL_RECORDINGS**：Fresh official record still exposes the149644-byte schema/software ZIP, MD5 2ddedc416c0c8ceb61ff4b5fb2c9bc2a. Primary paper explicitly excludes redistribution of the eight NSRR original cohorts. This is the previously checked schema release, not new PSG.

原始记录、别名依据、检查日期及证据文件路径均在 [metadata.json](metadata.json)；同一来源的镜像/版本不额外计原始夜。目录合并仅用于导航，并未完成波形或受试者去重。

## 后续处理

先明确本来源能支持的具体实验，再核对访问条件与文件清单。合法公开且有明确用途的部分模态数据也可抽样、适配并保留；只因缺少完整四通道或标签不再丢弃目录条目。已证实为重复、纯代码或无关资料的来源不反复下载。晋升完整类别必须附逐记录通过清单和完整证据。

[返回部分符合目录](../README.md) · [分类标准](../../catalog/two_tier/POLICY.md)

## 作者发布的原始对照表

已保存首尔团队 **v1.0.0** 的原始 ZIP，149,644 字节，保留 Apache-2.0 许可证。可直接用来核对训练参考库的气流、胸带、腹带和血氧字段。归档中有 6 份工作簿和示例代码，没有患者波形或人工事件时间。论文和两个 GitHub 地址都能指向同一组生理通道映射；59 行数据相同，备用地址仅第 1 行表头有文字差异。仅在 Zenodo 来源登记一次材料。[公开原件](data/Harmonized-PSG-Schema-v1.0.0.zip) · [来源及校验](SOURCE_DOWNLOAD.json) · [字段、原始采样率与读取方法](../../catalog/two_tier/round072/README.md)
