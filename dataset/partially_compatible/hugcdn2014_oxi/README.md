# APNEA HRV+SPO2 DATASET

## 原件下载

[HuGCDN2014-OXI.zip：医院队列的公开血氧与心率资料](<https://data.mendeley.com/public-files/datasets/cdxs63gdzc/files/e6438bb1-d143-483e-b159-e488ca6302af/file_downloaded>)

公开为 83 人的 ECG／血氧资料与按分钟标记，已有样例读取到 RR 间期和血氧序列。医院母库另有气流，此公开子集缺同步四路与逐事件起止。

[发布方说明](<https://data.mendeley.com/datasets/cdxs63gdzc/1>) · [项目文件清单或核查记录](<PAYLOADS.json>)

<!-- task-usability-current -->
**用途排查（2026-12-07）：其他模态/监护时序：辅助研究或读取诊断。**

按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：已有数据/适配材料，最终完整准入未通过；通道不齐或没有四通道发布证据；包含别名/重复发布，不能计新增记录

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

归档：**部分符合／待核查**。本页保留此前的排除理由，不代表已经下载或能直接训练。

| 项目 | 当前记录 |
|---|---|
| 来源标识 | `hugcdn2014_oxi` |
| 条目类型 | `adapted_or_downloaded_dataset`；不是独立队列数量证明 |
| 尚缺条件 | 已有数据/适配材料，最终完整准入未通过；通道不齐或没有四通道发布证据；包含别名/重复发布，不能计新增记录 |
| 历史质量候选 | 0 条；不等于最终准入数量 |
| 当前最终准入 | 未通过完整终审，不计入 2,000 条严格目标 |
| 目录整理日期 | 2026-12-06；不是重新验证日期 |

## 来源与访问

- [来源入口 1](https://data.mendeley.com/datasets/cdxs63gdzc/1)

许可与访问依据保存在 [metadata.json](metadata.json)。有入口或许可证名称不等于已经满足下载、培训或再分发条件。受限来源只保留说明及已有合法材料。

## 采集内容与目前用途

公开血氧来源，原始入口及许可见来源记录。

**未完全符合的原因：**血氧数据本身不足以确认完整四通道和精确人工事件监督。

**可以研究的方向：**血氧信号与质量研究，具体标签用途须再核。

## 已有逐项结论

- **ALIAS_EXISTING_HUGCDN_SOURCE_MISSING_RESPIRATORY_QUARTET**：Official Mendeley cdxs63gdzc.1 describes83 ECG/SpO2 recordings with minute labels, not the required respiratory quartet. Newly checked GitHub mirror contains83 RR/SAT/LABELS triplets; three C1 MAT bodies show cell-based RR and saturation exports with separate labels. Only the representative C1 triplet was decoded; no additional original cohort or all83 quality validation is claimed.

原始记录、别名依据、检查日期及证据文件路径均在 [metadata.json](metadata.json)；同一来源的镜像/版本不额外计原始夜。目录合并仅用于导航，并未完成波形或受试者去重。

## 后续处理

先明确本来源能支持的具体实验，再核对访问条件与文件清单。合法公开且有明确用途的部分模态数据也可抽样、适配并保留；只因缺少完整四通道或标签不再丢弃目录条目。已证实为重复、纯代码或无关资料的来源不反复下载。晋升完整类别必须附逐记录通过清单和完整证据。

[返回部分符合目录](../README.md) · [分类标准](../../catalog/two_tier/POLICY.md)

## 仓库中的实际文件

历史已发布文件现已按来源归入本目录的 `data/previous_publication/`，由 Git LFS 保存。原始文件与处理后的信号在路径和 [PAYLOADS.json](PAYLOADS.json) 中分别标明；同一内容继续复用原 LFS SHA256，不重复增加 sample。此次是归档位置整理，不代表重新通过波形质控或训练准入。旧路径保留以兼容历史读取器。

## 医院采集与公开子集

拉斯帕尔马斯大学的研究论文第 4 章描述了 Dr. Negrín 医院的 88 人 HuGCDN2014 临床库，包含 ECG、血氧及气流。作者向 Mendeley 发布的 HuGCDN2014-OXI 为同名医院队列的 83 人版本，文档列出 ECG、血氧以及专家按分钟给出的二元呼吸暂停标签。尚未找到该子集公开的双带、逐次事件起止和气流文件。上游人数与公开人数应分别报告，不能相加。[大学存档第 4 章](https://accedacris.ulpgc.es/bitstream/10553/21058/2/0728012_00000_0000.pdf#page=56) · [作者的开放发布](https://data.mendeley.com/datasets/cdxs63gdzc/1)
