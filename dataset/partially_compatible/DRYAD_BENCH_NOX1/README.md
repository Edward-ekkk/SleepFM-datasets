# Nox T3 公开演示波形与六段台架重放

## [第 116 批核对](../../catalog/two_tier/round116/README.md)

[Dryad 清单](https://doi.org/10.5061/dryad.55nc054)仅列一个台架试验包。按同一 DOI 和历史核查归并，不重复下载。保留设备和计时诊断用途。现有演示没有人工事件时间轴。 本批未新增严格准入记录。

## 原件下载

[Bench_test_raw_data.zip](<https://zenodo.org/api/records/4944090/files/Bench_test_raw_data.zip/content>)

[发布页](<https://doi.org/10.5061/dryad.55nc054>) · [下载与 SHA-256 清单](<../../catalog/two_tier/round100/downloads.json>)

## 实际文件

[发布存档](https://zenodo.org/records/4944090)沿用同一 Dryad DOI。之前的文件入口返回 403，本次从公开存档取回 ZIP 并核对 MD5。单份 EDF 共 3,366 个 10 秒数据块，时长 33,660 秒。鼻压 200 Hz，胸腹感应带各 25 Hz，血氧 3 Hz。七路均非恒定值。RIP Flow 为派生气流，不能标作独立鼻压或热敏。

六张台架计时表包括 Flow、P1、P2、Time 和触发列。逐表相邻时刻均间隔 50 毫秒。演示文件年龄未知，也没有公开人工事件起止和同夜热敏。[读取程序](<../../catalog/two_tier/round100/check_tables.py>) · [统计和校验](<../../catalog/two_tier/round100/tables.json>)

## 使用范围

实测鼻压、血氧及胸腹双带可读，未附人工事件时间轴。台架重放不增加原始夜。

本批严格新增 0 夜，未完成训练集重叠核验。

[历史来源登记](metadata.json) · [本批复核](../../catalog/two_tier/round100/README.md) · [返回部分符合目录](../README.md)
