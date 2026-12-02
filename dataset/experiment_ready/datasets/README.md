# 按数据集组织的实验说明

这里汇总正式 [EXPERIMENT_INDEX.json](../EXPERIMENT_INDEX.json) 各批次 `event_registry` 和 `inference_registry`，提供每个来源的独立中文 README。核对日期：2026-12-01。

**12 个已录入来源；1,475 条事件监督原始记录；1,613 条信号推理原始记录。** 事件记录是推理记录的子集，额外 138 条仅能做信号推理，不能计入 2,000 条事件监督目标。目标尚缺 525 条；这些数量不是独立人数，滑窗、镜像、评分版本和重复容器不另计数。

| 数据集说明 | dataset_id | 事件记录 | 推理记录（含事件） | 准入用途 |
|---|---|---:|---:|---|
| [PhysioNet Challenge 2018：成人 PSG 呼吸事件](PHYSIONET_2018/README.md) | `PHYSIONET_2018` | 993 | 993 | 事件监督及信号推理 |
| [PSG-Audio：原始人工 RML 呼吸事件](PSG_AUDIO/README.md) | `PSG_AUDIO` | 278 | 283 | 事件监督及信号推理 |
| [iSLEEPS：缺血性卒中患者 PSG](isleeps_combined/README.md) | `isleeps_combined` | 88 | 88 | 事件监督及信号推理 |
| [APSAA：音频与呼吸多导同步数据](APSAA/README.md) | `APSAA` | 32 | 32 | 事件监督及信号推理 |
| [OSASUD：卒中单元阻塞性呼吸暂停数据](OSASUD/README.md) | `OSASUD` | 30 | 30 | 事件监督及信号推理 |
| [UCDDB：都柏林睡眠呼吸暂停数据](UCDDB/README.md) | `UCDDB` | 25 | 25 | 事件监督及信号推理 |
| [Robin neonatal：Robin 序列新生儿心肺记录](neonatal_robin/README.md) | `neonatal_robin` | 19 | 19 | 事件监督及信号推理 |
| [PSG-IPA：多评分者 PSG](PSG_IPA/README.md) | `PSG_IPA` | 10 | 20 | 事件监督及信号推理 |
| [Apnea-ECG：8 条呼吸伴随信号](APNEA_ECG/README.md) | `APNEA_ECG` | 0 | 8 | 仅信号推理；事件 HOLD |
| [RichSleep：四通道信号推理数据](RICHSLEEP/README.md) | `RICHSLEEP` | 0 | 24 | 仅信号推理；事件 HOLD |
| [Pediatric PSG：新生儿及幼儿 9 条信号记录](pediatric_psg9/README.md) | `pediatric_psg9` | 0 | 9 | 仅信号推理；事件 HOLD |
| [Respiration insomnia：失眠呼吸信号](respiration_insomnia/README.md) | `respiration_insomnia` | 0 | 82 | 仅信号推理；事件 HOLD |
| **合计** | | **1,475** | **1,613** | |

PSG-Audio 已推送的 `event2000_psgaudio_legacy_b008` / 1167 尚未完成发布收尾、未进入正式总索引，因此不在上述数量内。准入状态以正式总索引及其哈希绑定 registry 为准，不能通过扫描目录中全部文件夹推算数量。

四通道是当前呼吸模型需要的 Flow / SpO2 / Thor / Abdo，并不保证完整 PSG 模态或可用的睡眠分期、TST、AHI。接口统一不代表传感器、人群和事件定义等价；尤其 Robin 新生儿域、卒中域、鼻压力/热敏域以及诊断/CPAP 混合域应分别设计实验。各 README 列明原生通道、时钟、标签范围、许可和读取方式。

数据目录可作为独立仓库根，或保留在旧仓库的 `dataset/` 下。各页使用相对链接，读取样例识别这两种根目录布局。可再分发波形通过 Git LFS 取得；APSAA 限学术非商业且禁止未经同意再分发，因此只公开清单、读取器和验证证据，必须从官方源重建到私有缓存。

去重涵盖已登记的 5,542 条 MESA/MrOS 波形及逐批公开比较对象。SHHS 的 8,020 条对照限于原 EDF 容器哈希，未完成全量波形去重；不能据此证明所有人群身份独立。读取/CPU 数值验证已完成，但未进行新模型训练、泛化评估或临床 AHI 验证。

[全部正式记录](../ALL_READY_RECORDS.md) · [原始批次入口](../README.md) · [来源署名和许可](../../ATTRIBUTION.md)
