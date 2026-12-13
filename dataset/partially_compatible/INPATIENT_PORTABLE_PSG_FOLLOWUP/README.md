# 住院便携监测与出院后 PSG 的 AHI 配对

## 原件下载

[住院便携监测与出院后 PSG 的 71 对 AHI 工作簿](<https://pmc-oa-opendata.s3.amazonaws.com/PMC5167272.1/pone.0168073.s001.xls>)

两次检查间隔中位数为 97 天，可看跨场景差异。附件是配对指标，不含同夜原始波形或逐事件标注。

[发布方说明](<https://doi.org/10.1371/journal.pone.0168073>) · [项目文件清单或核查记录](<SOURCE_DOWNLOAD.json>)

**部分符合。** 有住院和出院后两次检查的配对结果，两次采集日期不同。

美国城市教学医院对住院患者实施便携呼吸监测和活动记录，再于出院后做 PSG。公开 XLS 可复算 71 对 AHI；论文报告两次检查的间隔中位数为 97 天。适合说明采集场景、治疗和病程可能混杂，无法从该表单独估计气流传感器的差异。 [原论文](https://doi.org/10.1371/journal.pone.0168073)

[原件 1](data/pone.0168073.s001.xls) · [作者、许可和文件 SHA-256](SOURCE_DOWNLOAD.json) · [读取与核对代码](../../catalog/two_tier/round077/read_clinical_tables.py) · [实测行数](../../catalog/two_tier/round077/clinical_counts.json)

实际公开材料不能产生四通道监督窗口。严格准入 0 夜。
