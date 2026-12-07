# 第三批检查点：PhysioNet 部分来源

CEBSDB 固定 3 条清醒记录、Sleep-EDF 固定 3 条 PSG/分期配对完成下载和原生读取核验，均归入部分符合。23 个文件包括波形、标注、作者说明和校验清单，不是 23 夜。严格准入、旧池修复和模型新实验均为 0。

[CEBSDB](../../../partially_compatible/github_1359042545/README.md) 保留头部初值与实际样本不一致；[Sleep-EDF](../../../partially_compatible/SLEEP_EDF/README.md) 保留 1 Hz 呼吸限制及超出波形范围的未知分期。读取器不伪造呼吸事件。

本轮完成不停止，第四批 Zenodo 传感器原件已取得并继续逐条检查。

[统计](SUMMARY.json) · [下载体清单](DOWNLOAD_MANIFEST.json) · [连续工作清单](../WORKLIST.json)
