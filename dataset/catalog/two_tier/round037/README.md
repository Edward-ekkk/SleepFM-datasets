# 成人呼吸事件数据集介绍筛查 · 2026-12-11

这次新增 5 张部分符合来源卡。3 个研究的论文明确说明在同一次检查中同步采了鼻压与热敏，但目前没有一个可据此确认免申请下载整夜四路波形和人工事件。新增可公开取得的完整事件监督队列 0 个，新增严格准入 0 夜。按研究介绍筛查期间未下载或抽查任何单夜。

## 明确采了双气流的新线索

| 研究 | 规模和采集方式 | 初筛结论 |
|---|---|---|
| [越南睡眠医学会](../../../partially_compatible/VSSM_ALICE_PAIRED11/README.md) | 11 名成人整夜同时佩戴两台设备。Alice PDx 有热敏、胸腹带和血氧；NightOne 同时测鼻压。专业人员评分。 | 原件需向通讯作者申请。 |
| [西班牙 Río Hortega 医院](../../../partially_compatible/RIO_HORTEGA_PAIRED315/README.md) | 315 名受试者，鼻压与热敏均以 128 Hz 同步采集。医生按暂停和低通气规则判断严重度。 | 大学存储库提供论文。未找到免申请的逐夜波形和事件时间表，胸腹带的发布字段未说明。 |
| [美国休斯敦热成像研究](../../../partially_compatible/HOUSTON_TIRI_27/README.md) | 27 人，同步采集鼻压、接触式热敏、胸腹带和血氧；研究者逐种气流盲法判读。 | 有公开方法及示例，单次仅 1–2 小时，未定位开放的波形和标签。 |

另两个来源也有明确结论。[智利高海拔研究](../../../partially_compatible/CHILE_ALTITUDE_NCT02730143/README.md)在 21 名成人中多晚记录鼻压、胸腹带及血氧。作者公开了一份补充 PDF；未列出可直接取得的原始波形和事件表。[西班牙乳腺癌与居家呼吸监测研究](../../../partially_compatible/SDB_BREAST_FIG6936389/README.md)有 83 名女性、人工呼吸评分和公开数据存储入口，但 Figshare 文件清单只列一个 26,216 字节的 SPSS 统计文件。

## 可优先使用的既有来源

| 来源 | 发布者说明 | 用途与边界 |
|---|---|---|
| [APSAA](https://zenodo.org/records/14096541)、[iSLEEPS](https://www.nature.com/articles/s41597-026-06747-w)、[雅典 PSG-Audio](https://pmc.ncbi.nlm.nih.gov/articles/PMC8333307/) | 同夜双气流、胸腹努力、血氧及人工事件。 | 双气流比较优先。[原有队列的规模和访问说明](../round036/README.md) |
| [PAAWS](../../../partially_compatible/PAAWS/README.md) | 156 人、282 夜。官方代码本明确列出鼻压、胸腹 RIP、SpO₂，以及人工评分的呼吸暂停和低通气起止。 | 适合居家鼻压条件，使用官方 DRS 下载；发布方说明可能遇访问限流，并禁止公开镜像原件。[项目资料](https://www.paawsstudy.org/data.html) |
| [OSASUD](../../../partially_compatible/OSASUD/README.md) | 30 名住院卒中患者，鼻压、独立胸腹活动和血氧，医生逐秒标注呼吸暂停与低通气；作者说明实际采集中有噪声。 | 适合单鼻压及住院采集条件。文章未给出逐段传感器脱落或削顶真值。[数据论文](https://pmc.ncbi.nlm.nih.gov/articles/PMC9018698/) · [Figshare](https://doi.org/10.6084/m9.figshare.c.5630890) |
| [MGH / PhysioNet 2018](../../../partially_compatible/PHYSIONET_2018/README.md) | 官网列出 994 份训练记录、989 份测试记录。开放训练部分有气流、胸腹努力、血氧和专家事件。 | 仅训练部分可用于该项有监督对照。公开描述的通用气流通道不足以证明同夜双气流；NEMAR 重发沿用同一队列。[发布说明](https://archive.physionet.org/pn3/challenge/2018/) |

[DREEM](../../../partially_compatible/DREEM_DOD/README.md)也有容易混淆的版本信息。后续 ABED 论文报告使用 55 份有多位专家呼吸事件评分的 PSG。作者指向的公开 DOD 以睡眠分期为主，未找到这些呼吸事件同时发布的证据，保留部分符合结论。

## 搜索范围

DataCite 四组查询返回 37 个不同 DOI。Figshare 四次查询返回 9 条结果，PubMed 返回 27 篇题录。Europe PMC 两次查询返回 HTTP 503，随后改查 PubMed。不同平台可能指向同一研究，上述命中数不能相加作队列数。版本、再分析和镜像均不另计。下一项从机构仓库的原始数据发布说明入手，带申请要求的来源有新下载入口时再查。

[逐源字段和访问判断](sources.json) · [查询及结果](search.json) · [数量口径](SUMMARY.json) · [持续搜索清单](../WORKLIST.md)
