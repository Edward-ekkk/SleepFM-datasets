# Obstructive Sleep Apnea Stroke Unit Dataset

## [第 118 批核对](../../catalog/two_tier/round118/README.md)

重读 24 份既有窗口计划，确认 67,932 个监督窗口，其中 12,183 个阳性，按互不重叠的目标段计 188.70 小时。有 1 条涉及公开参考连续性缺口。[逐条监督与缺口清单](../../catalog/two_tier/round118/candidates.csv)按公开序号列出。窗口核对不替代完整的去重和来源质控。 本批未新增严格准入记录。

## [第 116 批核对](../../catalog/two_tier/round116/README.md)

本来源 24 条历史候选对应 24 组同键对照。用原时钟核对 144 个片段，原检索与双精度检索均找回，每段至少两路呼吸信号绝对相关大于 0.995。这项对照只验证相同记录能否被识别。 本批未新增严格准入记录。

## [第 115 批核对](../../catalog/two_tier/round115/README.md)

24 条历史候选均有血氧选出的可测片段。按胸带另选一组片段时，23 条满足本次额外试验条件。第 37 号未提供满足这项试验全部要求的胸带片段，不能据此认定整夜缺胸带。原计划和待核数未变。 本批未新增严格准入记录。

## [第 107 批复核](../../catalog/two_tier/round107/README.md)

24 条历史候选的原比对回执已核对。23 条未见告警或缺口，1 条与两份参考比较时有不可比时移，保留复核。本次未新增严格准入记录。

## [第 105 批候选与去重复核](../../catalog/two_tier/round105/README.md)

原有技术清单登记 30 条，其中 24 条进入历史质量候选。按每窗中央 10 秒计，共 67,932 个已知监督窗口，含 12,183 个阳性窗口，合计 188.7 小时。最短一条有 21,860 秒有效监督。保留原有秒级专家标签的定义。未选 6 条，其中 5 条的输入覆盖不足，原因可重叠。

这 24 条在三个历史训练参考范围均有完整批次回执。实际换用气流的复核结果见下方第 106 批。[历史批次覆盖](../../catalog/two_tier/round103/coverage.json) · [第 105 批分项进度](../../catalog/two_tier/round105/comparison_status.json) 本次严格新增 0 条。

## 原件下载

[dataset_OSAS.pickle（作者波形及逐秒标签）](<https://ndownloader.figshare.com/files/34135113>)

30人的呼吸监测、四路信号和逐秒呼吸事件标签。部分夜的血氧有缺失；作者整夜指标采用记录时长，不能直接视为按睡眠时长计算的 AHI。

[作者读取示例](<https://ndownloader.figshare.com/files/34135110>) · [发布方原始记录（可能需要浏览器打开）](<https://springernature.figshare.com/articles/dataset/Main_dataset_file/19214289>) · [项目文件清单或核查记录](<../../catalog/cloud_archive/downloads/osasud.json>)

[作者原始数据文件，3.28 GB](https://ndownloader.figshare.com/files/34135113) · [作者预处理笔记本](https://ndownloader.figshare.com/files/34135110) · [两件文件的校验值](../../catalog/cloud_archive/downloads/osasud.json)。原始文件保留在作者发布处，仓库另提供模型适配文件。

<!-- task-usability-current -->
**用途排查（2026-12-07）：成人四通道及人工事件对照：已有限定条件模型实验。**

30条已做四通道事件窗口及血氧缺测暴露分析；夜级发布参考按记录时长，不等同睡眠AHI。

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

归档：**部分符合／待核查**。本页保留此前的排除理由，不代表已经下载或能直接训练。

| 项目 | 当前记录 |
|---|---|
| 来源标识 | `OSASUD` |
| 条目类型 | `adapted_or_downloaded_dataset`；不是独立队列数量证明 |
| 尚缺条件 | 已有数据/适配材料，最终完整准入未通过 |
| 历史质量候选 | 24 条；不等于最终准入数量 |
| 当前最终准入 | 未通过完整终审，不计入 2,000 条严格目标 |
| 目录整理日期 | 2026-12-06；不是重新验证日期 |

## 来源与访问

- [来源入口 1](https://doi.org/10.6084/m9.figshare.c.5630890)
- [来源入口 2](https://springernature.figshare.com/articles/dataset/Main_dataset_file/19214289)

许可与访问依据保存在 [metadata.json](metadata.json)。有入口或许可证名称不等于已经满足下载、培训或再分发条件。受限来源只保留说明及已有合法材料。

## 采集内容与目前用途

卒中单元呼吸监测；30 个原始记录，发布逐秒专家事件参考。

**未完全符合的原因：**实测血氧缺失与质量问题须逐夜记录；历史 24 条质量候选未获得当前最终准入。

**可以研究的方向：**真实掉线、血氧覆盖与逐秒事件参考的条件评估。

## 已有通道证据

| 模型输入 | 已核实的原始名称/类型 | 原生 Hz |
|---|---|---:|
| Flow | PSG_Flow（鼻压力） | 20 |
| SpO2 | SpO2_ | 1 |
| Thor | PSG_Thorax | 10 |
| Abdo | PSG_Abdomen | 10 |

这里只描述历史已核子集，不能推广到整个发布。模型始终是气流、SpO2、胸带、腹带四路；来源原生存储频率与统一重采样率不是一回事。

## 读取、时间轴、标签及去重

[逐来源详细说明与读取代码](../../experiment_ready/datasets/OSASUD/README.md)。旧文档中的历史准入数字须结合当前暂停状态解读。

训练完整门槛：32 Hz、80 秒四通道上下文、10 秒目标；至少 4 小时不重复有效监督、1,440 窗、输入覆盖 ≥80%、已知标签比例 ≥80%，并完成原件、时钟、模型读取和完整去重审查。专项外部评估可使用另外明确核验的子集，不能替代全库训练准入。

## 已有逐项结论

- **TRAINING_V2_RESCREENED**：Historical one-window admission superseded. Current v2 source count=24; immutable record registry is authoritative; do not sum duplicate source worklist rows.

原始记录、别名依据、检查日期及证据文件路径均在 [metadata.json](metadata.json)；同一来源的镜像/版本不额外计原始夜。目录合并仅用于导航，并未完成波形或受试者去重。

## 后续处理

先明确本来源能支持的具体实验，再核对访问条件与文件清单。合法公开且有明确用途的部分模态数据也可抽样、适配并保留；只因缺少完整四通道或标签不再丢弃目录条目。已证实为重复、纯代码或无关资料的来源不反复下载。晋升完整类别必须附逐记录通过清单和完整证据。

[返回部分符合目录](../README.md) · [分类标准](../../catalog/two_tier/POLICY.md)

## 仓库中的实际文件

历史已发布文件现已按来源归入本目录的 `data/previous_publication/`，由 Git LFS 保存。原始文件与处理后的信号在路径和 [PAYLOADS.json](PAYLOADS.json) 中分别标明；同一内容继续复用原 LFS SHA256，不重复增加 sample。此次是归档位置整理，不代表重新通过波形质控或训练准入。旧路径保留以兼容历史读取器。

## ECG2PSG 镜像来源

Kaggle 上的 ECG2PSG 数据卡明确标为本来源的处理副本，作者标示 30 条记录。本轮按上游来源归并，未把镜像再计为独立原始夜。[Kaggle 数据卡](https://www.kaggle.com/datasets/monjurul1/ecg2psg-osasud-data)

## 30 人的原始身份、窗口及缺失通道

意大利乌迪内大学医院卒中单元在 2019 年 8 月至 2020 年 7 月为 30 名不同患者各采集一夜。鼻导管压力、独立胸腹感应带及指脉血氧来自同一台 Embla MPR；睡眠专科医师标注每次暂停和低通气。作者表 1 的 30 个研究编号全部对应登记记录，年龄 33–87 岁。逐人记录长度与论文按 0.1 小时四舍五入的长度最大相差 173 秒，符合该表精度。[作者论文及表 1](https://doi.org/10.1038/s41597-022-01272-y) · [研究数据](https://doi.org/10.6084/m9.figshare.c.5630890)

重新读取 30 份已校验的四路输入并复算逐秒事件。24 夜达到质量门槛，共 67,932 个监督窗口。30 夜中失效的 13,828 个窗口都能定位到血氧；其余三路在这些窗口的数值均有限。5 夜因窗口覆盖低于 80% 被排除，另 1 夜即使全部信号有效也只有 1,274 个候选窗，达不到 1,440 窗。缺口的具体物理原因仍未知。[逐夜质量统计](../../catalog/two_tier/round060/osasud.jsonl) · [受试者与训练去重进展](../../catalog/two_tier/round060/README.md)

## 原始信号与跨库复核

24 夜 × 20 份荷兰文件的主判据不足集中在 patient_26，与睡眠分期和肢动各一对。 [逐来源数字与读取代码](../../catalog/two_tier/round075/README.md)

## 2026-12-15 首批五对参考比较

patient_26 的三路呼吸输入首尾各缺 2 秒。首段不在本次对齐范围内。与两份参考的 1,890 个不同时移中，有 573 个在记录末尾出现同一导联的共同缺失，未能排除高相关。严格准入仍需连续有效片段与完整训练集去重。[补充计算和未决范围](../../catalog/two_tier/round088/README.md)

## 2026-12-15 原始时钟、采样率和边界

30 份原采样率 HDF5 的文件身份都与通道登记相符。既有登记中，三路呼吸均未报原生无效采样，30 份血氧各有非零无效计数。对 patient_26 另取回 20,414,068 字节的归档，32,393 行逐秒时钟和事件计数一致。三路呼吸首尾各两秒均有实测值，转换器在重采样后将它们屏蔽。血氧有 4,109 秒不满足原有效规则，原因未定。原训练掩码保持不变。[对照结果与读取方法](../../catalog/two_tier/round089/README.md) · [公开原采样率归档样例](https://media.githubusercontent.com/media/Edward-ekkk/SleepFM-datasets/8575a3dbfb19eb328f3f54ffd4bdc33615e98b09/dataset/partially_compatible/OSASUD/data/previous_publication/processed/OSASUD_native/patient_26.h5)

## [第 100 批的同名数据核查](../../catalog/two_tier/round100/README.md)

[Parquet 镜像](<../KAGGLE_OSASUD_PARQUET/README.md>)的 30 夜、四路信号和 961,357 秒标签与存档逐一对应，不能另计。[同名十时点特征表](<../KAGGLE_OSASUD_CLASSIFICATION/README.md>)缺少气流和胸腹波形，患者与时间字段组合不能唯一确定事件，不作为原件。

## [第 106 批复核](../../catalog/two_tier/round106/README.md)

训练实际换用热敏气流的 472 条均已复查，对 1,108 条历史候选共 522,976 对，未检出整段相同或达到复核阈值的峰。该范围含本来源进入历史候选的记录。公开来源之间仍有待核对照，继续保留在部分符合。
