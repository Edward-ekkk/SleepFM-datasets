# 六路脑电与两夜呼吸指标表

## 原件下载

[patients.csv](<https://www.kaggle.com/api/v1/datasets/download/yfrite/polysom/patients.csv?datasetVersionNumber=3>)

[发布页](<https://www.kaggle.com/datasets/yfrite/polysom>) · [下载与 SHA-256 清单](<../../catalog/two_tier/round100/downloads.json>)

已核对第 3 版文件目录和 patients.csv。40 位用户各有两个夜编号，AHI 列有 40 个非空值。不能把其余空值补为零。作者将 AHI 的分母定义为记录时长。公开目录另列 80 个 NPY，发布者称为六路 EEG，未下载这些文件。[读取程序](<../../catalog/two_tier/round100/check_tables.py>) · [统计和校验](<../../catalog/two_tier/round100/tables.json>)

## 实验用途

**部分符合。** 40 位用户共 80 个用户夜键，仅提供整夜指标和脑电目录。未确认四路呼吸波形或逐事件时间。 本次新增严格准入 0 夜。

[发布方说明](<https://www.kaggle.com/datasets/yfrite/polysom>) · [核查证据与开放范围](<../../catalog/two_tier/round100/downloads.json>) · [本批汇总](../../catalog/two_tier/round100/README.md) · [返回来源目录](../README.md)
