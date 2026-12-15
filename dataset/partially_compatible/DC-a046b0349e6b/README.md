# YASA 教学数据中的整夜 EDF 与分期

## 原件下载

[night_young.edf](<https://zenodo.org/api/records/14564285/files/night_young.edf/content>) · [night_young_hypno.csv](<https://zenodo.org/api/records/14564285/files/night_young_hypno.csv/content>)

[发布页](<https://zenodo.org/records/14564285>) · [文件核验](<../../catalog/two_tier/round102/downloads.json>) · [读取程序](<../../catalog/two_tier/round102/check_materials.py>) · [统计结果](<../../catalog/two_tier/round102/checked.json>)

## 文件范围

CC BY 4.0。该库是用于 YASA 的测试和教学文件集合。核查 night_young.edf 的前 32 KiB 与完整同名 CSV。另有 NPZ、FIF 和片段，未把它们按新受试者计数。

EDF 含 9,640 个 3 秒块，28,920 秒，23 路均为 200 Hz，包括脑电、眼电、肌电和心电。CSV 有 964 行分期值。按每段 30 秒计算与记录总长相符，尚无独立的时间起点证明。用途限于分期文件读取测试。

## 实验范围

没有同时满足当前四通道和人工事件要求的可验证配对。有效监督时长和窗口数未成立，未进行训练集去重，未计入独立原始夜。

**部分符合。** 抽读的 23 路 EDF 中未见四路呼吸信号。配套 CSV 仅有分期。

[历史来源登记](metadata.json) · [本批复核](../../catalog/two_tier/round102/README.md) · [返回部分符合目录](../README.md)
