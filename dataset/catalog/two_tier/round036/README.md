# 哪些数据集按官方介绍符合 TimeBase 的输入与标注需求？

本轮按数据集判断。四路指气流、胸部呼吸努力、腹部呼吸努力和 SpO₂。气流可用鼻压或热敏。同夜两种气流均有时，可分别替换模型的气流输入。人工事件须能在时间轴上定位到呼吸暂停或低通气。作者只给整夜 AHI、睡眠分期或自动检测结果时，保留其实际标签类型。

## 优先考虑的已登记数据集

| 数据集 | 官方介绍的规模 | 发布的四路及人工事件 | 同夜鼻压和热敏 | 来源与适用范围 |
|---|---|---|---|---|
| 西班牙 APSAA | 32 人 | 鼻导管气流、口鼻热敏、胸带、腹带、血氧；逐记录附人工事件 CSV | 有 | 适合比较两种气流下的事件识别。作者允许学术非商业使用，再分发需其书面同意。[官方数据说明](https://zenodo.org/records/14096541) |
| 印度 iSLEEPS | 100 份卒中患者整夜 PSG | 鼻压、热敏、胸腹带、血氧；EDF 配专家事件标注 | 有 | 适合补充卒中人群。仓库版本和多个下载入口对应同一研究。[数据论文](https://www.nature.com/articles/s41597-026-06747-w) |
| 雅典 PSG-Audio | 212 名受试者 | 双气流、胸腹努力和血氧；附人工标出的呼吸暂停、低通气等事件 | 有 | 需区分诊断段与治疗段。按论文登记双传感器，逐夜覆盖率另计。[数据论文](https://pmc.ncbi.nlm.nih.gov/articles/PMC8333307/) · [数据入口](https://doi.org/10.11922/sciencedb.00345) |
| 都柏林 UCDDB | 25 份成人整夜 PSG | 口鼻热敏、胸部和腹部应变带、指脉氧；附呼吸事件时刻与时长 | 仅列热敏 | 可用来补充热敏单路来源，文件开放下载。[PhysioNet](https://physionet.org/content/ucddb/1.0.0/) |
| 荷兰 PSG-IPA | 全集 20 份 PSG，其中呼吸事件评分任务 5 份 | 鼻压、胸腹带、血氧；呼吸任务同时发布人工与半自动评分 | 仅列鼻压 | 使用呼吸任务的人工版。多位评分者对应同一批原始夜，文件开放下载。[PhysioNet](https://physionet.org/content/psg-ipa/1.0.0/) |

表内规模取自发布者，均为既有队列。逐夜实验准入另见[完全符合目录](../../../fully_compatible/README.md)。

## 本轮新增的 9 个研究来源

| 来源 | 数据集或论文介绍能支持的判断 | 公开原始数据情况 |
|---|---|---|
| [挪威 Akershus](../../../partially_compatible/AKERSHUS_APNEAGRAPH83/README.md) | 83 夜双设备配对。PSG 侧有鼻压、两条努力带、血氧与人工评分；另一设备用鼻部和咽部热敏 | 未找到免申请的配对原件与逐事件导出 |
| [RIP 与通气变化研究](../../../partially_compatible/RIP_VENTILATION_3618403/README.md) | 作者报告气流缺失或低质，以及腹带连接故障 | 公开附件为研究文档，未找到故障夜波形 |
| [三种 RIP 呼吸带比较](../../../partially_compatible/RIP_BELT_DESIGN_02268/README.md) | 767 次居家检查比较鼻导管与不同呼吸带的质量 | 公开附件为图文 |
| [沙特 Type III 居家检查](../../../partially_compatible/SAUDI_TYPE_III_HSAT_100_26/README.md) | 报告气流质量和人工、自动评分的一致性 | 原始记录需向作者申请 |
| [蔚山整合式传感器](../../../partially_compatible/ULSAN_INTEGRATED_SENSOR31/README.md) | 31 人比较温度、电容传感器与 ApneaLink；独立胸腹带及人工事件起止未证实 | 原始记录需向作者申请 |
| [儿科 REST](../../../partially_compatible/REST_PEDIATRIC_ARTEFACTS_13630/README.md) | 儿科呼吸监测，涉及伪迹识别 | 原始记录需向作者申请 |
| [食管呼吸努力研究](../../../partially_compatible/ESOPHAGEAL_EFFORT_AAMAG344/README.md) | 睡眠呼吸努力与临床结局 | 公开附件为补充文档，没有逐夜波形和事件表 |
| [非接触气流比较](../../../partially_compatible/TOUCHLESS_FLOW_11486/README.md) | 比较非接触气流与呼吸带推算气流 | 公开附件为视频，未找到配套原始 PSG |
| [儿科 Ehlers–Danlos 研究](../../../partially_compatible/EDS_PEDIATRIC_FIG7392299/README.md) | 附件列 24 人的亚型和诊断条件 | 公开附件为分组汇总表 |

新增来源卡 9 张，均归入部分符合。新增取得的独立原始队列、旧记录修复、归档恢复、本轮严格准入原始夜均为 0。没有待发布的新大文件。

## 检索与去重范围

本轮一组 DataCite 查询合并后得到 55 个 DOI；哈佛、加拿大 Borealis、法国 Recherche Data Gouv、荷兰 Dataverse 的 12 次查询合并后得到 57 个标识；代码托管平台检索合并后得到 222 个 URL。不同入口有重叠。哈佛的 RF/PSG 分日 DOI 归入原有 RF_PSG20，Sunnybrook 原始 PSG 需要资质与数据使用协议。APSAA 的版本与声学衍生分析、iSLEEPS 的镜像、深圳腕带衍生文件均归回原队列。

[DataCite 检索记录](registry.json) · [机构仓库记录](institutional.json) · [临床论文与公开材料](clinical/public_review.json) · [设备研究与数据声明](papers/review.json) · [代码托管平台记录](files/open_file_audit.json) · [持续搜索 worklist](../WORKLIST.md)
