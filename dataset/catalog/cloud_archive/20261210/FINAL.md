# 睡眠数据原始文件下载与核验

<!-- chat-archive-summary -->
**截至本次补迁，公开可恢复 8,508 份不同文件内容，合计 67.12 GB。** [本次逐来源对账、直接下载与保留原因](chat_review.md)
<!-- /chat-archive-summary -->

点击来源页中的文件名即可单独下载。每份原件保留作者发布时的字节和文件名，作者原先发布为 RAR 或 ZIP 的文件也保留该格式。原始路径数包含同一内容的不同命名，按 SHA-256 统计的文件数合并这些重复项。同一夜可能有波形、不同评分员的标签和说明文件。

本次补迁前，将旧 Git LFS 与下列五批公开下载回执按 SHA-256 合并，共可恢复 **8,244 份不同内容，64,393,868,415 字节（64.39 GB）**。其中包括波形、标注、附件、历史适配材料以及一个空文件。第一批与旧 LFS 有 6 份内容相同，合计 105,985,360 字节，已在总数中扣除。[按批次去重的容量与回执明细](verified_totals.json)

| 批次 | 收录内容 | 下载与校验 |
| --- | --- | --- |
| 1 | CAP、EITprocessing、RespDB、嗅觉面罩气流，共 22 份原件，2,306,540,067 字节 | [Release](https://github.com/Edward-ekkk/SleepFM-datasets/releases/tag/originals-20261210-01) · [逐件校验](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/originals-20261210-01/PUBLIC_READBACK.json) |
| 2 | 10 个来源，672 条路径、671 份不同内容，6,386,135,354 字节 | [来源与下载入口](README.md) · [逐文件清单](direct_files.json) |
| 3 | PSG-IPA、iSLEEPS 和 Respiration in insomnia，625 条路径、624 份不同内容，21,184,444,647 字节 | [逐文件清单](final_originals.json) · [逐件校验](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/DIRECT_READBACK.json) |
| 4 | 12 个来源，257 条路径、253 份不同内容，427,471,272 字节 | [逐文件清单](supplementary_originals.json) · [逐件校验](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-04/DIRECT_READBACK.json) |
| 5 | 一项 OSF 研究的 5 份心搏与慢波分析结果表，91,381 字节 | [逐文件清单](author_analysis_tables.json) · [逐件校验](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-05/DIRECT_READBACK.json) |

第二批的 `PressureFlow.rar` 超出单个 Release 附件大小限制，文件清单同时提供作者的完整单文件入口和可校验的 GitHub 分卷。第三批的 625 条路径均可从 GitHub 单独下载。

## 第三批按来源下载

| 来源 | 原始路径 | 不同内容 | 包含的文件 |
| --- | ---: | ---: | --- |
| [iSLEEPS](../../../partially_compatible/isleeps_combined/README.md) | 100 | 100 | 100 份整夜 EDF 波形。每夜评分工作簿和临床总表保留作者入口。 |
| [PSG-IPA](../../../partially_compatible/PSG_IPA/README.md) | 520 | 519 | 20 份波形 EDF 和 500 份标注 EDF。文件名保留自动、半自动和评分员信息。 |
| [Respiration in insomnia](../../../partially_compatible/respiration_insomnia/README.md) | 5 | 5 | 作者已打包的五份原始 RAR。 |

## 第四、五批按来源下载

| 来源 | 原始路径 | 可以下载的内容 |
| --- | ---: | --- |
| [ASPEN](../../../partially_compatible/ASPEN_7/README.md) | 9 | 7 个 WFDB 技术头和 2 个同内容、不同原名的 DAT。 |
| [CAP](../../../partially_compatible/CAP/README.md) | 1 | 研究编号、性别和年龄表。 |
| [COVISLEEP](../../../partially_compatible/COVISLEEP/README.md) | 39 | 原始睡眠分期 CSV，其中 36 份内容不同。 |
| [Metzner 等论文补充数据](../../../partially_compatible/FIGSHARE_17113664/README.md) | 3 | 三份包含整夜 EEG 和人工分期的原始数组。 |
| [HBVI](../../../partially_compatible/HBVI/README.md) | 17 | 汇总统计、相关性与模型结果表。 |
| [睡眠磨牙 PPG](../../../partially_compatible/PPG_RAW/README.md) | 1 | 原作者发布的 PPG 数据 RAR。 |
| [PSG-IPA](../../../partially_compatible/PSG_IPA/README.md) | 1 | 作者的受试者总体说明。 |
| [RichSleep](../../../partially_compatible/RICHSLEEP/README.md) | 1 | 作者的采集及文件说明。 |
| [Sleep-EDF](../../../partially_compatible/SLEEP_EDF/README.md) | 179 | 专家睡眠分期，每份标注都已与 PhysioNet 原件比对。 |
| [Sleep Time Series](../../../partially_compatible/SLEEP_TIME_SERIES/README.md) | 1 | 作者发布的脑区时间序列。 |
| [EEG 解析器示例](../../../partially_compatible/SOURCE_psbrandt_edf-parser/README.md) | 1 | 与 PhysioNet EEGMMI 对应的短时基线 EEG。 |
| [Wesper](../../../partially_compatible/WESPER/README.md) | 4 | 2 份信号及 2 份评分。 |
| [OSF 心搏与慢波研究](../../../partially_compatible/OSF_CARDIAC_RELAXATION_JN7AR/README.md) | 5 | 作者正式发布的分析表，保留原列、原名和原始字节。 |

另核对了三种可穿戴呼吸带的两次发布，104 份信号工作簿的内容全部相同，保留旧版信号和新版作者入口。[版本差异及作者下载链接](../../../partially_compatible/THREE_BELT_RESPIRATION/README.md)

## 恢复与实验使用

在仓库根目录运行以下命令即可下载一个文件。脚本检查字节数与 SHA-256 后写入输出路径。把 `--output restored` 换成 `--list` 可以只查看清单。去掉 `--file` 参数可以选择一个来源的所有原件。[恢复脚本](../../../scripts/restore_release_originals.py)

```bash
python dataset/scripts/restore_release_originals.py --manifest dataset/catalog/cloud_archive/20261210/final_originals.json --source respiration_insomnia --file SpO2_txt.rar --output restored
```

模型能使用的通道、事件标注和可评子集见各来源 README。完成逐记录终审的子集单独收录在[完全符合目录](../../../fully_compatible/README.md)，其他来源见[部分符合目录](../../../partially_compatible/README.md)。
