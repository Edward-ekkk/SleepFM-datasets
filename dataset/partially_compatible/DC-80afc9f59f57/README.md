# ElderlyPhysio-v02 腕表血氧、设备分期与呼吸率

## 原件下载

[发布页](<https://doi.org/10.5281/zenodo.18745170>) · [登记信息](<https://api.datacite.org/dois/10.5281/zenodo.18745170>) · [本版文件目录](<https://zenodo.org/api/records/18745170/files>)

[ElderlyPhysio-V02.zip](<https://zenodo.org/api/records/18745170/files/ElderlyPhysio-V02.zip/content>)

已核对发布方校验值并计算 SHA-256。保留原字节下载地址，引用和使用遵守发布页许可。

## 采样时间与标识

SPO2.csv 中 17,807 行对应 17,474 个不同时间戳，额外 333 行均与同一时刻的数值相同。2,508 个不同时间戳读数为 50，最长连续 13 个分钟采样点。无法判断 50 是设备边界、无效编码还是真实读数。

Sleep Stages.csv 有 2,664 行和 45 个不同睡眠编号。使用带时区的起止字段构成左闭右开区间并集，包含清醒和躁动。仅 2,093 个独立血氧时间戳落入该并集。分母是血氧采样点，不是睡眠时长。未因另有 +07:00 的本地偏移列而重复平移。

汇总 JSON 的 45 个日志号与分期表没有精确编号交集，逐天 JSON 的 53 个日志号与分期表有 4 个相同。不同表的编号可能采用不同体系。另有 3,225 行合成索引表缺时区，未按行号配对，未认定有 45 个独立夜。呼吸率文件只有 52 行汇总。发布页标示 CC BY 4.0。

[读取与核对代码](<../../catalog/two_tier/round098/read_conditions.py>) · [统计结果](<../../catalog/two_tier/round098/conditions.json>) · [文件校验值](<../../catalog/two_tier/round098/receipts.json>)

## 模型适用范围

可比较分期表和分钟血氧的时钟及重复时间戳。呼吸率是汇总量，未提供胸腹带、实测气流或人工事件。

未确认同一成人睡眠记录提供气流、胸腹双带、血氧和人工呼吸事件。未计算监督窗口或完成训练集去重，严格新增 0 夜。[本批筛选记录](<../../catalog/two_tier/round098/sources.json>)

[历史来源登记](metadata.json) · [本批复核](../../catalog/two_tier/round098/README.md) · [返回部分符合目录](../README.md)
