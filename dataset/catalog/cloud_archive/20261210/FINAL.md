# 睡眠数据原始文件下载与核验

点击来源页中的文件名即可单独下载。每份原件保留作者发布时的字节和文件名，作者原先发布为 RAR 或 ZIP 的文件也保留该格式。原始路径数包含同一内容的不同命名，按 SHA-256 统计的文件数合并这些重复项。同一夜可能有波形、不同评分员的标签和说明文件。

| 批次 | 收录内容 | 下载与校验 |
| --- | --- | --- |
| 1 | CAP、EITprocessing、RespDB、嗅觉面罩气流，共 22 份原件，2,306,540,067 字节 | [Release](https://github.com/Edward-ekkk/SleepFM-datasets/releases/tag/originals-20261210-01) · [逐件校验](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/originals-20261210-01/PUBLIC_READBACK.json) |
| 2 | 10 个来源，672 条路径、671 份不同内容，6,386,135,354 字节 | [来源与下载入口](README.md) · [逐文件清单](direct_files.json) |
| 3 | PSG-IPA、iSLEEPS 和 Respiration in insomnia，625 条路径、624 份不同内容，21,184,444,647 字节 | [逐文件清单](final_originals.json) · [逐件校验](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/DIRECT_READBACK.json) |

第二批的 `PressureFlow.rar` 超出单个 Release 附件大小限制，文件清单同时提供作者的完整单文件入口和可校验的 GitHub 分卷。第三批的 625 条路径均可从 GitHub 单独下载。

## 第三批按来源下载

| 来源 | 原始路径 | 不同内容 | 包含的文件 |
| --- | ---: | ---: | --- |
| [iSLEEPS](../../../partially_compatible/isleeps_combined/README.md) | 100 | 100 | 100 份整夜 EDF 波形。每夜评分工作簿和临床总表保留作者入口。 |
| [PSG-IPA](../../../partially_compatible/PSG_IPA/README.md) | 520 | 519 | 20 份波形 EDF 和 500 份标注 EDF。文件名保留自动、半自动和评分员信息。 |
| [Respiration in insomnia](../../../partially_compatible/respiration_insomnia/README.md) | 5 | 5 | 作者已打包的五份原始 RAR。 |

## 恢复与实验使用

在仓库根目录运行以下命令即可下载一个文件。脚本检查字节数与 SHA-256 后写入输出路径。把 `--output restored` 换成 `--list` 可以只查看清单。去掉 `--file` 参数可以选择一个来源的所有原件。[恢复脚本](../../../scripts/restore_release_originals.py)

```bash
python dataset/scripts/restore_release_originals.py --manifest dataset/catalog/cloud_archive/20261210/final_originals.json --source respiration_insomnia --file SpO2_txt.rar --output restored
```

模型能使用的通道、事件标注和可评子集见各来源 README。完成逐记录终审的子集单独收录在[完全符合目录](../../../fully_compatible/README.md)，其他来源见[部分符合目录](../../../partially_compatible/README.md)。
