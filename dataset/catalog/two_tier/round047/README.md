# 从临床注册号追到实际下载文件

ClinicalTrials.gov 三组查询分别返回 101、65、92 个条目，按注册号合并后共 **241 项研究**。其中 100 项声明有意共享个体数据，另有 61 项明确不共享、14 项未决定、66 项未说明。共享声明会包含未来计划、作者申请和受限数据库，不能直接换算为公开数据集。沿注册信息、成果论文、作者门户找到以下资料。[查询式、注册号和重点跟进项](registry.json)

| 来源与公开内容 | 实际用途 | 严格新增夜 |
|---|---|---:|
| [希腊塞萨洛尼基](../../../partially_compatible/THESSALONIKI_NONLINEAR_PSG/README.md) · 含 135 人 AHI 的原始 XLS，97 人有 TST | 患者级人工评分汇总与临床特征；未提供整夜波形和逐次事件 | 0 |
| [布拉格呼吸频率](../../../partially_compatible/PRAGUE_SMARTWATCH_RESP_RATE/README.md) · 58 个同步 MAT | 可比较清醒手表与气流、心电、CO₂ 推算的频率。4 名因信号丢失排除者未发布 | 0 |
| [布拉格受控低氧](../../../partially_compatible/PRAGUE_SMARTWATCH_HYPOXEMIA/README.md) · 三款手表，各 18 人 × 16 个测量时段 | 有真实空读数；Apple 一行区间不一致，读取器将其标出 | 0 |
| [布拉格夜间试验](../../../partially_compatible/PRAGUE_SLEEPRESPRATE_NCT07977554/README.md)和[苏黎世侧倾床](../../../partially_compatible/ETH_SIDEBED_NCT04265118/README.md) | 已登记共享计划，未核实可下载夜间四通道与人工事件文件 | 0 |

本批新增 5 张来源卡片，3 项取得可读数据，共 5 个作者原文件，另 2 项保留待发布线索。论文报告人数、测量点、Excel 行数均未计为独立原始夜。未修复既有事件监督夜，未新增模型实验。希腊表按 CC BY 原样公开；捷克文件保留官方 HTTPS 下载路径和校验值。[文件校验和缺失情况](file_checks.json) · [持续队列](../WORKLIST.md)
