# 第 119 批　双气流与信号丢失检索

2026 年 12 月 16 日。新增 2 项部分符合来源，共 3 份文件。新增整夜 PSG、修复已有记录、严格准入各 0 条。1,108 条历史候选状态不变，累计通过终审 0 / 2,000。

| 研究及原件 | 临床如何采集 | 实际可下载的内容 |
|---|---|---|
| [西班牙 PASHOS](../../../partially_compatible/PASHOS_BARCELONA_HSAT/README.md) | 居家鼻导管和血氧，之后在睡眠中心做呼吸检查或 PSG | DOCX 中的 3 张筛查和统计附表。缺逐夜信号和事件时间 |
| [澳大利亚妊娠期研究](../../../partially_compatible/WILSON_PREGNANCY_SDB/README.md) | 实验室或便携 PSG，技师评分 | 母体结局及血压工作簿。RDI 含呼吸努力相关微觉醒，不能当作 AHI。无配套 PSG 和逐次事件 |

[附件详情](attachments.json)和[复核脚本](check.py)记录三个文件的大小、MD5、SHA-256 和结构。脚本使用 Python、requests、openpyxl。居家筛查表原件按发布许可归档。个体结果表仅保留官方地址和统计结构。

## 双气流检索覆盖了哪些材料

[检索证据](search.json)列出查询地址、响应状态及哈希。DataCite 共收到 642 条，合并为 618 个 DOI。Europe PMC 共收到 464 条，对应 458 个不同的 PMC 全文标识。鼻压与热敏相关查询的 276 条结果采用六段互不重叠的发表时间区间获取，早期分页里的 100 条未重复计算。

按标识、标题及既有登记初筛后尝试读取 399 份开放全文，自动提取成功 397 份。另 1 份改由 Europe PMC 取回，未计入自动提取。1 份会议摘要合集超过提取程序的单文件大小限制。27 篇命中仓库链接或数据公开措辞，其中可能包含引用、方法程序、需申请的资料和重复来源。尚未逐篇确认全部 27 项。

- [有真实血氧丢失的研究](../../../partially_compatible/PRIMARY257_HCMC_PSG185_ZSAG247/README.md)已登记。能取得汇总表，原始临床信号仍需申请。
- [COPD 睡眠研究](../../../partially_compatible/COPD_OSA_STATISTICAL_OUTPUTS/README.md)、[ANPHY](../../../partially_compatible/ANPHY/README.md)和[睡眠呼吸表型代码](../../../partially_compatible/GH148-OSA_PHENOTYPING/README.md)与既有条目重合。
- 另有两所德国院校返回网页验证，一处美国院校返回 HTTP 418。这些结果只说明这次未取到文件，不作永久排除。

## 接下来优先做什么

按[下一步清单](next.json)跟进其余开放原件和双气流评分发布，区分真实掉线标记与作者模拟扰动。对 1,108 条候选继续分来源核对原始质控和训练参考覆盖。本批沿用[逐条监督表](../round118/candidates.csv)和 [UCDDB 复算](../round118/ucddb_compare.json)，不重复计作新实验。

[241 项材料的下载入口](../../cloud_archive/downloads/source_links.md) · [第 118 批](../round118/README.md) · [长期任务](../WORKLIST.md)
