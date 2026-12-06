# USRP Respiratory Data

归档：**部分符合／待核查**。本页保留此前的排除理由，不代表已经下载或能直接训练。

| 项目 | 当前记录 |
|---|---|
| 来源标识 | `USRP_RESPIRATORY_19235325` |
| 条目类型 | `reviewed_source`；不是独立队列数量证明 |
| 尚缺条件 | 通道不齐或没有四通道发布证据 |
| 历史质量候选 | 0 条；不等于最终准入数量 |
| 当前最终准入 | 未通过完整终审，不计入 2,000 条严格目标 |
| 目录整理日期 | 2026-12-06；不是重新验证日期 |

## 来源与访问

- [来源入口 1](https://zenodo.org/records/19235325)
- [来源入口 2](https://zenodo.org/doi/10.5281/zenodo.19235325)

许可与访问依据保存在 [metadata.json](metadata.json)。有入口或许可证名称不等于已经满足下载、培训或再分发条件。受限来源只保留说明及已有合法材料。

## 通道、标签、时间轴和可用性

目前没有为本条目签发完整模型准入。四通道、事件起止、信号时钟、有效时长、读取代码和训练集去重分别按下面的已有核查记录判断；没有原文件证据的字段保持未核实。来源名称、论文样本量或元数据关键词不能代替验证。

可能用途需在取得并核查原件后确认；仅代码、论文、特征表或无关命中保留为搜索审计，不算已收集的原始数据。

## 已有逐项结论

- **EXCLUDED_RF_TENSECOND_CONTROLLED_BREATHING_SAMPLES**：Official metadata describes five healthy participants, USRP RF sensing with a single respiration belt, 10-second samples and processed CSI feature CSVs. The 32850 samples and 225 experimental recordings are not original overnight respiratory quartet records with clinical respiratory-event references.
- **EXCLUDED_TEN_SECOND_RF_TRIALS_NO_OVERNIGHT_QUARTET_EVENTS**：Official old-version metadata followed to current open CC-BY4 version19235325; not classified as currently access-restricted. Complete1084292-byte README PDF passes provider MD5/size; text on all10pages read. Five healthy volunteers, USRPX310 RF and reference respiration belt,3orientations/3instructed breathing patterns/5trials:225ten-second trials. Stated32850 processed CSV rows are derived representations, not original nights. No full-night native Flow/SpO2/Thor/Abdo quartet or manually scored PSG event intervals.162542694-byte ZIP inventoried but not downloaded; no CSV/waveform/person/baseline dedup claimed.

原始记录、别名依据、检查日期及证据文件路径均在 [metadata.json](metadata.json)；同一来源的镜像/版本不额外计原始夜。目录合并仅用于导航，并未完成波形或受试者去重。

## 后续处理

先明确本来源能支持的具体实验，再核对访问条件与文件清单。合法公开且有明确用途的部分模态数据也可抽样、适配并保留；只因缺少完整四通道或标签不再丢弃目录条目。已证实为重复、纯代码或无关资料的来源不反复下载。晋升完整类别必须附逐记录通过清单和完整证据。

[返回部分符合目录](../README.md) · [分类标准](../../catalog/two_tier/POLICY.md)
