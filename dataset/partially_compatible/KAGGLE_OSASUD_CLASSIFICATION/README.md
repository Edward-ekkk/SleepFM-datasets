# 名为 OSASUD 的十时点分类特征表

## 原件下载

[OSASUD_Dataset CSV ZIP](<https://www.kaggle.com/api/v1/datasets/download/ucimachinelearning/osasud-sleep-apnea-classification-dataset-2026?datasetVersionNumber=1>)

[发布页](<https://www.kaggle.com/datasets/ucimachinelearning/osasud-sleep-apnea-classification-dataset-2026>) · [下载与 SHA-256 清单](<../../catalog/two_tier/round100/downloads.json>)

## 与整夜数据的差别

该 v1 CSV 有 224,303 行、54 列。以 patient 和 timestamp 为组合键只有 80,918 个不同值，其中 42,499 个对应不止一个事件类别。十列 SpO2 特征中有 264,544 个数大于 100，涉及 77,317 行。数值尺度和时间编码不能按逐秒生理量解释。无法确定与作者原件的逐行映射，不能视作原始标注冲突。

[OSASUD 原始来源](<../OSASUD/README.md>) · [核对通过的同源格式转换](<../KAGGLE_OSASUD_PARQUET/README.md>) · [读取程序](<../../catalog/two_tier/round100/check_tables.py>) · [统计和校验](<../../catalog/two_tier/round100/tables.json>)

## 实验用途

**部分符合。** 未提供气流及胸腹带波形。记录键不能唯一识别事件，不作为整夜原始记录。 本次新增严格准入 0 夜。

[发布方说明](<https://www.kaggle.com/datasets/ucimachinelearning/osasud-sleep-apnea-classification-dataset-2026>) · [核查证据与开放范围](<../../catalog/two_tier/round100/downloads.json>) · [本批汇总](../../catalog/two_tier/round100/README.md) · [返回来源目录](../README.md)
