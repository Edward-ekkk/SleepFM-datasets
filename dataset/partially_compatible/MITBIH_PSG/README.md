# MIT-BIH Polysomnographic Database

## 原件下载

[slp01a.dat 原始多导波形](<https://physionet.org/files/slpdb/1.0.0/slp01a.dat>)

PhysioNet 提供逐记录的 WFDB 波形、配套头文件和人工睡眠/呼吸评分。各记录通道配置有差别；已核原件中未见当前模型所需四路齐备。

[配套头文件 slp01a.hea](<https://physionet.org/files/slpdb/1.0.0/slp01a.hea>) · [配套评分 slp01a.st](<https://physionet.org/files/slpdb/1.0.0/slp01a.st>) · [发布方说明](<https://physionet.org/content/slpdb/1.0.0/>) · [项目文件清单或核查记录](<PAYLOADS.json>)

<!-- task-usability-current -->
**用途排查（2026-12-07）：其他模态/监护时序：辅助研究或读取诊断。**

按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：已有数据/适配材料，最终完整准入未通过；通道不齐或没有四通道发布证据

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

归档：**部分符合／待核查**。本页保留此前的排除理由，不代表已经下载或能直接训练。

| 项目 | 当前记录 |
|---|---|
| 来源标识 | `MITBIH_PSG` |
| 条目类型 | `adapted_or_downloaded_dataset`；不是独立队列数量证明 |
| 尚缺条件 | 已有数据/适配材料，最终完整准入未通过；通道不齐或没有四通道发布证据 |
| 历史质量候选 | 0 条；不等于最终准入数量 |
| 当前最终准入 | 未通过完整终审，不计入 2,000 条严格目标 |
| 目录整理日期 | 2026-12-06；不是重新验证日期 |

## 来源与访问

- [来源入口 1](https://physionet.org/content/slpdb/1.0.0/)

许可与访问依据保存在 [metadata.json](metadata.json)。有入口或许可证名称不等于已经满足下载、培训或再分发条件。受限来源只保留说明及已有合法材料。

## 采集内容与目前用途

MIT-BIH 多导睡眠数据，公开原始波形与标注。

**未完全符合的原因：**已核原生记录没有同时满足当前模型的完整四通道组合。

**可以研究的方向：**已有单通道/部分通道的辅助方法研究。

## 已有逐项结论

- **EXCLUDED_FULL_NATIVE_REVIEW_NO_COMPLETE_QUARTET**：All 18 source records were decoded in frozen inventory: no record has all four required channels; respiratory codes have 30-second epoch resolution. Split containers remain grouped.

原始记录、别名依据、检查日期及证据文件路径均在 [metadata.json](metadata.json)；同一来源的镜像/版本不额外计原始夜。目录合并仅用于导航，并未完成波形或受试者去重。

## 后续处理

先明确本来源能支持的具体实验，再核对访问条件与文件清单。合法公开且有明确用途的部分模态数据也可抽样、适配并保留；只因缺少完整四通道或标签不再丢弃目录条目。已证实为重复、纯代码或无关资料的来源不反复下载。晋升完整类别必须附逐记录通过清单和完整证据。

[返回部分符合目录](../README.md) · [分类标准](../../catalog/two_tier/POLICY.md)

## 仓库中的实际文件

历史已发布文件现已按来源归入本目录的 `data/previous_publication/`，由 Git LFS 保存。原始文件与处理后的信号在路径和 [PAYLOADS.json](PAYLOADS.json) 中分别标明；同一内容继续复用原 LFS SHA256，不重复增加 sample。此次是归档位置整理，不代表重新通过波形质控或训练准入。旧路径保留以兼容历史读取器。
