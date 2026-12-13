# 帕金森病研究：居家 Nasal Holter 长时鼻压

## 原件下载

[对照记录 snifferdata_C01.csv](<https://raw.githubusercontent.com/michalandelman/PD-classification-data/043a35e604c7fc79724ce91c1288f9084f552434/Control/snifferdata_C01.csv>)

作者开放61人长时佩戴式原始 CSV，含鼻压、温度字段、体动和时间。温度字段未证实为独立口鼻热敏气流；缺胸腹、血氧和人工暂停/低通气起止。

[发布方说明](<https://github.com/michalandelman/PD-classification-data>) · [项目文件清单或核查记录](<ORIGINALS_SOURCE_DOWNLOAD.json>)

**部分符合。** 作者公开了 28 名帕金森病患者和 33 名对照的 61 个原始 CSV。佩戴者在门诊装好设备后照常生活约 24 小时。采集器以鼻导管连接压力传感器，同时测量体动。61 个原件全部从作者固定版本读回，合计 1,919,384,041 字节。[论文](https://doi.org/10.1038/s43856-024-00660-2) · [作者数据目录](https://github.com/michalandelman/PD-classification-data/tree/043a35e604c7fc79724ce91c1288f9084f552434)

| 项目 | 可以确认什么 |
|---|---|
| 输入 | 两个压力字段、两个温度字段、三个运动轴，以及时间、计数器和会话号。论文说明压力传感器为 SDP3x，标称 6 Hz。温度列的名称不足以证明存在独立口鼻热敏气流传感器。 |
| 睡眠与标注 | 研究用运动/体位辅助划分睡眠与清醒。公开 CSV 缺人工暂停、低通气起止及 EEG 分期，也没有发布方逐段标出的脱落或削顶。 |
| 用途 | 可以观察不同人群、日常活动和睡眠期间的鼻压。独立胸带、腹带和 SpO₂ 缺失，TimeBase 事件监督准入为 0 夜。 |
| 去重 | 61 个 SHA-256 互异。与同团队其他研究的 Git 文件身份核对见本批回执；人员或剪裁后信号的跨队列重叠未核实。 |

**下载与读取。** 在仓库根目录运行 `python dataset/scripts/fetch_source_originals.py dataset/partially_compatible/NASAL_HOLTER_PD61`，即可从作者站逐个下载并验证。因作者数据仓库未列单独的原始数据再分发许可，原件由作者站点提供。[完整下载清单](ORIGINALS_SOURCE_DOWNLOAD.json) · [读取代码](reader.py)

```python
from itertools import islice
from reader import iter_holter

for point in islice(iter_holter("data/snifferdata_C01.csv"), 5):
    print(point.time, point.pressure1, point.pressure2)
```

读取器保留作者的时间、计数器、会话号和缺测值。未经事件对齐和临床评分，请勿用长时文件推算 AHI。[格式与核查范围](../../catalog/two_tier/round044/waveform_receipts.json)
