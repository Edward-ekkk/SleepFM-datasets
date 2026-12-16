# Mobile Sleep Lab 移动与固定睡眠实验室

## [第 118 批核对](../../catalog/two_tier/round118/README.md)

[移动睡眠实验室论文](https://pmc.ncbi.nlm.nih.gov/articles/PMC11706495/)指向已登记的移动与固定实验室对照资料。可用于采集环境研究，按原来源保留。没有取得新的独立呼吸事件记录。 本批未新增严格准入记录。

## 原件下载

[s00109_HSL1.EDF](<https://zenodo.org/api/records/14020530/files/s00109_HSL1.EDF/content>) · [s00109_MSL1.EDF](<https://zenodo.org/api/records/14020530/files/s00109_MSL1.EDF/content>) · [SleepStaging.csv](<https://zenodo.org/api/records/14020530/files/SleepStaging.csv/content>)

[发布页](<https://zenodo.org/records/14020530>) · [文件核验](<../../catalog/two_tier/round102/downloads.json>) · [读取程序](<../../catalog/two_tier/round102/check_materials.py>) · [统计结果](<../../catalog/two_tier/round102/checked.json>)

## 采集与原件

[原始论文](https://pmc.ncbi.nlm.nih.gov/articles/PMC11706495/)比较 15 名健康成人在传统实验室和移动实验室的睡眠。每人每种环境各两夜。HSL 为固定实验室，MSL 为移动实验室。发布方采用 CC BY 4.0。

[全部 60 份 EDF 的官方地址、大小和 MD5](../../catalog/two_tier/round102/mobile_index.json) · [历史核对](../../catalog/two_tier/round001/non_github_source_manifest_search.json)。原始 EDF 合计 28,076,250,400 字节。本次读取同一编号两种环境的各 32 KiB 文件头和一份完整 CSV，未下载全套 EDF。

## 信号和分期

两份文件各 14 路，均为 500 Hz，包含脑电、眼电、肌电、心电等。未见口鼻气流、血氧或胸腹带。两份 EDF 分别长 31,727 和 31,883 秒。文件名和分期表 60 组列名一一对应。66,876 个分期的编号连续，跨午夜按日循环复核后相邻时间均隔 30 秒。分期不提供每次暂停或低通气起止。

## 实验范围

没有同时满足当前四通道和人工事件要求的可验证配对。有效监督时长和窗口数未成立，未进行训练集去重，未计入独立原始夜。

**部分符合。** 移动与固定实验室各抽读一份 EDF，均缺当前呼吸模型的四路信号。60 份记录对应分期表。

[历史来源登记](metadata.json) · [本批复核](../../catalog/two_tier/round102/README.md) · [返回部分符合目录](../README.md)
