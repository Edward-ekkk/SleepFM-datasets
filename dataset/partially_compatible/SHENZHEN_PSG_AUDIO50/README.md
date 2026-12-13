# 50 PSG and audio recordings for sleep apnea research, Shenzhen

归档：**部分符合／待核查**。本页保留此前的排除理由，不代表已经下载或能直接训练。

| 项目 | 当前记录 |
|---|---|
| 来源标识 | `SHENZHEN_PSG_AUDIO50` |
| 条目类型 | `reviewed_source`；不是独立队列数量证明 |
| 尚缺条件 | 包含别名/重复发布，不能计新增记录 |
| 历史质量候选 | 0 条；不等于最终准入数量 |
| 当前最终准入 | 未通过完整终审，不计入 2,000 条严格目标 |
| 目录整理日期 | 2026-12-06；不是重新验证日期 |

## 来源与访问

- [来源入口 1](https://doi.org/10.57760/sciencedb.19070)
- [来源入口 2](https://www.scidb.cn/detail?dataSetId=7b5f1df9c3d4435baa0ff2dbecf487d9)

许可与访问依据保存在 [metadata.json](metadata.json)。有入口或许可证名称不等于已经满足下载、培训或再分发条件。受限来源只保留说明及已有合法材料。

## 通道、标签、时间轴和可用性

目前没有为本条目签发完整模型准入。四通道、事件起止、信号时钟、有效时长、读取代码和训练集去重分别按下面的已有核查记录判断；没有原文件证据的字段保持未核实。来源名称、论文样本量或元数据关键词不能代替验证。

可能用途需在取得并核查原件后确认；仅代码、论文、特征表或无关命中保留为搜索审计，不算已收集的原始数据。

## 已有逐项结论

- **HOLD_DOCUMENTED_MISSING_THOR_ABDO**：The Data Records section describes retained oxygen saturation, heart rate, airflow (36 of 50), sleep stages, audio and event annotations. Thoracic and abdominal effort are not included in that retained-channel list. Therefore the documented release cannot satisfy the current four-channel input contract.
- **ALIAS_OF_SHENZHEN_PSG_AUDIO50**：Same exact public source URL as PRIMARY-SHENZHEN_PSG_AUDIO50. The current source assessment is: The Data Records section describes retained oxygen saturation, heart rate, airflow (36 of 50), sleep stages, audio and event annotations. Thoracic and abdominal effort are not included in that retained-channel list. Therefore the documented release cannot satisfy the current four-channel input contract.

原始记录、别名依据、检查日期及证据文件路径均在 [metadata.json](metadata.json)；同一来源的镜像/版本不额外计原始夜。目录合并仅用于导航，并未完成波形或受试者去重。

## 后续处理

先明确本来源能支持的具体实验，再核对访问条件与文件清单。合法公开且有明确用途的部分模态数据也可抽样、适配并保留；只因缺少完整四通道或标签不再丢弃目录条目。已证实为重复、纯代码或无关资料的来源不反复下载。晋升完整类别必须附逐记录通过清单和完整证据。

[返回部分符合目录](../README.md) · [分类标准](../../catalog/two_tier/POLICY.md)

## 腕带项目的公开衍生文件

作者在项目演示材料中把训练数据追溯到深圳 50 人 PSG 与音频队列。逐行读取的两份测试 CSV 分别有 37,710 和 28,065 个一秒采样点，列为秒、心率、血氧和二元标签。另一个编号的 JSON 有 86 条带起始时间和持续时间的事件。测试 CSV 缺气流及胸腹带，JSON 的记录编号与两份 CSV 不同。新增可验证独立夜数为 0。[公开项目固定版本](https://github.com/PraShantBhusal09/Sleep_Apnea_Monitoring_System-/tree/54d321396d5643d764a56a3c65e8a53593366f74) · [深圳源数据](https://doi.org/10.57760/sciencedb.19070) · [文件核查记录](../../catalog/two_tier/round036/files/open_file_audit.json)

## 为什么只有 36 人有气流

深圳市第二人民医院对 50 名患者用 Embla SDx 做整夜 PSG，并同步采集手机和录音笔音频。作者说明气流测量是在后续实验中增加的，最终 36 人有气流文件。余下 14 人属于按方案未提供气流，无法据此判断传感器在使用中掉线。公开的生理文件还包括血氧、心率和分期，发布清单没有独立胸带与腹带。[采集与文件说明](https://doi.org/10.1038/s41597-025-05583-8)

临床医生按 AASM 标准在 Embla RemLogic 中标注阻塞性、中枢性、混合性暂停及低通气。作者描述的 JSON 包含记录起点、觉醒区间及事件起点、持续时间和分期。此处依据来源说明判断可用条件；未重新下载新夜。该队列可支持气流、血氧、声音和人工事件的部分模态研究。[论文的数据结构](https://pmc.ncbi.nlm.nih.gov/articles/PMC12274427/) · [作者数据仓库](https://doi.org/10.57760/sciencedb.19070)
