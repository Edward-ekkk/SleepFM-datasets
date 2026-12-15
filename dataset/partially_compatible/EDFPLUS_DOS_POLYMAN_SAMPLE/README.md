# DOS Polyman 附带的口鼻热敏短记录

## 原件下载

[dospolyman.zip](<https://www.edfplus.info/downloads/software/dospolyman.zip>)

[发布页](<https://www.edfplus.info/downloads/>) · [文件核验](<../../catalog/two_tier/round103/downloads.json>) · [读取程序](<../../catalog/two_tier/round103/check_examples.py>) · [统计结果](<../../catalog/two_tier/round103/checked.json>)

## 采集与限制

只读取 ZIP 内的 REC 信号，用 EDF 头部确认 40 个连续数据块，每块 30 秒。七个通道包括两路脑电、眼电、肌电、口鼻热敏、体温和标记按钮。标记按钮没有呼吸事件分类和持续时间。两端各裁去 900 秒后候选窗口为 0。

适合测试旧格式和低采样率。没有将片段推算为整夜，也未认定为独立新队列。只需从压缩包按数据文件读取，无需安装或执行其中的旧版软件。

## 实验范围

没有同时满足当前四通道和人工事件要求的可验证配对。有效监督时长和窗口数未成立，未进行训练集去重，未计入独立原始夜。

## 实验用途

**部分符合。** 只有 1 Hz 口鼻热敏，缺两路努力带、血氧与可验证的呼吸事件。 本次新增严格准入 0 夜。

[发布方说明](<https://www.edfplus.info/downloads/>) · [核查证据与开放范围](<../../catalog/two_tier/round103/checked.json>) · [本批汇总](../../catalog/two_tier/round103/README.md) · [返回来源目录](../README.md)
