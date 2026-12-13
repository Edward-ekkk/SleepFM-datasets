# Human Respiration Dataset — ventilator control tables

## 原件下载

[trainingDS.csv 呼吸机训练参数及控制值](<https://zenodo.org/api/records/7324274/files/trainingDS.csv/content>)

1000行参数及控制配方，另有 patientA 每30秒一次的演示表。没有连续原始呼吸波形、可核实的人数或人工呼吸事件。

[patientA_30secs.csv 演示表](<https://zenodo.org/api/records/7324274/files/patientA_30secs.csv/content>) · [发布方说明](<https://zenodo.org/records/7324274>) · [项目文件清单或核查记录](<PAYLOADS.json>)

<!-- task-usability-current -->
**用途排查（2026-12-07）：仅参数表、汇总表或派生数据。**

两份生理参数/呼吸机控制表；1000行不是1000名受试者或原始采集记录。

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

**部分符合、仅参数表：2 个公开 CSV 已下载核验，不是原始 PSG 或原生呼吸波形。**

[Zenodo 来源](https://zenodo.org/records/7324274) · [论文](https://f1000research.com/articles/11-1570/v1)，Pulido Morales、Buitrago Romero、Ardila Sanchez、Yepes-Calderon；CC-BY-4.0。

| 文件 | 实际内容 | 计数边界 |
|---|---|---|
| trainingDS.csv | 1000 行 id、hr、ox、pp、ctrl 参数/控制配方 | 论文称来自 Genesis S.A.S 的 ICU 记录；未提供可确认独立人数的 ID，不能计成 1000 人或原始夜 |
| patientA_30secs.csv | 10 行心率、血氧、压力和控制频率 | 作者描述为一位清醒健康志愿作者的 5 分钟演示，每 30 秒更新；不是连续原始信号 |

两个文件均与作者 MD5 一致，完整行未发现精确重复。没有逐点波形时间戳、睡眠分期或人工呼吸暂停区间。仅凭四个数字字段，不能把它映射为气流、SpO2、胸带、腹带四通道。

可用于了解论文的参数与控制变量，临床效能未在本库验证。原始波形记录、严格训练夜、事件监督窗口、新 TimeBase 实验均为 0；跨源和完整训练集去重未完成。

## 文件与读取

原件在 data/，标准 Python csv.DictReader 即可读取；保留原列名，不把表格行转成生理窗口。

[文件与哈希](PAYLOADS.json) · [表格核查](../../catalog/two_tier/round012/RESPIRATOR_TRAINING_table_audit.json) · [来源身份](metadata.json)
