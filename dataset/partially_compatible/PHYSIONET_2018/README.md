# PhysioNet Challenge 2018

## [第 118 批核对](../../catalog/two_tier/round118/README.md)

重读 978 份既有窗口计划，确认 2,310,250 个监督窗口，其中 212,215 个阳性，按互不重叠的目标段计 6,417.36 小时。有 9 份只含阴性监督窗口。有 41 条涉及公开参考连续性缺口。另有 5 条只涉及此前的数值告警，详见[精度复核](../../catalog/two_tier/round115/README.md)。[逐条监督与缺口清单](../../catalog/two_tier/round118/candidates.csv)按公开序号列出。窗口核对不替代完整的去重和来源质控。 本批未新增严格准入记录。

## [第 116 批核对](../../catalog/two_tier/round116/README.md)

本来源 978 条历史候选对应 978 组同键对照。用原时钟核对 5868 个片段，原检索与双精度检索均找回，每段至少两路呼吸信号绝对相关大于 0.995。这项对照只验证相同记录能否被识别。 本批未新增严格准入记录。

## [第 115 批核对](../../catalog/two_tier/round115/README.md)

本来源涉及 9 对不同记录键告警，分别与 iSLEEPS 比较 6 对、与新生儿参考比较 3 对。按原时移检查，触发告警的参考导联中间 594 秒均为常值。其间的相关系数没有定义。保留待核，未认定重复，也未据此放行。 本批未新增严格准入记录。

## [第 114 批核对](../../catalog/two_tier/round114/README.md)

978 条历史候选在现有比对范围内有 932 条暂未见异常，46 条待核。反向补查新列入待核的是序号 353、356、417。序号 447 此前已有其他比较缺口。单段相似无法证明个体重复。 本批未新增严格准入记录。

## [第 111 批核对](../../catalog/two_tier/round111/README.md)

978 条候选的首轮结果已核 969 条，其中 926 条在已查范围暂未发现异常，40 条只有比较缺口，2 条只有告警，1 条两项都有。另 9 条待核。本批新增的 4 对不完整比较均来自参考端。 本批未新增严格准入记录。

## [第 110 批核对](../../catalog/two_tier/round110/README.md)

978 条候选的首轮结果已核 777 条，其中 737 条暂未见异常，37 条仅有比较缺口，2 条仅触发告警，1 条两项都有。201 条待核。最新组的 3 个缺口都来自参考端。 本批未新增严格准入记录。

## [第 109 批复核](../../catalog/two_tier/round109/README.md)

978 条候选已核对首轮 713 条，676 条未见问题，34 条仅有不可比时移，2 条仅有告警，1 条两项都有。265 条等待核对。新增 3 条待核查询都受 PSG-IPA 参考端的可比信号限制。本批未新增严格准入记录。

## [第 108 批复核](../../catalog/two_tier/round108/README.md)

补查第 0、3 组的反向相关后，已有的 3 条 MGH 查询共涉及 5 对不同键告警。新增的 1 对关联 iSLEEPS，未增加待核查询数。5 个反向告警位置都集中在长时间平直的腹带片段，其他时段未复现。本批没有新增严格准入记录。

## [第 107 批复核](../../catalog/two_tier/round107/README.md)

978 条历史候选已核对 585 条的原比对回执。551 条未见告警或缺口，31 条仅有不可比时移，2 条仅有腹带告警，1 条两项都有。其余 393 条等待核对。4 对告警共涉及 3 条查询，触发位置双方腹带都有超过 598 秒的平直段，暂不判重。本次未新增严格准入记录。

## [第 105 批候选与去重复核](../../catalog/two_tier/round105/README.md)

原有技术清单登记 993 条，其中 978 条进入历史质量候选。按每窗中央 10 秒计，共 2,310,250 个已知监督窗口，含 212,215 个阳性窗口，合计 6,417.4 小时。最短一条有 14,970 秒有效监督。其中 9 条没有阳性监督窗口。已知范围的阴性窗口可以用于评估误报。保留诊断与 CPAP 混合条件，不能把未说明的气流归为某一种传感器。此前 MESA/MrOS 缺的 905 条与 SHHS 主库缺的 137 条回执均已补齐。

这 978 条在三个历史训练参考范围均有完整批次回执。实际换用气流的复核结果见下方第 106 批。[历史批次覆盖](../../catalog/two_tier/round103/coverage.json) · [第 105 批分项进度](../../catalog/two_tier/round105/comparison_status.json) 本次严格新增 0 条。

## [第 92 批复核](../../catalog/two_tier/round092/README.md)

第三批 64 夜与两组公开参考之间原有 290 对待核。对其中 288 对按同一时移另取连续 600 秒片段，未达到相似度复查阈值。tr03-0900 和 tr03-1100 各有一对仍待核。未完成全训练库复查。[时间段安排](../../catalog/two_tier/round092/plan.json) · [逐对结果](../../catalog/two_tier/round092/comparison.json)

## [第 91 批复核](../../catalog/two_tier/round091/README.md)

按第 3 批历史查询顺序重建 64 夜四通道与 64 份模板，完整散列均匹配。与两组共 102 份公开参考比较，覆盖 6,528 对，其中 526 对有片段缺少两路完整支持。此范围不能替代完整训练去重。[原件与重建结果](../../catalog/two_tier/round091/restored.json) · [逐对结果](../../catalog/two_tier/round091/pairs.csv)

## 原件下载

[MGH 训练分区示例 tr03-0005.mat](<https://physionet.org/files/challenge-2018/1.0.0/training/tr03-0005/tr03-0005.mat>)

公开训练分区994条 PSG，按夜配套信号头、专家评分和竞赛标签。AIRFLOW 传感器类型未披露，竞赛测试分区不能当成另一个有公开评分的训练集。

[示例信号头](<https://physionet.org/files/challenge-2018/1.0.0/training/tr03-0005/tr03-0005.hea>) · [示例人工评分（WFDB）](<https://physionet.org/files/challenge-2018/1.0.0/training/tr03-0005/tr03-0005.arousal>) · [示例竞赛标签 MAT](<https://physionet.org/files/challenge-2018/1.0.0/training/tr03-0005/tr03-0005-arousal.mat>) · [发布方说明](<https://physionet.org/content/challenge-2018/1.0.0/>) · [项目文件清单或核查记录](<../../catalog/cloud_archive/downloads/mgh/README.md>)

[逐夜下载全部 994 夜的官方原始波形、信号头和两种评分](../../catalog/cloud_archive/downloads/mgh/README.md)。3,976 件共 143.96 GB，清单附官方双地址、字节数和 SHA-256。

**2026-12-13 官方原件复核。** 官方训练分区 994 条中，978 条既有质量候选均为成年人，每条的 4 个原文件校验值与 PhysioNet 一致。另有 15 条未通过已有质量门槛。剩余 1 条的原波形气流全夜为零，可用于检验真实信号缺失。当时仅 73 条有 MESA/MrOS 全范围回执。第 103 批已补齐其余 905 条。AIRFLOW 类型未披露。[完整分区对账、逐条结果与复核代码](../../catalog/two_tier/round051/README.md)

<!-- public-historical-migration -->
补归档已匿名逐件回读，共 2 条原始文件路径、2 份不同内容。[逐件直接下载及校验值](../../catalog/cloud_archive/20261210/chat_files.md#src-physionet_2018)
<!-- /public-historical-migration -->

<!-- task-usability-current -->
**用途排查（2026-12-07）：成人四通道及人工事件对照：已有限定条件模型实验。**

MGH窗口及夜级误差分析；AIRFLOW类型、治疗段、睡眠参考和源内结果需分开，完整训练去重未覆盖全体。

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

归档：**部分符合／待核查**。本页保留此前的排除理由，不代表已经下载或能直接训练。

| 项目 | 当前记录 |
|---|---|
| 来源标识 | `PHYSIONET_2018` |
| 条目类型 | `adapted_or_downloaded_dataset`；不是独立队列数量证明 |
| 尚缺条件 | 已有数据/适配材料，最终完整准入未通过；包含别名/重复发布，不能计新增记录 |
| 历史质量候选 | 978 条；不等于最终准入数量 |
| 当前最终准入 | 未通过完整终审，不计入 2,000 条严格目标 |
| 目录整理日期 | 2026-12-06；不是重新验证日期 |

## 来源与访问

- [来源入口 1](https://physionet.org/content/challenge-2018/1.0.0/)
- [来源入口 2](https://github.com/nemarDatasets/nm000225)
- [来源入口 3](https://nemar.org/dataset/nm000225)

许可与访问依据保存在 [metadata.json](metadata.json)。有入口或许可证名称不等于已经满足下载、培训或再分发条件。受限来源只保留说明及已有合法材料。

## 采集内容与目前用途

美国 MGH 临床睡眠监测；公开训练部分提供原始波形及人工呼吸事件。

**未完全符合的原因：**AIRFLOW 的实际传感器及治疗段需继续区分；全体记录的训练集独立性尚未终审。8 夜的专项去重不能代表整个来源。

**可以研究的方向：**已开展窗口和 AHI 误差分析；按已核子集和参考口径报告。

## 已有通道证据

| 模型输入 | 已核实的原始名称/类型 | 原生 Hz |
|---|---|---:|
| Flow | AIRFLOW（具体传感器未确认） | 200 |
| SpO2 | SaO2 | 200 |
| Thor | CHEST | 200 |
| Abdo | ABD | 200 |

这里只描述历史已核子集，不能推广到整个发布。模型始终是气流、SpO2、胸带、腹带四路；来源原生存储频率与统一重采样率不是一回事。

## 读取、时间轴、标签及去重

[逐来源详细说明与读取代码](../../experiment_ready/datasets/PHYSIONET_2018/README.md)。旧文档中的历史准入数字须结合当前暂停状态解读。

训练完整门槛：32 Hz、80 秒四通道上下文、10 秒目标；至少 4 小时不重复有效监督、1,440 窗、输入覆盖 ≥80%、已知标签比例 ≥80%，并完成原件、时钟、模型读取和完整去重审查。专项外部评估可使用另外明确核验的子集，不能替代全库训练准入。

## 已有逐项结论

- **TRAINING_V2_RESCREENED**：Historical one-window admission superseded. Current v2 source count=978; immutable record registry is authoritative; do not sum duplicate source worklist rows.
- **ALIAS_PHYSIONET_2018_TRAIN_AND_UNLABELED_TEST**：Current primary NEMAR v1.1.0 landing still separates994 annotated PhysioNet2018 training subjects from989 signals-only test subjects. Advertised1983 total and the BIDS/Zarr conversion do not add event-supervised originals.

原始记录、别名依据、检查日期及证据文件路径均在 [metadata.json](metadata.json)；同一来源的镜像/版本不额外计原始夜。目录合并仅用于导航，并未完成波形或受试者去重。

## 后续处理

先明确本来源能支持的具体实验，再核对访问条件与文件清单。合法公开且有明确用途的部分模态数据也可抽样、适配并保留；只因缺少完整四通道或标签不再丢弃目录条目。已证实为重复、纯代码或无关资料的来源不反复下载。晋升完整类别必须附逐记录通过清单和完整证据。

[返回部分符合目录](../README.md) · [分类标准](../../catalog/two_tier/POLICY.md)

## 仓库中的实际文件

历史已发布文件现已按来源归入本目录的 `data/previous_publication/`，由 Git LFS 保存。原始文件与处理后的信号在路径和 [PAYLOADS.json](PAYLOADS.json) 中分别标明；同一内容继续复用原 LFS SHA256，不重复增加 sample。此次是归档位置整理，不代表重新通过波形质控或训练准入。旧路径保留以兼容历史读取器。

## 994 夜的呼吸事件与适配标签是否一致

从 PhysioNet 官方公开存储读取全部 994 份 WFDB 人工标注，每份均通过官方 SHA-256 校验。与后来发布的事件表按记录、类型、起止采样点和重复次数核对，114,905 个呼吸事件完全对应。当前质量候选 978 夜中，113,646 个暂停或低通气也逐一对应到本项目适配文件里的阳性区间。9 夜在原始标注中没有这四类事件；是否能取负窗仍取决于分期覆盖和信号质量。这个核查确认标签转录，训练集和其他公开队列的去重继续按既有清单推进。[核查与限制](../../catalog/two_tier/round063/README.md) · [官方数据](https://physionet.org/content/challenge-2018/1.0.0/)

## 公开参考库第二批的来源核对

64 个查询逐份对应到 MGH 目前公布的原始波形与标注哈希，官方目录中的 64 个波形文件都标记为 2018 年 2 月 14 日。PSG-IPA 则取自荷兰海牙 2019 年临床检查库，20 份参考都已对应到官方 EDF。因此第二批里 6 对 MGH 与荷兰的未决比较，有来源证据支持两端来自不同的原始采集夜。另 1 对涉及伊朗库，尚缺相同强度的时间证据。7 对的十分钟双导联波形判定仍保留未决，跨队列人员身份仍未核实。[范围、限制与证据](../../catalog/two_tier/round066/README.md)

## 与 MGH 第二批的去重复核

第二批 64 个候选夜的 7 对公开参考未决比较已经重现，集中在 4 个 MGH 夜。7 对最高分段相关 0.09471，候选阈值 0.95。其余 60 夜的完整训练集及受试者独立性仍按原门槛判断。[逐记录证据与公开复算](../../catalog/two_tier/round070/README.md)

## 原始信号与跨库复核

第一批 9 夜 × 20 份荷兰文件的主判据不足集中在 tr03-0086，与睡眠分期和肢动各一对。 [逐来源数字与读取代码](../../catalog/two_tier/round075/README.md)

## 四通道输入复原（2026-12-14）

从 PhysioNet 官方 MAT 与头文件复原了第二批余下的 4 个训练侧公开记录，4 夜的四通道数组散列全部匹配。第二批 64/64 夜已能重建既有模型输入。记录也用于过往研究，继续按原规则核查与训练集和其他公开库的重叠。 [逐文件散列与局部去重范围](../../catalog/two_tier/round079/README.md)

## 4 夜与三份公开参考的补充去重结果

4 夜与 3 份公开参考形成 7 对，合计 8,553 个记录对内去重的时移。保留已观测样点，仅允许参考端缺失位置变化。按 600 秒整窗计算，单导联绝对相关上界均低于 0.95。原判据要求的两路连续有效片段仍然缺少，不能据此确认不同受试者或最终准入。[复核范围与代码](../../catalog/two_tier/round087/README.md)

## 2026-12-15 首批五对参考比较

tr03-0086 与两份参考的 1,858 个不同时移均未达到单路 0.95 上界。严格准入仍需连续有效片段与完整训练集去重。[补充计算和未决范围](../../catalog/two_tier/round088/README.md)

## [第 97 批核查](../../catalog/two_tier/round097/README.md)

[NEMAR 转存登记](https://doi.org/10.82901/nemar.nm000225.v1.1.0)的目录包含 1,983 个 BDF 路径和 994 个事件表，事件表均在训练分区。测试分区未因此获得人工事件。目录和原始分区不重复计数。

## [第 106 批复核](../../catalog/two_tier/round106/README.md)

训练实际换用热敏气流的 472 条均已复查，对 1,108 条历史候选共 522,976 对，未检出整段相同或达到复核阈值的峰。该范围含本来源进入历史候选的记录。公开来源之间仍有待核对照，继续保留在部分符合。 [不同记录键的单通道复核](<../../catalog/two_tier/round106/alerts.json>)
