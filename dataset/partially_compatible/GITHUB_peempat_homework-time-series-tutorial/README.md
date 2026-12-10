# Megawiz 居家睡眠监测教学数据

该课程项目提供 15 次居家睡眠监测的 EDF、设备容器和事件表。15 个目录能区分记录，受试者人数尚未独立确认。本项目共下载 46 个文件，全部与所核作者版本的文件大小和 Git 对象标识相符。[作者仓库与所核版本](https://github.com/peempat/homework-time-series-tutorial/tree/b8e20a5babcaa654092f70d15d89687a4edb87c2)

**模型用途**　数据含鼻压、胸部努力和血氧，缺少独立腹部努力通道。事件时段可定位，评分人员的资质及是否逐事件人工确认尚未证实。原生总睡眠时长缺失，无法直接验证标准整夜 AHI。设备容器与外置 EDF 的对照也有部分记录仍待厘清。目前列为部分符合来源。

**原件访问**　所核上游仓库和项目说明中未找到明确授予数据再分发权的许可。设备容器含患者和设备元数据，原件由作者入口提供。历史工作名为 `github_megawiz_hst_15`。[作者项目说明](https://github.com/peempat/homework-time-series-tutorial/blob/b8e20a5babcaa654092f70d15d89687a4edb87c2/README.md)

## 历史来源与核查依据


- [来源入口 1](https://github.com/peempat/homework-time-series-tutorial)

许可与访问依据保存在 [metadata.json](metadata.json)。有入口或许可证名称不等于已经满足下载、培训或再分发条件。受限来源只保留说明及已有合法材料。

## 通道、标签、时间轴和可用性

目前没有为本条目签发完整模型准入。四通道、事件起止、信号时钟、有效时长、读取代码和训练集去重分别按下面的已有核查记录判断；没有原文件证据的字段保持未核实。来源名称、论文样本量或元数据关键词不能代替验证。

可能用途需在取得并核查原件后确认；仅代码、论文、特征表或无关命中保留为搜索审计，不算已收集的原始数据。

## 已有逐项结论

- **ALIAS_MEGawiz_HST_ALREADY_REVIEWED_MISSING_ABDO**：Author README lists nine HST channels including nasal flow, thoracic effort and SaO2 but no abdominal effort. This is the previously reviewed Megawiz HST source, not a new cohort. No patient containers republished.

原始记录、别名依据、检查日期及证据文件路径均在 [metadata.json](metadata.json)；同一来源的镜像/版本不额外计原始夜。目录合并仅用于导航，并未完成波形或受试者去重。

## 后续处理

先明确本来源能支持的具体实验，再核对访问条件与文件清单。合法公开且有明确用途的部分模态数据也可抽样、适配并保留；只因缺少完整四通道或标签不再丢弃目录条目。已证实为重复、纯代码或无关资料的来源不反复下载。晋升完整类别必须附逐记录通过清单和完整证据。

[返回部分符合目录](../README.md) · [分类标准](../../catalog/two_tier/POLICY.md)
