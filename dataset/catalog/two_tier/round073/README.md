# 四通道和双气流临床研究的公开附件

检查了 8 篇论文及其数据声明，新增 7 个来源，另有 1 项已登记。3 项提供了可下载的临床工作簿，共 4 份原件、908,543 字节，均按公开存档的校验值核对。它们可用于比较采集条件、入组损耗和整夜呼吸指标。本批公开材料中，没有同时拿到原始四通道波形和逐次人工事件的记录。本批严格准入新增 **0 夜**。[逐论文附件目录](source_screen.json) · [工作簿汇总](clinical_tables.json)

| 研究 | 可用于本课题的内容与限制 |
|---|---|
| [喀麦隆雅温得中央医院 · 便携四通道监测](../../../partially_compatible/YAOUNDE_YCH_OSAHS/README.md) | 359 人总表包含 111 人监测子表，公开整夜指标缺少四路波形和人工事件时间。 |
| [POSA 围手术期队列 · 同夜鼻压与独立血氧仪](../../../partially_compatible/POSA_HSAT_ODI/README.md) | 公开表含 609 人的 AHI 和 ODI，未提供逐时信号或逐事件评分。 |
| [法国 COBRA 重症哮喘队列 · 鼻压与口部热敏](../../../partially_compatible/COBRA_EMBLETTA_ASTHMA/README.md) | 同夜采集鼻压、口部热敏、胸带、腹带和血氧，原附件只给分组的整夜指标。 |
| [韩国亚洲大学医院 · 成人双气流 PSG](../../../partially_compatible/AJOU_EMBLA_PSG3432/README.md) | 3,432 人使用双气流及四路配置，期刊附件为 ROC 图和两张统计表。 |
| [法国格勒诺布尔 · 重度 OSA 与步态](../../../partially_compatible/GRENOBLE_CPAP_GAIT/README.md) | 方案有同期鼻压和口鼻热敏，五份公开附件为方案、核查表、伦理文件和示意图。 |
| [澳大利亚悉尼睡眠门诊 · PSG 与血管内膜中层厚度](../../../partially_compatible/SLEEP_CLINIC_ARTERIAL_IMT/README.md) | 列出的临床数据、统计数据和代码附件未建立可读的 PSG 与逐事件配对。 |
| [泰国春武里医院 · 儿童 PSG 与肝脏指标](../../../partially_compatible/PEDIATRIC_MASLD_PSG/README.md) | 儿童研究，公开附件为个体临床、整夜 PSG 指标及字典。 |
| [既有睡眠连续性来源](../../../partially_compatible/ARTIFACT264_PLOS_SLEEP_CONTINUITY_0175504/README.md) | 作者附件给出个体分期和年龄，未发布配对的人工呼吸事件。 |

雅温得的 111 人在两张附件中完全重叠，只计一次。POSA 工作簿实际可匹配 609 人，不能按论文的 1,218 人入账。法国 COBRA 的 55 个 AHI 数值没有对应的公开气流时间序列，不能用于独立比较两种传感器下的模型效果。跨论文及与训练集的受试者重叠仍未知。[雅温得](https://doi.org/10.1371/journal.pone.0227778) · [POSA](https://doi.org/10.1371/journal.pone.0250777) · [COBRA](https://doi.org/10.1371/journal.pone.0150042)

### 复算

在本目录运行以下命令。读取器先验证 4 份原件的 SHA-256 和大小，再生成分组计数，不输出个人行。

```sh
python -m pip install openpyxl xlrd
python read_clinical_tables.py ../../../partially_compatible clinical_tables.json
```
