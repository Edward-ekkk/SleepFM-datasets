# 同夜双气流与真实掉线的两项日本临床研究

两篇研究的方法都确认同一人、同一夜采集了鼻压、热敏、胸腹努力和血氧，并由技师判读呼吸事件。期刊公开材料没有列出可取回的整夜数值波形和事件文件。两个来源已各建 README，均归入部分符合。

| 研究 | 可以确认的采集条件 | 公开材料 | 新增实验夜 |
|---|---|---|---:|
| [藤田 LS-140 配对研究](../../../partially_compatible/FUJITA_LS140_PAIRED_58/README.md) | 58 名成人。鼻压导管分流到两台设备；一人的便携血氧传感器实际脱落。 | 论文、补充统计图与日文稿；未公开掉线时间段。 | 0 |
| [Bantane 吞咽与呼吸研究](../../../partially_compatible/FUJITA_DEGLUTITION_PSG/README.md) | 30 名成人，Embla N7000 记录双气流与胸腹运动；技师目视确认事件。 | 论文与波形插图，全文 XML 没有数值附件。 | 0 |

另复核了两个易重复登记的来源。韩国 AI-Hub 的 10,253 次检查已由 [KISS](../../../partially_compatible/KISS/README.md) 记录，其中 7,745 次为常规 PSG，获取原件需申请。捷克 [Klecany 竞赛](../../../partially_compatible/PRIMARY278_KLECANY_BIOSIGNAL/README.md) 的临床记录确有运动和暂时掉线，开放说明只列 ECG、气流、血氧三路；训练集提供暂停区间，测试集不含真值，两者不能合并为可监督夜。原文件获取须经参赛登记批准。两项都沿用已有来源卡片。[韩国发布页](https://www.aihub.or.kr/aihubdata/data/view.do?dataSetSn=210) · [捷克主办方](https://bsch.fel.cvut.cz/info-2024/)

新增来源 2，已有来源排重 2，新增可下载四通道原始夜 0，既有记录修复 0，新模型评估 0。DataCite 只覆盖已登记关联的资料；若作者将来释出数值文件，再复查这两项日本研究。[发布证据](publisher_files.json) · [工作清单](../WORKLIST.md)

## 五级质量附图与来源去重

用 PMC 的三组检索式查双气流、真实掉线和公开附件，在按现有来源的 DOI 与标题初筛后读取了 58/58 篇论文的结构化全文。PLOS 的一项居家监测研究公开了五种质量等级的图，每份 DOCX 含一张示例图。五份均已回读并校验；可以参考其分级标准，无法恢复对应时段的原始波形。其 Zenodo 概念 DOI 和版本 DOI 经发布方解析为同一份受限数据，两个旧入口已互相标明。新增附件 5 份，新增独立临床来源和实验夜均为 0。[下载五级附图](../../../partially_compatible/TYPE3_NO_FLOWMETER/README.md) · [来源身份与文件校验](quality_grades_and_identity.json) · [文献查询范围](supplement_search.json)

## 排除重复检索的版本入口

在来源卡片的首个网址中识别出 199 个 Zenodo 发布标识，全部在 DataCite 查到。8 张卡片分属 4 个有明确版本关联的发布系列，分别涉及三种呼吸带、意大利居家设备质量分级、居家睡眠信号质量和小鼠 SlumberNet。每个系列指定一个跟进入口。新版本仍可能有新增或修订的文件，记录差异需独立核对。该检查只覆盖这些首链接，对其他平台或训练集重叠不作结论。[4 组版本关系和查询地址](version_families.json)

## 机构库复查

比利时 KU Leuven RDR 和葡萄牙 FCT 的 POLEN DataHub 均通过全库对照查询，指定的多导睡眠和呼吸事件检索词返回零条。台湾 depositar 的中文词返回一条其他主题的资料。土耳其 Aperta 返回 31 条期刊或会议论文，每条的公开文件栏仅列一份 `bib-*.txt`，这些入口没有列出数值 PSG 或人工事件文件。本次结论限于所列检索式、目录与附件。[查询、文件名与来源](regional_catalogues_followup.json)
