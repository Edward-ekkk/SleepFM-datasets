# Withings 穿戴设备的分组睡眠与夜间心率统计

## 原件下载

[作者原始 XLSX](<https://zenodo.org/api/records/18254262/files/Table_1_summary_measure_V002.xlsx/content>) · [Zenodo 发布页](<https://zenodo.org/records/18254262>) · [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)

已从作者仓库完整读取 229,532 字节并核对发布者 MD5。SHA-256 为 3c34d6736cf45edf218de091a11950b7cfc578eb6cc4a3831f08606c90d39cb8。

## 统计口径

2023 至 2024 年的可穿戴设备资料按人口特征和地区等因素汇总。唯一工作表有 2,491 条分组统计，覆盖 9 类指标，包括 281 行睡眠时长和 281 行夜间平均心率。无逐夜原始信号，表格行数不能换算为受试者数或检查夜数。

Age 列有 234 个单元格被读取库解析为日期，年龄分层应对照原文件格式复核，本批没有把日期值转换为年龄或推算成人比例。

[字段核对](../../catalog/two_tier/round093/withings.json) · [读取程序](../../catalog/two_tier/round093/read_withings.py)

**部分符合。** 公开工作簿提供分组统计，缺少按人和时间排列的连续 PSG、气流及人工事件。 未运行模型，无法建立事件时钟或做训练波形去重，严格新增 0 夜。

[历史来源登记](metadata.json) · [本批复核](../../catalog/two_tier/round093/README.md) · [返回部分符合目录](../README.md)
