# Dataset for "The two fundamental shapes of sleep heart rate dynamics and their connection to mental health in college students"

归档：**部分符合／待核查**。本页保留此前的排除理由，不代表已经下载或能直接训练。

| 项目 | 当前记录 |
|---|---|
| 来源标识 | `LEMURS_SLEEP_HEART_RATE_SHAPES` |
| 条目类型 | `reviewed_source`；不是独立队列数量证明 |
| 尚缺条件 | 通道不齐或没有四通道发布证据 |
| 历史质量候选 | 0 条；不等于最终准入数量 |
| 当前最终准入 | 未通过完整终审，不计入 2,000 条严格目标 |
| 目录整理日期 | 2026-12-06；不是重新验证日期 |

## 来源与访问

- [来源入口 1](https://figshare.com/articles/dataset/Dataset_for_The_two_fundamental_shapes_of_sleep_heart_rate_dynamics_and_their_connection_to_mental_health_in_college_students_/25877302)
- [来源入口 2](https://figshare.com/articles/dataset/Dataset_for_The_two_fundamental_shapes_of_sleep_heart_rate_dynamics_and_their_connection_to_mental_health_in_college_students_/25877302/1)

许可与访问依据保存在 [metadata.json](metadata.json)。有入口或许可证名称不等于已经满足下载、培训或再分发条件。受限来源只保留说明及已有合法材料。

## 通道、标签、时间轴和可用性

目前没有为本条目签发完整模型准入。四通道、事件起止、信号时钟、有效时长、读取代码和训练集去重分别按下面的已有核查记录判断；没有原文件证据的字段保持未核实。来源名称、论文样本量或元数据关键词不能代替验证。

可能用途需在取得并核查原件后确认；仅代码、论文、特征表或无关命中保留为搜索审计，不算已收集的原始数据。

## 已有逐项结论

- **EXCLUDED_NATIVE_OURA_HEART_RATE_ONLY_NO_QUARTET_EVENTS**：Both complete files4766991bytes pass provider MD5; ZIP CRC and full native CSV parsing pass. Heart-rate CSV has20167rows/16columns:5-minute Oura estimates, plus30-value PAA summaries. Native vectors40-181values contain86372missing None entries, preserved;20167vector hashes distinct. Demography table15073rows/505pseudonyms is separate, not extra nights. Complete primary article confirms Oura Gen3 repeated measurements. No native Flow/SpO2/Thor/Abdo quartet or manual respiratory-event intervals; no person/baseline dedup or TimeBase admission. Individual cells not rehosted.

原始记录、别名依据、检查日期及证据文件路径均在 [metadata.json](metadata.json)；同一来源的镜像/版本不额外计原始夜。目录合并仅用于导航，并未完成波形或受试者去重。

## 后续处理

先明确本来源能支持的具体实验，再核对访问条件与文件清单。合法公开且有明确用途的部分模态数据也可抽样、适配并保留；只因缺少完整四通道或标签不再丢弃目录条目。已证实为重复、纯代码或无关资料的来源不反复下载。晋升完整类别必须附逐记录通过清单和完整证据。

[返回部分符合目录](../README.md) · [分类标准](../../catalog/two_tier/POLICY.md)
