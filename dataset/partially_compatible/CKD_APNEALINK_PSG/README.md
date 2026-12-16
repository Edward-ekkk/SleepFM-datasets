# 澳大利亚慢性肾病研究的 ApneaLink 和 PSG 配对指标

## 原件下载

[研究数据 XLSX](<https://ndownloader.figshare.com/files/7986223>) · [附件页](<https://springernature.figshare.com/articles/dataset/Additional_file_1_of_Sleep_apnea_prevalence_in_chronic_kidney_disease_-_association_with_total_body_water_and_symptoms/4817734>)

[样本比较 XLSX](<https://ndownloader.figshare.com/files/7986244>) · [附件页](<https://springernature.figshare.com/articles/dataset/Additional_file_2_of_Sleep_apnea_prevalence_in_chronic_kidney_disease_-_association_with_total_body_water_and_symptoms/4817752>)

[论文原文](<https://doi.org/10.1186/s12882-017-0544-3>) · [文件哈希与检查结果](<../../catalog/two_tier/round118/attachments.json>) · [读取与复核代码](<../../catalog/two_tier/round118/device_summary.py>)

## 可以做的比较

研究先用 ApneaLink 在家记录鼻气流与血氧，由设备软件自动分析。另一次 PSG 在实验室使用 Compumedics E-Series，或用 SomtéPSG 做便携记录。研究按透析情况安排 PSG 环境，两组人群不同，检查日期也不同。无法单独估计某个传感器对结果的影响。

主工作表有 62 行、120 列。57 行同时有设备自动 AHI 和 PSG AHI，另 5 行缺 PSG 值。两列差值均与作者给出的差值列吻合。另一工作簿是样本比较表，有 763 行、4 列，未计作 PSG。没有发现完全相同的整行，不能由此证明跨项目身份独立。

## AHI 四分类一致率

以 5、15、30 为分界，按同一行对比两次检查。行是 PSG 严重程度，列是 ApneaLink。未运行 TimeBase。

| PSG 与 ApneaLink | 正常 | 轻度 | 中度 | 重度 |
|---|---|---|---|---|
| 正常 | 1 | 1 | 0 | 0 |
| 轻度 | 5 | 3 | 1 | 0 |
| 中度 | 4 | 6 | 2 | 0 |
| 重度 | 0 | 3 | 10 | 21 |

57 对中同级 27 对（47.37%），设备比 PSG 低 28 对、高 2 对。实验室 PSG 组 18/29，便携 PSG 组 9/28。单行设备值减去 PSG 值的中位数为 −16.7 次/小时。人群、设备、地点、日期和评分方式均可能影响差异。

## 日期核对

两列设备日期各自与 PSG 比较，同日均为 0/57。绝对间隔中位数均为 7 天，各有 8 行超过 30 天。两列设备日期之间有 2 行不一致。没有自行修正日期。附加检查仅取两列相同且 PSG 晚 1 至 14 天的 47 行，同级 24 行（51.06%）。这一范围用于查看日期异常对统计的影响，未用于筛选模型样本。

Hsin-Chia Huang 等，2017，BMC Nephrology，Sleep apnea prevalence in chronic kidney disease。附件许可按各自发布页所示，本库使用作者下载地址，不另存含检查日期的个体记录。

## 实验用途

**部分符合。** 有 57 行不同夜的两种 AHI 指标，适合比较采集条件。缺少四路波形和逐次人工事件。 本次新增严格准入 0 夜。

[发布方说明](<https://doi.org/10.1186/s12882-017-0544-3>) · [核查证据与开放范围](<../../catalog/two_tier/round118/attachments.json>) · [本批汇总](../../catalog/two_tier/round118/README.md) · [返回来源目录](../README.md)
