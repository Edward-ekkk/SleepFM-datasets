<!-- partial-round001-current -->
**2026-12-06 广泛收集恢复：** 已完成 BIDMC、BOAS、SIM_APNOEA、CPAP_CIRCUM 的部分数据下载与核查；每源 README 已更新，完整训练新增仍为 0。详见[本轮实际结果](dataset/catalog/two_tier/round001/README.md)。
<!-- /partial-round001-current -->

# SleepFM 数据来源与模型适配目录

当前按两类阅读，每个来源都有独立 README：

- [完全符合当前模型标准](dataset/fully_compatible/README.md)：只放已完成逐夜完整核验的来源子集。
- [部分符合及待核来源](dataset/partially_compatible/README.md)：包括已适配待终审、缺通道/标签、质量不足、特殊人群和之前排除的来源。

现有 15 个已持有数据/适配来源在部分符合目录首页展示。全量来源卡片还包含论文、镜像、待核线索和非数据命中，不能把卡片数当数据集数或原始夜数。

**历史 1,108 条是质量候选，完整去重终审尚未结束；完全符合目录目前没有正式晋升条目。** 已完成的限定条件模型实验继续保留。

[长期目标和工作清单](dataset/catalog/two_tier/WORKLIST.md) · [分类标准](dataset/catalog/two_tier/POLICY.md) · [目录统计](dataset/catalog/two_tier/SUMMARY.json) · [历史读取包](dataset/experiment_ready/README.md) · [数据署名与许可](dataset/ATTRIBUTION.md)

本次重整不复制原始波形、不修改模型权重和训练划分、不增加样本数。数据下载和再分发按各来源条件执行，受限来源只公开说明与允许公开的材料。
