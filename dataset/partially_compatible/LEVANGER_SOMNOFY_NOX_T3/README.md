# 挪威 Levanger 医院居家睡眠呼吸研究

## 原件下载

[S1 基线 XLSX（47人）](<https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0319606.s001>)

作者公开居家 Nox T3 和 Somnofy 研究的47人基线、22人随访和864行雷达会话摘要。附件缺连续呼吸波形及人工事件起止。

[S2 随访 XLSX](<https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0319606.s002>) · [S3 雷达会话摘要](<https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0319606.s003>) · [发布方说明](<https://doi.org/10.1371/journal.pone.0319606>) · [项目文件清单或核查记录](<ORIGINALS_SOURCE_DOWNLOAD.json>)

**部分符合，可研究监测条件、睡眠时长和整夜严重度。** Fossland 等人在成人门诊患者家中用 Nox T3 做呼吸监测，并用 Somnofy 雷达连续观察睡眠。公开附件有 47 人的基线表、其中 22 人的 CPAP 随访表和 864 行雷达会话摘要。可用于 TimeBase 的四路原始波形和逐事件人工起止均未公开，本来源贡献严格记录 0 夜。[论文与方法](https://doi.org/10.1371/journal.pone.0319606) · [试验登记](https://clinicaltrials.gov/study/NCT05049135)

| 原附件 | 粒度 | 适合的用途 |
|---|---|---|
| [S1 基线 XLSX](data/pone.0319606.s001.xlsx) | 47 人，含呼吸指数、Nox T3 与 Somnofy 睡眠时长等列 | 检查严重度和不同设备睡眠时长口径。 |
| [S2 随访 XLSX](data/pone.0319606.s002.xlsx) | 22 人，ID 全部也在 S1 | 比较同一组人的治疗前后指标。随访的残余 REI 来自 ResMed AirView。 |
| [S3 雷达 XLSX](data/pone.0319606.s003.xlsx) | 864 行会话摘要，含起床时间、总睡眠、各期睡眠和觉醒次数 | 描述设备记录的会话和时长。会话行数不能换算为独立临床 PSG 夜数。 |

**时间轴和评分。** 基线 Nox T3 报告由研究护士人工复核，方法中使用呼吸事件指数 REI。表中部分列名写作 AHI，分析时应按采集设备和论文定义解释。研究从质量可接受的雷达夜中选三夜计算睡眠指标，明确排除佩戴 Nox T3 的诊断夜。附件没有事件起点、时长或可与事件对齐的连续气流、胸带、腹带、SpO₂。具体鼻压/热敏同夜配置、掉线或削顶区间均无公开标签。[采集与随访说明](https://doi.org/10.1371/journal.pone.0319606)

**去重与训练资格。** S1、S2、S3 属于同一研究，PLOS 和 Figshare 的三对附件逐文件 SHA-256 相同。未做逐夜时钟、有效时长、监督窗口或与 MESA、MrOS、SHHS 的波形去重。没有可送入四通道模型的输入，也没有相应的模型 ACC。

**读取和许可。** 在本目录运行 `python reader.py` 查看三份表的粒度和基线/随访 ID 重合数，需要 Python 和 openpyxl。读取器只输出汇总值。三个文件均保留原始字节。版权归 Vigdis Fossland、Ståle Toften、Ingrid Kathrin Hals、Hege S. Haugdahl、Ole Kristian Thu、Hanne Sorger 所有，使用时注明作者、论文、补充数据及许可。[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · [版本、作者下载地址和 SHA-256](ORIGINALS_SOURCE_DOWNLOAD.json)
