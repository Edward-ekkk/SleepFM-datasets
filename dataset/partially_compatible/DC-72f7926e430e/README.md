# 高密度睡眠脑电的坏导与异常时段

## 原件下载

[发布页](<https://doi.org/10.5281/zenodo.15222132>) · [登记信息](<https://api.datacite.org/dois/10.5281/zenodo.15222132>) · [文件目录响应](<https://zenodo.org/api/records/15222132/files>)

[nap_annotations.txt](<https://zenodo.org/api/records/15222132/files/nap_annotations.txt/content>) · [older_adult_annotations.txt](<https://zenodo.org/api/records/15222132/files/older_adult_annotations.txt/content>) · [young_adult_annotations.txt](<https://zenodo.org/api/records/15222132/files/young_adult_annotations.txt/content>) · [nap_bad_channels.txt](<https://zenodo.org/api/records/15222132/files/nap_bad_channels.txt/content>) · [nap_staging.txt](<https://zenodo.org/api/records/15222132/files/nap_staging.txt/content>) · [older_adult_bad_channels.txt](<https://zenodo.org/api/records/15222132/files/older_adult_bad_channels.txt/content>) · [older_adult_staging.txt](<https://zenodo.org/api/records/15222132/files/older_adult_staging.txt/content>) · [young_adult_bad_channels.txt](<https://zenodo.org/api/records/15222132/files/young_adult_bad_channels.txt/content>) · [young_adult_staging.txt](<https://zenodo.org/api/records/15222132/files/young_adult_staging.txt/content>)

3 份记录分别为午睡、年轻成人整夜、年长成人整夜。作者提供 250 Hz FIF 及每例三份文本。这里只核对九份文本，未推测分期向量的采样单位。

坏导数分别为 7、23、36。异常标记在零时刻截断并合并交叠区间，分别有 357.39、1,158.41、119.12 秒。午睡资料含一处约 2.90 秒的 BAD_ACQ_SKIP。其余异常标签包含峰值和坏时段，不能归为同一种采集故障。

发布页标示 CC BY 4.0。请遵守原许可，引用原作者。[读取代码](<../../catalog/two_tier/round097/read_devices.py>) · [核查结果](<../../catalog/two_tier/round097/devices.json>) · [校验清单](<../../catalog/two_tier/round097/receipts.json>)

## 适用范围

高密度 EEG 有坏导名、带时间的异常段和睡眠阶段，可检查缺损处理。没有呼吸事件监督。

未确认同一成人睡眠记录提供气流、胸腹双带、血氧和人工呼吸事件。未计算模型监督时长、窗口或完整训练集重叠，严格新增 0 条。[核查记录](<../../catalog/two_tier/round097/sources.json>)

[历史来源登记](metadata.json) · [本批复核](../../catalog/two_tier/round097/README.md) · [返回部分符合目录](../README.md)
