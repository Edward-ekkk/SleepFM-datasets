# Dreem Open Datasets — existing originals and restoration status

## [第 118 批核对](../../catalog/two_tier/round118/README.md)

[后续论文](https://pmc.ncbi.nlm.nih.gov/articles/PMC12999980/)提到呼吸事件评分。目前已有 [Dreem 公开件](https://zenodo.org/records/15900394)结构核查不能确认对应原始四路和人工事件文件一同发布。论文使用的资料范围不能直接代替公开文件清单。 本批未新增严格准入记录。

**部分符合：已有历史原件结构审计，本轮没有新增下载或恢复转移。**

[Zenodo 官方数据](https://zenodo.org/records/15900394) · [作者项目](https://github.com/Dreem-Organization/dreem-learning-open)，DOD-H / DOD-O，公开发布标注 MIT。

历史审计实际覆盖 DOD-H 25 条、DOD-O 49 条，共74/81个原始 HDF 成员：已核完整成员哈希、CRC和HDF结构，未发现模型四路及非空临床呼吸事件。该结果不是全波形质量筛选或完整训练集去重，不能将74条当成事件监督夜。

本次按“复用已持有原件”的原则尝试定位原服务器文件，已有 lab-server 连接被拒绝，原件转移数为0。保留原审计与恢复状态，不为提高下载计数重新取得同一批大文件。应用队列继续其他公开来源。

睡眠分期可以支持分期研究，但不能用空事件字段产生整夜呼吸阴性真值。作者还说明发布中的一个额外 DOD-O 文件缺少共识分期；发布文件数、论文人数和可评记录数应分开使用。

[本次恢复核查](../../catalog/two_tier/round014/DREEM_existing_original_recovery.json) · [已有74条结构审计](../../catalog/event2000/evidence/round232_dreem_native_body_scope.json) · [历史来源证据](metadata.json)

## 公开版本与呼吸事件论文的区别

2026 年 ABED 论文报告在 DREEM 的 55 份 PSG 上利用五位专家的呼吸事件进行评估，数据声明将 PSG 链接到 Zenodo。发布者列出的 DOD 为睡眠分期数据；仅凭该论文不能确认 Zenodo 提供上述呼吸事件文件。目录保留原来的部分符合结论。[ABED 论文](https://www.nature.com/articles/s41467-026-69163-z) · [DOD 发布入口](https://zenodo.org/records/15900394)
