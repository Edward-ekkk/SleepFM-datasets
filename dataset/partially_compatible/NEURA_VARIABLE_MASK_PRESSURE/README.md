# 澳大利亚 NeuRA 面罩压力与呼吸流量片段

## 原件下载

[S2 ZIP 内的 Sample_data.mat 与作者代码](<https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371%2Fjournal.pone.0179030.s002>)

附件有一段约95.7秒的实测气流及面罩压力和呼吸检测代码；缺整夜四通道与人工睡眠呼吸事件。

[发布方说明](<https://doi.org/10.1371/journal.pone.0179030>) · [项目文件清单或核查记录](<file.json>)

**部分符合。** 出版社原始附件含 95.704 秒流量、会厌压和面罩压，缺血氧、胸腹带及人工暂停和低通气区间。

研究报告在 6 名 OSA 患者和 4 名健康对照中验证呼吸相位检测。实验以面罩气流计测气流，同时记录会厌导管压力和面罩压力。论文另有合成信号实验。可下载的 S2 包中有一份独立的示例 MAT 文件；包中没有这 10 人的分别标识或整夜记录，示例对应哪位、哪个状态未注明。[论文及采集方法](https://doi.org/10.1371/journal.pone.0179030)

| 附件里的信号 | 单位 | 实存采样率 | 点数 | 首点相对时间 |
|---|---|---:|---:|---:|
| 面罩气流 Flow | L/s | 250 Hz | 23,926 | 0.00100 s |
| 会厌压 Pepi | cmH₂O | 250 Hz | 23,926 | 0.00116 s |
| 面罩压 Pmask | cmH₂O | 250 Hz | 23,926 | 0.00120 s |

波形适合比较变压条件下气流和压力测量。三路各覆盖 95.704 秒，首末采样点相距 95.700 秒。论文写压力的采集率是 1,000 Hz，附件三路实际都以 250 Hz 保存，读取时保留各自时间轴。代码计算的吸气和呼气起点是呼吸相位，附件没有人工呼吸暂停或低通气事件标签。新增采集为 1 个短片段，新增严格原始夜 0 条。

在本目录运行 `python read_sample.py` 可查看字段、单位与时间轴；Python 接口 `read_sample()` 返回各通道原数值和各自的时间向量，需要 h5py 和 NumPy。[读取代码](read_sample.py) · [原样 ZIP](data/pone.0179030.s002.zip) · [文件校验](file.json)

原附件作者为 Chinh Duc Nguyen、Jason Amatoury、Jayne C. Carberry 和 Danny J. Eckert，2017 年发表于 PLOS ONE，依期刊 CC BY 条款原样保存。[出版社附件](https://doi.org/10.1371/journal.pone.0179030.s002) · [期刊许可](https://journals.plos.org/plosone/s/licenses-and-copyright)
