# SSAQS 墨西哥大学生的腕表血氧和睡眠汇总

## 原件下载

[发布页](<https://doi.org/10.5281/zenodo.18706837>) · [登记信息](<https://api.datacite.org/dois/10.5281/zenodo.18706837>) · [本版文件目录](<https://zenodo.org/api/records/18706837/files>)

[SSAQS dataset.zip](<https://zenodo.org/api/records/18706837/files/SSAQS%20dataset.zip/content>)

已核对发布方校验值并计算 SHA-256。保留原字节下载地址，引用和使用遵守发布页许可。

## 分钟级质控

2025 年 2 至 7 月，两所大学使用 Fitbit Inspire 3。ZIP 中有 35 个日问卷目录，32 个同时含 oxygen.csv 和 sleep.csv。32 份完整血氧序列按逐目录带时间和值的摘要检查均不完全相同，未确认受试者跨来源身份。

978,367 行血氧记录。按目录分开，没有重复时间戳。188,398 个读数正好为 50。按时间相邻必须恰隔 60 秒计算，32 份导出都出现连续至少 5 点等于 50 的片段，共 6,511 段，最长连续 120 点。文件没有说明 50 的物理含义，不能据此标为掉线、削顶或低氧。

1,829 行睡眠汇总仅提供时刻、评分及深睡分钟数，不用来反推整夜边界。[相关来源](<../DC-59caa82f1bf2/README.md>)登记疑似同一项目，两个版本不累计。发布页标示 CC BY 4.0。

[读取与核对代码](<../../catalog/two_tier/round098/read_conditions.py>) · [统计结果](<../../catalog/two_tier/round098/conditions.json>) · [文件校验值](<../../catalog/two_tier/round098/receipts.json>)

## 模型适用范围

Fitbit Inspire 3 腕表分钟血氧与睡眠汇总用于检查重复值和采集间断。没有气流、胸腹双带或人工事件。

未确认同一成人睡眠记录提供气流、胸腹双带、血氧和人工呼吸事件。未计算监督窗口或完成训练集去重，严格新增 0 夜。[本批筛选记录](<../../catalog/two_tier/round098/sources.json>)

[历史来源登记](metadata.json) · [本批复核](../../catalog/two_tier/round098/README.md) · [返回部分符合目录](../README.md)
