# Cardiorespiratory DB v3 — 原呼吸实验子集

## 原件下载

[Cardiorespiratory DB.zip 作者原包](<https://data.mendeley.com/public-files/datasets/y7vs4yby9y/files/e48f9b0b-99db-499a-acfe-6728bd865f03/file_downloaded>)

原包 132 份 MAT，41 人有 RESP。部分标注单位存在冲突，缺完整四通道及人工睡眠呼吸事件。

[发布方说明](<https://data.mendeley.com/datasets/y7vs4yby9y/3>) · [项目文件清单或核查记录](<PAYLOADS.json>)

<!-- task-usability-current -->
**用途排查（2026-12-07）：其他模态/监护时序：辅助研究或读取诊断。**

按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：原呼吸包 132 MAT 全核；41 人有 RESP，标注单位冲突，缺四通道及睡眠事件

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

**部分符合：原始 1.12 GB 发布包已完整下载，132 个 MAT 全部读取核查；实际 41 人有呼吸波形，任务标注的单位存在冲突。**

[Mendeley 官方来源](https://data.mendeley.com/datasets/y7vs4yby9y/3) · DOI 10.17632/y7vs4yby9y.3 · CC-BY-4.0，无需申请。采集方为意大利马尔凯理工大学心血管生物工程实验室；[原始论文](https://doi.org/10.1016/j.dib.2024.110406)。

| 项目 | 实际核查结果 |
|---|---|
| 场景 | 50 名健康志愿者，清醒状态正常呼吸、深呼吸、主动屏气；不是 50 个睡眠夜 |
| 原件 | Cardiorespiratory DB.zip，1,119,740,599 字节；作者 SHA256 和全包 CRC 均通过 |
| 通道 | 50 人有临床 12 导 ECG；41 人另有可穿戴单导 ECG 和 RESP。缺气流、SpO2、独立胸腹两路 |
| 缺失者 | S_1、2、3、4、5、12、13、17、25 无可穿戴 RESP/ECG1 原件；不补造 |
| 设备与时钟 | M12 Holter 与 BioHarness 3.0。论文规定发布频率 250 Hz，临床 ECG 由 1000 Hz 重采样；作者报告相关法同步。没有独立重估其跨设备时延 |
| 实际时长 | 每人发布数组 710.552–1330.520 秒；同人各流长度一致，所有数值有限，不代表全部通过质量标准 |
| 任务标签 | DBInfo.xlsx 共 500 个深呼吸/屏气条目。论文称秒，但原值均无法按秒落入记录；按采样点假设有 499 条在界内。S_32 的首个屏气是 -1/-1，保留缺失 |
| 监督边界 | 任务标注保持原值，单位与索引起点未证实，不输出转换后的事件；主动屏气也不是睡眠呼吸暂停真值 |
| 去重 | 132 个 MAT 没有完全相同的文件；没有完成跨训练集/同人跨研究的波形去重 |
| 准入 | 睡眠事件监督窗口 0，严格训练新增 0；可用于部分呼吸/ECG 传感器方法研究 |

v3 另收录的 1,500 个电极位置 ECG 短记录属于不同实验，未作为呼吸原件下载，也没有并入本表。旧版本镜像不是新的独立数据集。

## 文件与读取

`data/Cardiorespiratory DB.zip` 保存作者发布包，使用 Git LFS；[文件与哈希](PAYLOADS.json)。不解压执行任何代码，不把临床发布的重采样数组称为未经处理的 ADC 数据。

```python
from dataset.scripts.cardiorespiratory_native_reader import read_cardio_mat, read_cardio_task_metadata
archive = 'dataset/partially_compatible/CARDIORESPIRATORY_DB_V3/data/Cardiorespiratory DB.zip'
r = read_cardio_mat(archive, 'Cardiorespiratory DB/S_10/Wearable/RESP.mat')
task = read_cardio_task_metadata(archive, 10)  # 保留原值，converted_intervals_seconds=None
```

[132 个文件与 50 人逐条审计](../../catalog/two_tier/round002/CARDIO_native_audit.json) · [读取器](../../scripts/cardiorespiratory_native_reader.py) · [返回目录](../README.md)
