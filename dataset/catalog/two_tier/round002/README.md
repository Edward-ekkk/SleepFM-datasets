# 连续收集与原件归档 · 第二批

本批是检查点，完成后继续下一来源；持续执行规则见 [WORKLIST](../WORKLIST.json)。

| 工作 | 已完成 | 不应混淆的口径 |
|---|---|---|
| 归档恢复 | 上一批 356 个文件真实上传；历史公开 5,338 个载荷文件归入 14 个来源目录 | 路径整理不增加原始夜，原始与预处理角色在 PAYLOADS 分开标识 |
| BOAS 扩展 | 新增 17 夜全核；累计 20 夜，19 夜有双气流，来自 12 人 | 双气流不是两夜，多夜同人须分组；缺人工呼吸事件 |
| WoW 新来源 | 整包及 120 原始 CSV 全核，30 采集组，作者 4 人 | 短时清醒实验；48 个 CSV 有非递增时刻；不算睡眠夜 |
| Cardiorespiratory 恢复 | 132 MAT 全核，50 人中 41 人有 RESP | 清醒屏气实验；标签单位冲突，转换暂停 |
| 严格新增/旧池修复 | 均为 0 | 归档和诊断读取不等于最终训练准入 |

上述源分别有独立 README、读取代码、逐文件哈希和原件。文件位于 `partially_compatible/<来源>/data/`，原件通过 Git LFS 发布。APSAA 等不允许再分发的源保留说明与合法获取方式。缺少当前 Git 原件的历史条目没有被凭空恢复。

两个服务器 SSH 路由不可达，DCSM 已有 153 GB 原件等待转移重试，不重复下载。下一批 PhysioNet 部分模态核查已启动，不等待服务器。

[统计](SUMMARY.json) · [BOAS](../../../partially_compatible/BOAS/README.md) · [WoW](../../../partially_compatible/WOW_RESPIRATION/README.md) · [Cardiorespiratory](../../../partially_compatible/CARDIORESPIRATORY_DB_V3/README.md) · [旧文件迁移审计](legacy_payload_regrouping.json)
