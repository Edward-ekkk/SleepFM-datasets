# 先天性嗅觉缺失与对照：日常活动及睡眠中的双鼻孔气流

## 原件下载

[下载一份长时双侧鼻呼吸 MAT](<https://gitlab.com/api/v4/projects/47366628/repository/files/Data%2FAno%2001.mat/raw?ref=23a78c6cedbc2796231f6d4241a6b74011baf84a>)

作者 Data 目录包含两个队列共 52 个长时 MAT。另有短时无气味房间实验，不能作为额外的长时记录计入。

[全部长时原始文件目录](<https://gitlab.com/liorg/anosmics-breathe-differently/-/tree/23a78c6cedbc2796231f6d4241a6b74011baf84a/Data>) · [发布方说明](<https://gitlab.com/liorg/anosmics-breathe-differently>)

**部分符合。** 作者为 21 名先天嗅觉缺失者、31 名嗅觉正常对照各发布一个长时 MAT，包含两路鼻孔呼吸轨迹。参与者佩戴鼻压设备约 24 小时，日记记录就寝和醒来。另有一个无气味房间实验目录，独立列出的 32 个文件不计入 52 个长时记录。[论文](https://doi.org/10.1038/s41467-024-52650-6) · [作者原始数据](https://gitlab.com/liorg/anosmics-breathe-differently/-/tree/23a78c6cedbc2796231f6d4241a6b74011baf84a/Data)

| 项目 | 文件与读取口径 |
|---|---|
| 气流和时间 | `Data` 为样本数 × 2。每份文件用自己的 `SampleLength` 换算时间。作者的 52 行元数据中，42 份是 0.18 秒/点，10 份约为 1/6 秒/点。 |
| 睡眠参考 | `SleepIndex`、`WakeUpIndex` 为作者给出的索引，读取器保持 MATLAB 原始索引。日记时间只用于划分记录时段。 |
| 模型缺项 | 没有独立胸带、腹带、SpO₂、热敏气流和人工呼吸事件起止，无法构建四通道事件监督窗口。未核实逐段掉线或削顶标签。 |
| 文件验证 | 当前已校验 52/52 份长时记录。52 个长时记录均已完成整文件校验。 与其他鼻 Holter 研究的人员、原始夜是否重叠仍未确定。 |

在仓库根目录运行 `python dataset/scripts/fetch_source_originals.py dataset/partially_compatible/WEIZMANN_ANOSMIA_NASAL52`，可恢复清单中已校验的文件。作者说明了代码致谢要求，未单列数据再分发许可，故使用作者固定版本下载。[逐文件地址、校验值及待核项](ORIGINALS_SOURCE_DOWNLOAD.json) · [作者字段说明](https://gitlab.com/liorg/anosmics-breathe-differently/-/blob/23a78c6cedbc2796231f6d4241a6b74011baf84a/README.md)

```python
from reader import read_nasal_recording

record = read_nasal_recording("data/Ano 01.mat")
print(record.pressure_channels.shape, record.sample_interval_seconds)
```

[读取代码](reader.py) 需要 NumPy 和 SciPy。它保留两个原始列的顺序。公开文件未给出统一的跨研究参加者映射，且无事件评分，严格计数为 0。[核查回执](../../catalog/two_tier/round044/waveform_receipts.json)
