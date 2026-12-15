# 第 95 批 | 双气流研究、头带分期与真实采样缺口

2026-12-15 · **新增严格准入 0 条，已有记录修复 0 条。** 新增 13 项公开论文附件，另从 5 条已有线索找到文件。训练参考未能完整比对。历史质量候选 1,108 条仍需终审，不能当作本批通过数。

## 现阶段可做的实验

[多部位 PPG 与心电](../../../partially_compatible/github_1240260705/README.md)可用于复核不同设备在同一时段的时间戳缺口。只检查一个编号，不能推断整个人群。以部位为单位计数，同一时段可能在多行出现。

| 位置 | 间隔大于 1 秒且不超过 60 秒 | 同期至少两处其他部位和心电仍有采样 | 其中最长间隔（秒） |
|---|---:|---:|---:|
| 耳饰 | 156 | 127 | 32.786 |
| 项链 | 114 | 69 | 21.519 |
| 戒指 | 308 | 160 | 11.740 |
| 手表 | 49 | 13 | 11.744 |
| 合计 | 627 | 369 | 32.786 |

先报告原始时钟回跳，再用排序后的时间戳计算间隔。第三列仅计作者给出的共同时间段内、其他至少两个部位和参考心电各达到预期采样数 80% 的情况。这个门槛只用于旁证。时间戳间隔没有说明光学探头是否脱落，也不能直接外推到鼻压。详见[逐段统计](wear_checks.json)及[两版本清单](version_compare.json)。

| 其他既有来源 | 实际下载或检查结果 | 结论 |
|---|---|---|
| [Dreem 头带](../../../partially_compatible/github_656933738/README.md) | 两份 EDF 合计 59,309 秒，文本有 570 和 1,406 个分期 | 三轴呼吸信号不能分别当作气流和双带。绝对时钟未对齐，MAT 最后重复标签不延长时长 |
| [RML 及 EDF](../../../partially_compatible/github_852183962/README.md) | 33 路头部恰好用完文件全部 8,704 字节，波形为零 | 两份 RML 仅提供分期，不能恢复呼吸事件 |
| [脉搏传导时间 PPG](../../../partially_compatible/DC-1fc79857e73d/README.md) | 六次活动 2,947.438 秒，4,180 个心拍标记 | 六份数据与教学仓库同源。三份头文件差别仅为换行 |
| [COPD 分类片段](../../../partially_compatible/github_1125852973/README.md) | 1,916 行中有 1,911 种信号，每行 256 点 | 疾病分类与逐次呼吸事件的标注单位不同 |

## 双气流和论文附件

[北京双中心研究](../../../partially_compatible/SUPP_PMC13791171/README.md)最接近采集条件对照的要求。54 名成人完成两次测量，方法含鼻压、热敏、胸腹、血氧与人工评分。公开文档提供图表。原始信号和人工评分需申请，未纳入配对夜数。

六条 Europe PMC 查询返回 79 项，有 DOI 的不同 PMC 记录 78 项。去除重复和已知来源、按题名筛选后核对 43 份全文 XML，打开 13 份附件。[检索与全文依据](literature.json)包含 XML 摘要值与结构化附件字段。部分下载链接来自文内而非该字段，成功读取的地址见[文件清单](receipts.json)。

| 来源与原件 | 核查结果 |
|---|---|
| [未治疗睡眠呼吸暂停与心脏结构](../../../partially_compatible/SUPP_PMC13805643/README.md) | 压缩包内仅一份 PDF，未提供实测气流与逐事件标注。 |
| [内耳功能障碍患者的睡眠检查](../../../partially_compatible/SUPP_PMC12286230/README.md) | 压缩包内一份统计 PDF，原始数据需联系作者。 |
| [智能手机惯性传感器与 PSG 对照](../../../partially_compatible/SUPP_PMC12037849/README.md) | DOCX 含三张表，个体原始数据需申请。 |
| [睡眠呼吸障碍与脑电节律](../../../partially_compatible/SUPP_PMC13284422/README.md) | DOCX 有五张表，原始数据需申请。 |
| [RBDtector 外部验证](../../../partially_compatible/SUPP_PMC12592818/README.md) | DOCX 含三张表，原始记录需申请。 |
| [梅奥诊所慢波与淀粉样蛋白研究](../../../partially_compatible/SUPP_PMC11487750/README.md) | DOCX 含八张统计表，原始数据限合资格研究者申请。 |
| [RBDtector 软件与移动睡眠监测](../../../partially_compatible/SUPP_PMC9719467/README.md) | ZIP 中有 20 个 Python 文件、一份配置与一份文档，未运行代码。PSG 受同意及审批条件限制。 |
| [阻塞性睡眠呼吸暂停与步态影像](../../../partially_compatible/SUPP_PMC12034934/README.md) | DOCX 为三张步态表，原始资料需申请。 |
| [特发性肺纤维化与睡眠呼吸障碍](../../../partially_compatible/SUPP_PMC12745840/README.md) | 公开 DOCX 没有 PSG 或逐事件文件，原始资料需申请。 |
| [加拿大慢性疼痛患者阿片用药与 PSG](../../../partially_compatible/SUPP_PMC6936992/README.md) | 公开 PDF 共 13 页方法及表格，原始资料需申请。 |
| [心律规则性与嗜睡](../../../partially_compatible/SUPP_PMC4393025/README.md) | 核对的五页 PDF 说明时频方法，未确认公开时序原件。 |
| [北京双中心常氧与低氧配对 PSG](../../../partially_compatible/SUPP_PMC13791171/README.md) | 公开 DOCX 含 11 张表及图，原始资料需申请，不能累计为 108 条实验记录。 |
| [口腔矫治前后气道模拟](../../../partially_compatible/SUPP_PMC6853319/README.md) | 公开工作簿有八张工作表，汇总 AHI 和模拟值不能恢复实测气流和人工事件。 |

## 文件比对与复核

[上批队列](../round094/next_github.json)的 113 条线索均核对项目说明，44 份带文件线索的项目递归目录共有 11,511 个文件条目。其余项目仅按说明及上游资料判断。[项目记录](repository_checks.json)的 i 与上批队列从 0 开始的下标一致。[多仓库同内容文件](shared_blobs.json)仅比较大于 256 字节的常见信号和数据文件。共用文件可能只是示例，不能判定为同一人。另有三对不同存储文件的 PPG 数值完全一致，详见[试读](extras_checks.json)。

下列命令以工作目录保存公开文件，按 SHA-256 与字节数校验。使用 Python 3、numpy、scipy、requests 和 wfdb。运行时请遵守原发布方条件。脚本不解包执行作者代码，不写入训练集。

    python signals.py WORK
    python check_devices.py WORK
    python check_extras.py WORK

[信号和分期](signals.py) · [设备时钟](check_devices.py) · [附件和抽样比较](check_extras.py) · [RML](rml_checks.json) · [头带](headband_checks.json) · [PPG](ptt_checks.json) · [COPD](copd_checks.json)

## 下一步

[历史 DOI 待查表](datacite_queue.json)有 962 项，其中 30 项优先核对呼吸及相关设备，255 项核对睡眠情境，676 项低优先级，1 项明确来自已有训练来源，已标为跳过。先查新公开的临床配对文件，避免按过往索引顺序逐项下载无关数据。

[本批统计](SUMMARY.json) · [长期任务](../WORKLIST.md) · [下载索引](../../cloud_archive/downloads/source_links.md)
