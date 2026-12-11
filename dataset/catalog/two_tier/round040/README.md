# 哪些同夜双气流来源公开了配套原件？

| 来源 | 发布说明支持的结论 | 处理 |
|---|---|---|
| [荷兰 Kempenhaeghe 七人研究](../../../partially_compatible/KEMPENHAEGHE_THERMAL_PSG7/README.md) | 同夜有鼻导管、鼻部热敏、胸腹带、血氧和独立热像仪。作者只分析了 45 分钟无明显呼吸异常或运动的片段。 | 新增部分符合。论文未给出整夜波形和事件表的公开下载入口。[论文](https://www.mdpi.com/1424-8220/25/19/5956) |
| [日本福冈第二组](../../../partially_compatible/PRIMARY288_FUKUOKA_DUAL_AIRFLOW_119/README.md) | 120 份中排除 1 份。余下 119 份至少有一种气流，鼻压 117 份，热电偶 116 份，按集合交集推算 114 份两种都有。 | 更正旧卡将 119 份都列为配对的错误。可用重叠时长及释放的原件仍未知。[原文](https://publications.ersnet.org/content/erj/29/4/728) |
| [法国 Pays de la Loire](../../../partially_compatible/PRIMARY276_ANGERS_PNEAVOX/README.md) | ERMES 的 11,790 人为医保与地区睡眠队列匹配成功的人数。 | 同一地区的项目入口；不能据此新增 11,790 份波形记录。[官方说明](https://www.irsrpl.org/ermes/) |
| [同院 SOMNIA1000](../../../partially_compatible/SOMNIA1000/README.md) | 研究委员会逐项审批，非标准设备的数据还受单独许可约束。 | 补充既有来源的共享条件。七人热成像研究与这批人的重叠未知。[研究数据声明](https://link.springer.com/article/10.1186/s12938-024-01240-0) |

### 已登记、值得优先使用的公开来源

- 西班牙 APSAA 的发布字典分别列出鼻导管气流和口鼻热敏，另含胸腹努力、血氧及人工事件 CSV。作者报告 32 人。[发布字典](https://zenodo.org/records/14096541)
- 印度 iSLEEPS 的方法和通道表列出鼻压、热敏、胸腹带和血氧。发布说明为 100 份临床整夜 PSG 和专家标注。[论文及通道表](https://pmc.ncbi.nlm.nih.gov/articles/PMC13004959/) · [数据发布](https://doi.org/10.5281/zenodo.14873844)
- 雅典 PSG-Audio 的两条气流在 EDF 中都可能显示为 Flow Patient，要看传感器字段才能区分热敏与压力导管。论文配置与同夜两路同时有效的时长是两个不同的问题。[发布论文](https://pmc.ncbi.nlm.nih.gov/articles/PMC8333307/) · [版本编号对账](../round039/athens_identifier_audit.json)

三处均为已登记来源；这里仅核对数据集介绍。本次新增 1 张部分符合来源卡，登记 1 项配对数更正。新增严格准入 0 夜，已有波形修复 0，原始文件下载 0。[当前工作清单](../WORKLIST.md)

### 后续地区目录的首批查询

法国 Recherche Data Gouv 的四个检索式合计只返回一份大鼠呼吸与心血管耦合数据，排除动物实验。荷兰 DataverseNL 的三个检索式和 4TU 的 DataCite 检索均未返回符合关键词的条目。J-STAGE 的发布者过滤条件未通过对照，保留为待查，尚不能判断日本库是否有相关数据。[逐式查询与检索范围](regional_catalogues.json)
