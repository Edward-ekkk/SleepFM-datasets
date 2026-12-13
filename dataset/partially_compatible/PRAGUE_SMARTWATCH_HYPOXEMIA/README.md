# 布拉格三款手表与参考血氧仪的受控低氧测量

## 原件下载

[Apple.xlsx 手表与参考血氧测量](<https://ventilation.fbmi.cvut.cz/wp-content/uploads/2023/08/Apple.xlsx>)

清醒受控低氧实验，作者开放三种手表与参考血氧仪的离散配对值；无连续四路 PSG 或人工夜间呼吸事件。

[Samsung.xlsx](<https://ventilation.fbmi.cvut.cz/wp-content/uploads/2023/08/Samsung.xlsx>) · [Withings.xlsx](<https://ventilation.fbmi.cvut.cz/wp-content/uploads/2023/08/Withings.xlsx>) · [发布方说明](<https://doi.org/10.3390/s23229164>) · [项目文件清单或核查记录](<ORIGINALS_SOURCE_DOWNLOAD.json>)

**部分符合。** 可读手表及参考血氧离散测量，缺整夜四通道和事件。 [来源](https://doi.org/10.3390/s23229164)

在清醒受控低氧实验中，18 名参与者使用不同手表，与临床血氧仪对照。大学原站提供 Apple、Samsung、Withings 三份 Excel；每份有 18 列参与者、16 个计划测量时段，共 288 个位置。三个设备文件不能计为三个独立队列。

| 设备 | 计划测量 | 有手表数值与参考值 | 时间区间标签也一致 |
|---|---:|---:|---:|
| Apple | 288 | 274 | 256 |
| Samsung | 288 | 283 | 283 |
| Withings | 288 | 238 | 238 |

Apple 第 15 个时段的表头起点相同、终点不同；读取器保留两侧原标签并标记不一致。三表中分别有 14、5、50 个手表空格，对应参考格也为空。可研究设备读数缺失和配对规则；空格不足以证明探头松脱。实验文件只有离散读数，没有整夜四通道或人工睡眠事件。

用来源清单下载三份原表。安装 openpyxl 后运行 `python read_oximetry.py Apple.xlsx`。大学网页未单列数据再分发条款，文件按原地址取回。[大学原站](https://ventilation.fbmi.cvut.cz/data/) · [读取代码](read_oximetry.py) · [逐文件校验值](ORIGINALS_SOURCE_DOWNLOAD.json)

新增可直接用于四通道事件监督的原始夜 0，未做完整训练集去重。[来源核查](../../catalog/two_tier/round047/README.md) · [来源档案](metadata.json)
