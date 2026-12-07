# SleepFM 数据来源与模型适配目录

按你要求分为两个目录，每个数据集/来源均有独立 README：

- [完全符合当前模型标准](dataset/fully_compatible/README.md)：仅收录完成全部逐记录终审的子集。
- [部分符合及待核来源](dataset/partially_compatible/README.md)：保存有部分用途、缺通道/标签/质量条件的原件，以及历史排除来源的说明。

**按用途核查：12个来源已有当前四通道模型适配和实际推理，其中7个有成人原生人工事件对照实验；正式训练终审仍为0。** 不是所有来源或所有记录都能直接用于相同实验。详见[逐源可用性清单](dataset/catalog/two_tier/usability_audit_20261207/README.md)。

本次核查覆盖67个材料来源：原66个已有材料条目，加一个此前归在reviewed_source的已公开相位派生来源。它们不是67个独立临床队列；本次没有新增采集或模型推理。

当前 66 个来源标记为已有原件或适配材料，优先展示在部分符合首页。其余来源卡片包括候选、镜像、受限来源、派生附件和非数据命中，卡片数不是数据集数或原始夜数。

全库 56 个来源目录有公开 LFS 原件或原始附件清单，共 6754 个文件条目、6670 个不同文件哈希。该统计与上述材料标签并非包含关系：此次核查为55个重合来源加1个派生来源。文件中包含信号、标签和表格附件，不能换算成独立睡眠夜；[文件身份核对](dataset/catalog/two_tier/PAYLOAD_IDENTITY_AUDIT.json)也不代替波形或受试者去重。

原件按来源放在 `dataset/partially_compatible/<来源>/data/`，各源 `PAYLOADS.json` 列出文件角色、来源与 SHA256。Git LFS 保存大文件实际内容；下载时需取得 LFS 文件体，指针不是波形。已将历史公开的 5,338 个数据及配套文件归入 14 个来源目录，这是归档恢复，不是新增 5,338 夜。

**当前没有最终晋升到完全符合目录的记录；历史 1,108 条仍为质量候选，完整训练集去重等终审未结束。** 已完成的限定条件模型实验保留，部分信号读取不等于 TimeBase 或 AHI 评估通过。

[最新核查检查点](dataset/catalog/two_tier/round031/README.md) · [持续工作清单](dataset/catalog/two_tier/WORKLIST.md) · [机器队列](dataset/catalog/two_tier/WORKLIST.json) · [分类标准](dataset/catalog/two_tier/POLICY.md) · [旧实验读取包](dataset/experiment_ready/README.md)

执行规则是搜索、原件核查、下载、分类、更新 README 和发布后继续下一项，不因完成一轮而停下。新增来源、既有原件恢复、已有数据修复和严格训练准入分开统计。原件再分发遵循作者许可；受限原件保留取得方式与具体缺项。
