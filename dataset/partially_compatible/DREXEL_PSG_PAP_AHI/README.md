# Drexel 实验室 PSG 与居家 PAP 设备 AHI 配对表

## 原件下载

[S1 Dataset.xlsx：临床 PSG 与居家 PAP 的 AHI 对照](<https://ndownloader.figshare.com/files/8000839>)

可下载患者级 AHI 工作簿；没有逐夜波形、同步气流或逐事件时间，不能直接运行波形模型。

[PLOS 期刊的同一附件](<https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0174458.s001>) · [发布方说明](<https://doi.org/10.1371/journal.pone.0174458>) · [项目文件清单或核查记录](<ORIGINALS_SOURCE_DOWNLOAD.json>)

**部分符合。** 已取得患者级 AHI 工作簿，缺原始波形和逐事件时间轴。 [原始论文](https://doi.org/10.1371/journal.pone.0174458)

作者回顾美国费城 Drexel 睡眠中心 280 名成人的滴定或分夜检查。原表有 280 个不同顺序编号，其中 **163 人**同时有最佳压力下的 PSG AHI 和居家 PAP 设备报告的 AHI。前者是滴定夜特定压力下的指标，后者汇总随后多日的设备数据。

这张表可以研究两种 AHI 定义在同一人身上的差异。表中没有气流、两条努力带、血氧波形或人工事件起止，也没有同一夜的模型输出，不能据此计算冻结 TimeBase 的整夜四分类 ACC。

原表按作者发布的字节存放，28,726 字节。作者为 Ritwick Agrawal、Julie A. Wang、Anita G. Ko 和 Joanne E. Getsy，许可为 CC BY 4.0。安装 openpyxl 后在来源目录运行 `python read_ahi.py`，默认读取原表并返回具有两项 AHI 的人数。[原表](data/S1%20Dataset.xlsx) · [读取代码](read_ahi.py) · [发布与校验清单](ORIGINALS_SOURCE_DOWNLOAD.json) · [附件 DOI](https://doi.org/10.1371/journal.pone.0174458.s001) · [许可](https://creativecommons.org/licenses/by/4.0/)

新增可做四通道事件监督的原始记录 0。该来源没有记录级实验准入，未作完整训练集去重。[来源核查](../../catalog/two_tier/round046/evidence.json) · [目录信息](metadata.json)
