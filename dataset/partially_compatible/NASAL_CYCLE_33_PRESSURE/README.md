# 人体鼻周期研究：33 人的双侧鼻压连续记录

## 原件下载

[33人双鼻孔压力原始包 NasalCycleRawData.zip](<https://zenodo.org/api/records/3925780/files/NasalCycleRawData.zip/content>)

长时间可穿戴测量的左右鼻压力及记录说明。无独立胸带、腹带、SpO₂和逐次人工睡眠呼吸事件。

[发布方原始记录（可能需要浏览器打开）](<https://zenodo.org/records/3925780>) · [项目文件清单或核查记录](<ORIGINALS_SOURCE_DOWNLOAD.json>)

**部分符合。** Kahana-Zweig 等给 33 名健康受试者佩戴两根分开的鼻导管，各接一只压力传感器，从早晨记录至次日，研究睡眠与清醒时左右鼻孔的气流变化。可用于考察左右鼻压差异和传感器放置的影响。两列都是鼻压；没有热敏气流、胸腹努力、血氧或人工呼吸事件时间表。新增严格原始夜 0。[论文方法](https://doi.org/10.1371/journal.pone.0162918) · [作者发布页](https://zenodo.org/records/3925780)

| 归档与读取 | 内容 |
|---|---|
| 原件 | [从 GitHub Releases 下载 NasalCycleRawData.zip](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/nasal-cycle-raw-2016/NasalCycleRawData.zip)，79,455,118 字节。内含 `sbj1.txt` 至 `sbj33.txt` 和一份作者字段说明。 |
| 时间与单位 | 每行有原始时间戳、右鼻孔电压和左鼻孔电压。作者给出的采样率约 5.5 Hz，电压范围 0–5 V。读取器按原始时间戳返回两路电压。 |
| 睡眠与质量 | 研究参与者用日记报告就寝、起床。归档的 TXT 未单列睡眠分期、传感器脱落或削顶标签。鼻周期可导致一侧气流降低，低幅本身不能判定为传感器故障。 |
| 去重 | Zenodo 的 34 个文件逐个解压后，其大小和 MD5 与论文所引 Figshare 清单全部相同。两处发布合计一个来源。与同研究团队后续的 [97 人研究](../NASAL_HOLTER97/README.md) 未核实参与者重叠。 |
| 模型准入 | 仅有气流模态，无临床事件时间轴，未计算有效监督窗口、整夜 AHI 或与训练集的逐夜去重。 |

解压并非必需。将下载的 ZIP 放在当前目录，在 Python 中用 [reader.py](reader.py) 逐行读取指定编号的双侧鼻压。示例保留原始时间戳文本，不假定时区。

```python
from itertools import islice
from reader import iter_pressure

for timestamp, right_volts, left_volts in islice(iter_pressure("NasalCycleRawData.zip", 1), 5):
    print(timestamp, right_volts, left_volts)
```

压缩包按 Zenodo 发布版本原样归档。作者为 Roni Kahan-Zweig（论文署名 Kahana-Zweig）、Maya Geva-Sagiv、Aharon Weissbrod、Lavi Secundo、Nachum Soroker 和 Noam Sobel。再使用须按 CC BY 4.0 署名。已核验 Zenodo 登记的 MD5、内部 ZIP CRC，以及 GitHub 匿名下载完整包的 SHA-256。[许可](https://creativecommons.org/licenses/by/4.0/) · [作者和 GitHub 下载清单](ORIGINALS_SOURCE_DOWNLOAD.json) · [Figshare 文件身份核对](../../catalog/two_tier/round043/figshare_file_identity.json)
