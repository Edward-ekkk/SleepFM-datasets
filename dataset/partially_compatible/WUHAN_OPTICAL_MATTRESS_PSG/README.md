# 武汉同济 PSG 与非接触光纤床垫

**部分符合。** 同夜 108 人有 PSG 和床垫的 AHI 与睡眠时长，缺逐次事件和原始信号。 [研究来源](https://doi.org/10.7717/peerj.17570)

作者以 6 名健康对照及 6 名 OSAHS 患者开发识别方法。其后 108 名疑似 OSA 成人在同济医院同步接受 PSG 和光纤床垫监测。原工作簿把开发与验证两部分横向并列，读取器按第二部分的列名提取 108 组 AHI 和相应睡眠时长。两部分没有可用来跨阶段去重的稳定键。

可用于解释不同设备估计睡眠时长、整夜 AHI 时的差异。公开文件给出每夜汇总，缺少重跑 TimeBase 所需的气流、两路努力、SpO₂ 连续信号及人工事件起止。

安装 openpyxl 后运行 `python read_pairs.py`。[原始工作簿](data/peerj-12-17570-s002.xlsx) · [读取代码](read_pairs.py) · [文件来源和 SHA-256](ORIGINALS_SOURCE_DOWNLOAD.json)

严格新增原始夜 0，未执行完整训练集波形去重。[核查记录](../../catalog/two_tier/round049/README.md)
