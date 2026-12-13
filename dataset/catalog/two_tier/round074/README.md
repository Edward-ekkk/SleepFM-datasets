# 按呼吸信号检索多个公开仓储

SomnoDex 的 JSON 快照收录 23 项研究，其中 15 项被目录标为开放，8 项标为需数据协议。先保留所有同时有开放标记和呼吸信号的项目，得到 **8 项**，分布在 OpenNeuro、PhysioNet、Zenodo、科英布拉大学、密歇根大学和 Mendeley Data。8 项均已能对应到本库已有的来源，独立队列新增 0。[检索输入与计数](screen.json) · [逐项对应](crosswalk.json) · [目录维护者](https://github.com/joshuabmoore/somnodex)

| 开放条目 | 能为 TimeBase 提供什么 |
|---|---|
| [西班牙 BOAS](../../../partially_compatible/BOAS/README.md) | 19 夜实测双气流，6 夜有设备断开标记，可研究掉线；缺人工呼吸事件。 |
| [意大利 CAP](../../../partially_compatible/CAP/README.md) | 现有原始标注为分期与 CAP，未取得完整呼吸事件时间表。 |
| [比利时 DREAMS](../../../partially_compatible/DREAMS/README.md) | Apnea 子集 12 夜有四路和 4,058 条专家事件。汇总目录漏列血氧，原始 EDF 已证实有 SAO2。 |
| [葡萄牙 ISRUC](../../../partially_compatible/ISRUC/README.md) | 121 夜可定位 30 秒阳性片段，未取得完整的逐次事件起止。 |
| [MGH 2018](../../../partially_compatible/PHYSIONET_2018/README.md) | 公开训练部分已有波形及呼吸标注；本库已有质量候选，按原有去重任务推进。 |
| [美国波特兰／密歇根 REM](../../../partially_compatible/REM_TEMPORAL_HUMANPSG/README.md) | 9 名健康成人，人体呼吸分析使用腹带；未证实有鼻气流、胸带、血氧及人工呼吸事件文件。 |
| [重庆西南大学 RichSleep](../../../partially_compatible/RICHSLEEP/README.md) | 24 名健康青年有四路记录，配套标签是睡眠分期。 |
| [荷兰 Sleep-EDF Expanded](../../../partially_compatible/SLEEP_EDF/README.md) | 已有呼吸与人工分期资料，缺完整四路和呼吸事件。 |

8 项中仅有 5 项在外部目录列出血氧。如果在搜索时强制要求目录同时出现血氧与呼吸事件关键词，会漏掉比利时 DREAMS。其 Apnea 子集已有 12 夜实测血氧和专家事件。相反，CAP 和 RichSleep 虽出现在血氧检索结果里，已公开的分期或 CAP 标签仍不能当作人工暂停和低通气。因而先保留呼吸相关命中，再回到作者的文件清单和既有原件证据。[DREAMS 的通道、事件与时钟](../../../partially_compatible/DREAMS/README.md) · [RichSleep 作者说明](https://doi.org/10.17632/35dp3db8yj.1)

### 两个需要分清的采集条件

- **美国人体 REM 研究。** 作者分析 9 名健康成人的 EEG、EOG、腹部呼吸描记、ECG 和腿部信号。论文还包含小鼠颅内电生理。人和动物采集属于不同部分。人体腹带可以解释 REM 中的呼吸频率变化；现有开放证据不能提供个体呼吸暂停事件监督。本次正常访问大学仓库的网页及 JSON 入口均收到 403。数据 DOI 可解析并核对研究身份。[人体实验方法](https://pmc.ncbi.nlm.nih.gov/articles/PMC10161068/) · [大学数据 DOI](https://doi.org/10.7302/xxgv-ws73)
- **日本三设备临床研究。** 鼻压和 SpO₂ 用于特征提取，专家另可参考热敏及胸腹努力。三套设备为 SOMNO BT Plus、Alice 6 LDx 和 SOMNOtouch RESP。第三组仅用于校准评分者。期刊版本和预印本对应同一项研究，个体数据需向通讯作者申请。保留为人工评分与设备差异的参考。[原文和数据访问声明](https://pmc.ncbi.nlm.nih.gov/articles/PMC13275008/)

### PAAWS 的版本与对时

独立于上述目录，PAAWS 的官方修订说明明确指出旧版 EDF 比应有长度短 **10 倍**。发布方在 R1 v1.3、R2 v1.2 修正时长及标注对齐，并在 R1 v1.4、R2 v1.3 修正 PSG 向相反方向偏移的问题。后一次修复没有更改事件表。R2 v1.2 同时补入原先漏掉的一晚；恢复的夜和不同版本均不能累加。待官方数据可访问时按发布版本配对检查 EDF 和评分。作者报告的 156 人、282 夜仍为候选；本次没有重新下载或推定可评估夜数。[作者的版本记录与原件使用条件](https://www.paawsstudy.org/data.html#changelog) · [访问状态与评分格式](../../../partially_compatible/PAAWS/README.md)

### 复用检索

本次获得的外部 JSON 自报生成于 2026-10-19，实际核查于 2026-12-13。公开脚本默认下载当前目录，将新的开放呼吸条目、删除项及所列血氧、标签或入口变化单独列出。内容散列可与本轮快照核对。目录提供发现线索，个体实验准入仍使用来源卡的严格标准。

```sh
python screen_catalogue.py current.json --compare screen.json
```
