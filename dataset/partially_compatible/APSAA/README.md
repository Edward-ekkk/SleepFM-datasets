# Audio-Polygraphy Dataset for Sleep Apnea Analysis

## [第 118 批核对](../../catalog/two_tier/round118/README.md)

重读 31 份既有窗口计划，确认 73,296 个监督窗口，其中 18,174 个阳性，按互不重叠的目标段计 203.60 小时。有 1 条涉及公开参考连续性缺口。[逐条监督与缺口清单](../../catalog/two_tier/round118/candidates.csv)按公开序号列出。窗口核对不替代完整的去重和来源质控。 本批未新增严格准入记录。

## [第 116 批核对](../../catalog/two_tier/round116/README.md)

本来源 31 条历史候选对应 31 组同键对照。用原时钟核对 186 个片段，原检索与双精度检索均找回，每段至少两路呼吸信号绝对相关大于 0.995。这项对照只验证相同记录能否被识别。 本批未新增严格准入记录。

## [第 107 批复核](../../catalog/two_tier/round107/README.md)

31 条历史候选的原比对回执已核对。30 条未见告警或缺口，1 条与 PSG-IPA 比较时有不可比时移，保留复核。本次未新增严格准入记录。

## [第 105 批候选与去重复核](../../catalog/two_tier/round105/README.md)

原有技术清单登记 32 条，其中 31 条进入历史质量候选。按每窗中央 10 秒计，共 73,296 个已知监督窗口，含 18,174 个阳性窗口，合计 203.6 小时。最短一条有 19,610 秒有效监督。该来源缺少脑电人工睡眠时长。呼吸事件窗口与整夜 AHI 评估分别核查。

这 31 条在三个历史训练参考范围均有完整批次回执。实际换用气流的复核结果见下方第 106 批。[历史批次覆盖](../../catalog/two_tier/round103/coverage.json) · [第 105 批分项进度](../../catalog/two_tier/round105/comparison_status.json) 本次严格新增 0 条。

## [第 92 批复核](../../catalog/two_tier/round092/README.md)

[同步方法论文](https://doi.org/10.1186/s13636-025-00410-9)的可用性段落提到需合理请求，同一作者的 [Zenodo 数据页](https://zenodo.org/records/14096541)当前元数据标为开放。匿名请求原 ZIP 第一个字节成功，报告总长 3,927,427,834 字节，与原先全包检查一致。本次只核验入口，未重下载，仍按既有 32 夜登记。原件保留作者链接。[接口核查](../../catalog/two_tier/round092/access.json)

## 原件下载

[作者完整 APSAA.zip](<https://zenodo.org/api/records/14096541/files/APSAA.zip/content>)

32 夜同步音频与呼吸监测，含鼻压、热敏、血氧、胸腹努力及人工事件文件。缺逐夜人工睡眠时长和发布方临床 AHI。

[发布方说明](<https://zenodo.org/records/14096541>) · [项目文件清单或核查记录](<../../experiment_ready/event2000_apsaa_b001/official_archive_validation.json>)

[作者完整 ZIP，3.93 GB](https://zenodo.org/records/14096541/files/APSAA.zip?download=1) · [原件校验](../../experiment_ready/event2000_apsaa_b001/official_archive_validation.json) · [二次分析代码与汇总表的 GitHub 镜像](https://github.com/Edward-ekkk/SleepFM-datasets/releases/tag/apsaa-temporal-compaction-software-v1.0.0)。公开转发整套临床数据须取得[作者书面同意](https://zenodo.org/records/14096541)。

<!-- task-usability-current -->
**用途排查（2026-12-07）：成人四通道及人工事件对照：已有限定条件模型实验。**

同夜鼻压/热敏窗口事件比较；无逐夜人工TST或临床AHI，记录时长指数不能称临床AHI。

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

归档：**部分符合／待核查**。本页保留此前的排除理由，不代表已经下载或能直接训练。

| 项目 | 当前记录 |
|---|---|
| 来源标识 | `APSAA` |
| 条目类型 | `adapted_or_downloaded_dataset`；不是独立队列数量证明 |
| 尚缺条件 | 已有数据/适配材料，最终完整准入未通过；包含别名/重复发布，不能计新增记录 |
| 历史质量候选 | 31 条；不等于最终准入数量 |
| 当前最终准入 | 未通过完整终审，不计入 2,000 条严格目标 |
| 目录整理日期 | 2026-12-06；不是重新验证日期 |

## 来源与访问

- [来源入口 1](https://zenodo.org/records/14096541)
- [来源入口 2](https://zenodo.org/records/22102106)
- [来源入口 3](https://zenodo.org/doi/10.5281/zenodo.14096541)

许可与访问依据保存在 [metadata.json](metadata.json)。有入口或许可证名称不等于已经满足下载、培训或再分发条件。受限来源只保留说明及已有合法材料。

## 采集内容与目前用途

西班牙 Jaén 的整夜呼吸多导与音频；鼻压和热敏可做同夜比较。

**未完全符合的原因：**已适配事件窗口；没有 EEG 人工睡眠时长，不能据此直接计算标准整夜 AHI。质量候选仍待训练准入终审。

**可以研究的方向：**鼻压/热敏的冻结模型配对评估、有效覆盖比较。

## 已有通道证据

| 模型输入 | 已核实的原始名称/类型 | 原生 Hz |
|---|---|---:|
| Flow | Flow_EG（鼻压力） | 50 |
| SpO2 | SpO2_EG | 3 |
| Thor | Thorax_EG | 50 |
| Abdo | Abdomen_EG | 50 |

这里只描述历史已核子集，不能推广到整个发布。模型始终是气流、SpO2、胸带、腹带四路；来源原生存储频率与统一重采样率不是一回事。

## 读取、时间轴、标签及去重

[逐来源详细说明与读取代码](../../experiment_ready/datasets/APSAA/README.md)。旧文档中的历史准入数字须结合当前暂停状态解读。

训练完整门槛：32 Hz、80 秒四通道上下文、10 秒目标；至少 4 小时不重复有效监督、1,440 窗、输入覆盖 ≥80%、已知标签比例 ≥80%，并完成原件、时钟、模型读取和完整去重审查。专项外部评估可使用另外明确核验的子集，不能替代全库训练准入。

## 已有逐项结论

- **TRAINING_V2_RESCREENED**：Historical one-window admission superseded. Current v2 source count=31; immutable record registry is authoritative; do not sum duplicate source worklist rows.
- **ALIAS_APSAA_ANALYSIS_CODE_AND_AGGREGATES_NO_NEW_ORIGINALS**：Official concept22102105/version22102106 has one34885B ZIP; full publisherMD5/independentSHA and all28member CRC checks pass. README explicitly excludes original audio, polygraphy, manual annotations,SpO2 and RMS caches and links existing APSAA source10.5281/zenodo.14096541. All5 resultCSV schemas checked: aggregate endpoints/detector/threshold summaries, not new waveform files. Author-detected acoustic intervals are algorithmic segments and are explicitly not PSG-scored apneas/hypopneas. Code was read, never executed. Existing APSAA31 admitted originals retained, no new count.

原始记录、别名依据、检查日期及证据文件路径均在 [metadata.json](metadata.json)；同一来源的镜像/版本不额外计原始夜。目录合并仅用于导航，并未完成波形或受试者去重。

## 后续处理

先明确本来源能支持的具体实验，再核对访问条件与文件清单。合法公开且有明确用途的部分模态数据也可抽样、适配并保留；只因缺少完整四通道或标签不再丢弃目录条目。已证实为重复、纯代码或无关资料的来源不反复下载。晋升完整类别必须附逐记录通过清单和完整证据。

[返回部分符合目录](../README.md) · [分类标准](../../catalog/two_tier/POLICY.md)

## 同夜双气流与血氧覆盖

西班牙哈恩 Dr. Sagaz 医院在 2021 年 9 月至 2022 年 4 月采集了 32 人各一夜的数据。研究排除了未成年人和正接受 CPAP 治疗者。每人都有鼻导管气流、口鼻热敏气流、胸带、腹带及指脉血氧。事件先由软件标记，再经人工复核。作传感器对照时，两次输入共用同夜胸带、腹带和血氧。[作者采集方法](https://doi.org/10.1186/s13636-025-00410-9) · [原始文件及研究使用条件](https://zenodo.org/records/14096541)

重新读取作者 ZIP 内 32 份血氧和对应的事件 CSV，逐夜复算监督窗。其中 31 夜通过质量门槛，共 73,296 个已知标签窗口。另一夜的 2,396 个候选窗中，血氧只允许保留 966 个，964 个有已知标签。两种气流都必须共用血氧，因此这一夜在现行规则下无法达到 80%。公开目录收录逐记录统计和读取代码。作者要求原始数据由官方入口下载。[逐夜统计](../../catalog/two_tier/round060/apsaa.jsonl) · [去重进度](../../catalog/two_tier/round060/README.md)

## 原始信号与跨库复核

在登记的 31 夜中，当前环境逐字节复现 29 夜的冻结四通道输入，并与 20 份荷兰文件复核。单列转换字节不一致的记录（20211107B、20220211B）。 [逐来源数字与读取代码](../../catalog/two_tier/round075/README.md)

## 原件可访问性与核验范围

复核两夜全部八个原始通道文件。两夜均仅腹带的 32 Hz 转换字节与归档不同，鼻压、血氧和胸带逐字节一致。屏蔽腹带后，40 对荷兰参考中的 40 对在冻结算法选出的时移没有触发连续支撑不足，0 对仍需核查。整夜四通道字节和受试者独立性仍分别登记。 [逐项核验](../../catalog/two_tier/round076/README.md)

## 四通道输入复原（2026-12-14）

本批从作者原始导联重新生成余下 2 夜的四通道输入，与冻结输入的 SHA-256 完全一致。历史质量子集 31 夜均已重现输入。新复核的 2 夜与 20 份荷兰参考共 40 对，在筛查产生的候选时移上没有达到相似阈值。完整训练集去重仍待补齐。 [逐文件散列与局部去重范围](../../catalog/two_tier/round079/README.md)

## 同夜换气流的去重对照

对作者一夜的鼻压、热敏和其余三条共 5 个原始文件逐个核对散列。换用另一种气流后，39 个十分钟片段的气流相关曲线都改变了，胸腹带的对应曲线保持一致。这一对照用于验证去重程序受传感器变更影响的范围，未产生新的独立记录。 [实验和复算代码](../../catalog/two_tier/round082/README.md)

## 2026-12-15 版本身份核对

[DataCite 关联记录](https://api.datacite.org/dois/10.5281/zenodo.14096541)将所登记的版本 10.5281/zenodo.14096541 标为 10.5281/zenodo.14096540 的一个版本。父 DOI 不单独计入新数据集或原始夜。[核查记录](../../catalog/two_tier/round087/discovery.json)

## 2026-12-15 首批五对参考比较

20211005C 与 SN1_SleepStages 的 801 个不同时移均未达到单路 0.95 上界。严格准入仍需连续有效片段与完整训练集去重。[补充计算和未决范围](../../catalog/two_tier/round088/README.md)

## [第 106 批复核](../../catalog/two_tier/round106/README.md)

训练实际换用热敏气流的 472 条均已复查，对 1,108 条历史候选共 522,976 对，未检出整段相同或达到复核阈值的峰。该范围含本来源进入历史候选的记录。公开来源之间仍有待核对照，继续保留在部分符合。
