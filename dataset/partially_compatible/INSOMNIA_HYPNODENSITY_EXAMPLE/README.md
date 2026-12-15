# 失眠与睡眠状态感知研究的 PSG 示例

## 原件下载

[psg.edf](<https://zenodo.org/api/records/13143111/files/psg.edf/content>) · [hypnogram.xls](<https://zenodo.org/api/records/13143111/files/hypnogram.xls/content>)

[发布页](<https://zenodo.org/records/13143111>) · [文件核验](<../../catalog/two_tier/round102/downloads.json>) · [读取程序](<../../catalog/two_tier/round102/check_materials.py>) · [统计结果](<../../catalog/two_tier/round102/checked.json>)

## 波形与标签

发布方提供一个 PSG 示例、人工分期和分析代码，采用 CC BY 4.0。抽读 EDF 前 32 KiB。4,356 个 10 秒块共 43,560 秒。42 路包括脑电、眼电、心电、运动和阻抗等。未发现明确的气流、血氧和胸腹带。

已核对 XLS 的完整发布方 MD5，文件解析提示旧式 OLE 容器长度不规则。能读出连续 916 段人工分期，915 个相邻时间差均为 30 秒。分期合计 27,480 秒，短于 EDF 16,080 秒。未按文件起点强行对齐，差额未当作信号掉线。

## 实验范围

没有同时满足当前四通道和人工事件要求的可验证配对。有效监督时长和窗口数未成立，未进行训练集去重，未计入独立原始夜。

**部分符合。** 42 路 EDF 中未找到所需呼吸四路。专家分期表没有呼吸事件区间。

[历史来源登记](metadata.json) · [本批复核](../../catalog/two_tier/round102/README.md) · [返回部分符合目录](../README.md)
