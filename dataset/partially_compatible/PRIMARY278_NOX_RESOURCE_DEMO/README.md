# Nox Medical A1s and T3s example studies

## 原件下载

[A1s Mild 原始 ZIP](<https://noxmedical.com/wp-content/uploads/2023/05/Nox-PSG-1-Diagnostic-Nox-A1s-PSG-Mild_AHI-20230523T105730Z-001.zip>) · [A1s Severe 原始 ZIP](<https://noxmedical.com/wp-content/uploads/2023/05/Nox-PSG-2-Diagnostic-Nox-A1s-PSG-Severe_AHI-20230523T105726Z-001.zip>) · [设备资源页](<https://noxmedical.com/resources/>)

两个 A1s 演示包内，分别有 152 和 245 个标记区间同时覆盖鼻压、热敏、胸带、腹带和血氧。Severe 的标记来自临时表，最终评分版本未核准。按官方压缩包目录分段读取，逐件检查了 10 份通道文件及两个评分库。双气流比较时固定胸带、腹带及血氧，每次选一种气流。[逐通道校验和标记覆盖](../../catalog/two_tier/round084/nox_dual.json) · [复算方法](../../catalog/two_tier/round084/README.md)

归档：**部分符合／待核查**。本页已登记过往实际取得的读取材料。

| 项目 | 当前记录 |
|---|---|
| 来源标识 | `PRIMARY278_NOX_RESOURCE_DEMO` |
| 条目类型 | `adapted_or_downloaded_dataset`；不是独立队列数量证明 |
| 尚缺条件 | 来源或模型适配证据未完成核查 |
| 历史质量候选 | 0 条；不等于最终准入数量 |
| 当前最终准入 | 未通过完整终审，不计入 2,000 条严格目标 |
| 目录整理日期 | 2026-12-06；不是重新验证日期 |

## 来源与访问

- [来源入口 1](https://noxmedical.com/resources/)

许可与访问依据保存在 [metadata.json](metadata.json)。有入口或许可证名称不等于已经满足下载、培训或再分发条件。受限来源只保留说明及已有合法材料。

## 通道、标签、时间轴和可用性

目前没有为本条目签发完整模型准入。四通道、事件起止、信号时钟、有效时长、读取代码和训练集去重分别按下面的已有核查记录判断；没有原文件证据的字段保持未核实。来源名称、论文样本量或元数据关键词不能代替验证。

可能用途需在取得并核查原件后确认；仅代码、论文、特征表或无关命中保留为搜索审计，不算已收集的原始数据。

## 已有逐项结论

- **HOLD_RESEARCH_USE_AND_REFERENCE_PROVENANCE**：The A1s Mild archive contains recorded nasal pressure, thermal flow, SpO2, thorax and abdomen, with separate start offsets. Exported scoring metadata includes manual and automated respiratory rows. Scorer independence, study provenance and eligibility for research adaptations require further evidence. Keep demonstration files outside the experimental registry.

原始记录、别名依据、检查日期及证据文件路径均在 [metadata.json](metadata.json)；同一来源的镜像/版本不额外计原始夜。目录合并仅用于导航，并未完成波形或受试者去重。

## 后续处理

先明确本来源能支持的具体实验，再核对访问条件与文件清单。合法公开且有明确用途的部分模态数据也可抽样、适配并保留；只因缺少完整四通道或标签不再丢弃目录条目。已证实为重复、纯代码或无关资料的来源不反复下载。晋升完整类别必须附逐记录通过清单和完整证据。

[返回部分符合目录](../README.md) · [分类标准](../../catalog/two_tier/POLICY.md)

## 同夜配对及 T3s 双气流的适用范围

厂商明确说明常规 PSG 与 Nox SAS 两个演示包是在同一人、同一晚同步采集，由同一位具有 RPSGT 资格的技师人工评分，同时提供软件自动评分。两包应视作一份配对记录；原件目录均列鼻压、胸腹带、SpO₂ 与评分数据库。此说明仅适用于这对示例，不能移用于 A1s Mild 或 T3s。单列的 T3s 包明确同时含 raw pressure、thermistor、胸部、腹部及血氧；目录未证明其呼吸事件由谁、按何规则评分。本次均未做逐记录实验准入。[厂商评分说明](https://noxmedical.com/wp-content/uploads/2023/08/Nox-SAS-Comparison-Notes.docx.pdf) · [三个原包目录与文件名](../../catalog/two_tier/round041/nox_directories.json)

## 采集和发布范围复核

厂家列出的 9 个公开演示包均可匿名读取。逐包读取通道目录和评分数据库，区分 Nox 明确标记的 manual 与 automatic 评分键。A1s Mild、Severe 同一包内均找到鼻压、热敏、胸带、腹带和血氧，人工键下分别有 152、245 行正时长暂停或低通气标记。T3s Flow+Thermistor+Bruxism 同样有双气流和另外三路，34 条呼吸事件全部由自动键产生。同步 PSG/SAS 两包内的鼻压、胸带、腹带和血氧四份原始成员 SHA-256 全部相同。这些材料可以定位双气流设备和标注来源。评分者、最终评分版本、研究用途和训练集重叠仍待确认。现阶段归入部分符合，官方允许非商业下载，再分发和修改需书面许可。[厂商入口](https://noxmedical.com/resources/) · [使用说明](https://noxmedical.com/legal-disclaimer/) · [逐包计数与代码](../../catalog/two_tier/round071/README.md)

支持站另有成人呼吸监测教学集。相同厂商有不同发布入口，两批均无经终审核定的独立新夜。[支持站文件与去重结果](../NOX_PG_SUPPORT_EXAMPLES/README.md)
