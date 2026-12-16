# APNIWAVE radar sleep-apnea screening dataset

## [第 117 批核对](../../catalog/two_tier/round117/README.md)

[作者登记说明](https://doi.org/10.5281/zenodo.7703321)列出 11 名患者和 1,011 个 10 秒超宽带雷达片段。可用于雷达采集条件研究，不可将片段数计为原始夜。该次核对使用 DOI 注册记录，文件目录请求超时。 本批未新增严格准入记录。

## 原件下载

[五档距离的雷达片段 CSV](<https://zenodo.org/records/7703322/files/Multiple%20Distances%20Three%20Events.csv?download=1>)

11 名患者贡献 1,011 个经选择的 10 秒雷达片段，另有三类片段标签。文件未提供同夜常规气流、血氧和双呼吸带。

[三类标签 CSV](<https://zenodo.org/api/records/7703322/files/Labels%20Three%20Events.csv/content>) · [发布方说明](<https://zenodo.org/records/7703322>) · [项目文件清单或核查记录](<PAYLOADS.json>)

<!-- task-usability-current -->
**用途排查（2026-12-07）：其他模态/监护时序：辅助研究或读取诊断。**

按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：已有数据/适配材料，最终完整准入未通过；通道不齐或没有四通道发布证据

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

归档：**部分符合／待核查**。本页保留此前的排除理由，不代表已经下载或能直接训练。

| 项目 | 当前记录 |
|---|---|
| 来源标识 | `APNIWAVE` |
| 条目类型 | `adapted_or_downloaded_dataset`；不是独立队列数量证明 |
| 尚缺条件 | 已有数据/适配材料，最终完整准入未通过；通道不齐或没有四通道发布证据 |
| 历史质量候选 | 0 条；不等于最终准入数量 |
| 当前最终准入 | 未通过完整终审，不计入 2,000 条严格目标 |
| 目录整理日期 | 2026-12-06；不是重新验证日期 |

## 来源与访问

- [来源入口 1](https://zenodo.org/records/7703322)
- [来源入口 2](https://zenodo.org/record/7703322)

许可与访问依据保存在 [metadata.json](metadata.json)。有入口或许可证名称不等于已经满足下载、培训或再分发条件。受限来源只保留说明及已有合法材料。

## 采集内容与目前用途

睡眠呼吸暂停雷达数据；发布片段与原始整夜 PSG 不是同一单位。

**未完全符合的原因：**没有发布可直接用于当前四通道模型的完整原始 PSG；不能把雷达片段数量当整夜数量。

**可以研究的方向：**雷达模态研究或独立的辅助任务。

## 已有逐项结论

- **EXCLUDED_RADAR_SEGMENTS_NO_ORIGINAL_PSG_QUARTET**：Frozen audit decoded 1011 radar segments, 1009 unique, with two exact duplicate pairs; these are fragments from 11 participants, not 1011 original PSG nights. Native PSG quartet not available.

原始记录、别名依据、检查日期及证据文件路径均在 [metadata.json](metadata.json)；同一来源的镜像/版本不额外计原始夜。目录合并仅用于导航，并未完成波形或受试者去重。

## 后续处理

先明确本来源能支持的具体实验，再核对访问条件与文件清单。合法公开且有明确用途的部分模态数据也可抽样、适配并保留；只因缺少完整四通道或标签不再丢弃目录条目。已证实为重复、纯代码或无关资料的来源不反复下载。晋升完整类别必须附逐记录通过清单和完整证据。

[返回部分符合目录](../README.md) · [分类标准](../../catalog/two_tier/POLICY.md)

## 仓库中的实际文件

历史已发布文件现已按来源归入本目录的 `data/previous_publication/`，由 Git LFS 保存。原始文件与处理后的信号在路径和 [PAYLOADS.json](PAYLOADS.json) 中分别标明；同一内容继续复用原 LFS SHA256，不重复增加 sample。此次是归档位置整理，不代表重新通过波形质控或训练准入。旧路径保留以兼容历史读取器。
