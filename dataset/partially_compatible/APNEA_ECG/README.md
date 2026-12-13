# Apnea-ECG Database

## 原件下载

[a01r.dat 四通道呼吸伴随波形](<https://physionet.org/files/apnea-ecg/1.0.0/a01r.dat>)

70 条 ECG 记录中 8 条有胸带、腹带、气流和血氧伴随波形，读取 DAT 需要同名记录头。作者另发分钟标签及夜级 AHI，缺精确呼吸事件起止。

[配套记录头](<https://physionet.org/files/apnea-ecg/1.0.0/a01r.hea>) · [配套分钟标注](<https://physionet.org/files/apnea-ecg/1.0.0/a01.apn>) · [发布方说明](<https://physionet.org/content/apnea-ecg/1.0.0/>) · [项目文件清单或核查记录](<PAYLOADS.json>)

<!-- task-usability-current -->
**用途排查（2026-12-07）：已有模型推理：参考、时钟或人群限制需单列。**

70条来源中只有8条呼吸伴随记录适配四通道；可推理及发布AHI对照，分钟标签不支持精确10秒窗口监督。

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

归档：**部分符合／待核查**。本页保留此前的排除理由，不代表已经下载或能直接训练。

| 项目 | 当前记录 |
|---|---|
| 来源标识 | `APNEA_ECG` |
| 条目类型 | `adapted_or_downloaded_dataset`；不是独立队列数量证明 |
| 尚缺条件 | 已有数据/适配材料，最终完整准入未通过 |
| 历史质量候选 | 0 条；不等于最终准入数量 |
| 当前最终准入 | 未通过完整终审，不计入 2,000 条严格目标 |
| 目录整理日期 | 2026-12-06；不是重新验证日期 |

## 来源与访问

- [来源入口 1](https://physionet.org/content/apnea-ecg/1.0.0/)
- [来源入口 2](https://physionet.org/content/apnea-ecg/)

许可与访问依据保存在 [metadata.json](metadata.json)。有入口或许可证名称不等于已经满足下载、培训或再分发条件。受限来源只保留说明及已有合法材料。

## 采集内容与目前用途

PhysioNet Apnea-ECG；70 条 ECG 中有 8 条呼吸伴随记录。

**未完全符合的原因：**只有分钟级呼吸暂停标签，不能伪造中心 10 秒精确事件真值。8 条呼吸记录是 70 条的子集，不能相加。

**可以研究的方向：**四通道信号推理，或另行定义的 ECG/分钟级辅助任务。

## 已有通道证据

| 模型输入 | 已核实的原始名称/类型 | 原生 Hz |
|---|---|---:|
| Flow | Resp N（热敏） | 100 |
| SpO2 | SpO2 | 100 |
| Thor | Resp C | 100 |
| Abdo | Resp A | 100 |

这里只描述历史已核子集，不能推广到整个发布。模型始终是气流、SpO2、胸带、腹带四路；来源原生存储频率与统一重采样率不是一回事。

## 读取、时间轴、标签及去重

[逐来源详细说明与读取代码](../../experiment_ready/datasets/APNEA_ECG/README.md)。旧文档中的历史准入数字须结合当前暂停状态解读。

训练完整门槛：32 Hz、80 秒四通道上下文、10 秒目标；至少 4 小时不重复有效监督、1,440 窗、输入覆盖 ≥80%、已知标签比例 ≥80%，并完成原件、时钟、模型读取和完整去重审查。专项外部评估可使用另外明确核验的子集，不能替代全库训练准入。

## 已有逐项结论

- **SIGNAL_ONLY_VERIFIED_EVENT_SUPERVISION_HELD**：Frozen full-source, CURRENT and bounded-dedup audit already completed; event supervision remains held: minute_labels_cannot_define_current10s_scalar_truth; only_minute_presence_labels_no_event_onset_duration

原始记录、别名依据、检查日期及证据文件路径均在 [metadata.json](metadata.json)；同一来源的镜像/版本不额外计原始夜。目录合并仅用于导航，并未完成波形或受试者去重。

## 后续处理

先明确本来源能支持的具体实验，再核对访问条件与文件清单。合法公开且有明确用途的部分模态数据也可抽样、适配并保留；只因缺少完整四通道或标签不再丢弃目录条目。已证实为重复、纯代码或无关资料的来源不反复下载。晋升完整类别必须附逐记录通过清单和完整证据。

[返回部分符合目录](../README.md) · [分类标准](../../catalog/two_tier/POLICY.md)

## 仓库中的实际文件

历史已发布文件现已按来源归入本目录的 `data/previous_publication/`，由 Git LFS 保存。原始文件与处理后的信号在路径和 [PAYLOADS.json](PAYLOADS.json) 中分别标明；同一内容继续复用原 LFS SHA256，不重复增加 sample。此次是归档位置整理，不代表重新通过波形质控或训练准入。旧路径保留以兼容历史读取器。
