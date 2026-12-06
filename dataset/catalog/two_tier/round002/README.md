# 连续收集与原件归档 · 第二批检查点

批次只用于保存进度；完成本批后继续下一项。用户要求的是持续搜索、下载、分类和发布，不能因一轮检查结束而停止。

## 原件归入两类目录

上一批 356 个文件已上传到各来源的 `data/`，提交 590aeb37；包括原始波形、标签、说明和校验文件。另将历史公开发布的原始/预处理信号、窗口计划和标记按来源归入 `data/previous_publication/`；各来源 PAYLOADS.json 明确文件角色。文件路径整理不增加原始记录数，旧读取路径保留。

历史清单里缺少当前 Git 原件的条目以及跨来源共享证据没有被凭空补造，见 [迁移审计](legacy_payload_regrouping.json)。APSAA 等不可再分发原件继续仅保留来源、私有下载方式与限制；用户授权不能替代原作者的分发条件。

## 搜索、下载与核查继续进行

- BOAS 其余 17 个双气流候选的固定头部和物理标定均通过，逐夜下载及波形、人工分期时间轴检查正在继续；仍没有呼吸事件真值。实时逐夜检查点见 [BOAS_expansion.json](BOAS_expansion.json)。
- 新增 [WoW 可穿戴呼吸](../../../partially_compatible/WOW_RESPIRATION/README.md)：已取得整个原始 ZIP，并解析 120 个 CSV、30 个采集组。公开原件与读取器一并保存；时间戳问题逐项记录。
- Cardiorespiratory DB 的原呼吸实验 ZIP 正在下载核查；这是此前排除来源的部分用途恢复，不计夜间事件训练记录。
- DCSM 已有服务器原件，两个已有 SSH 路由均暂时不可达，转移保留为待重试。继续处理其他公开来源，不重新下载 153 GB。

[实时统计](SUMMARY.json) · [连续工作清单](../WORKLIST.json) · [完全符合](../../../fully_compatible/README.md) · [部分符合](../../../partially_compatible/README.md)
