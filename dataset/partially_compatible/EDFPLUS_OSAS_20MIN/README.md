# OSAS 口鼻热敏与胸腹带四路片段

## 原件下载

[osas.zip](<https://www.edfplus.info/downloads/files/osas.zip>)

[发布页](<https://www.edfplus.info/downloads/>) · [文件核验](<../../catalog/two_tier/round103/downloads.json>) · [读取程序](<../../catalog/two_tier/round103/check_examples.py>) · [统计结果](<../../catalog/two_tier/round103/checked.json>)

## 采集与去重

两个版本的前 17 个通道逐样本一致，合计只对应一段 1,200 秒记录。口鼻热敏气流、可变电阻胸带、可变电阻腹带与 Nellcor 血氧均为 100 Hz。可用于测试热敏、胸腹带和血氧解码。未发现独立鼻压。

Hypnogram 每 10 秒保存一项，2、3、5 三种状态各有 42、36、42 段。增加的 EDF+ 注释通道只有 1,556 条 QRS 标记。这两种标注都不能提供呼吸事件监督。两端各裁去 900 秒并要求 80 秒输入时，候选窗口为 0。

按作者提供的原始压缩包下载，未修改或重新分发数据。

## 实验范围

没有同时满足当前四通道和人工事件要求的可验证配对。有效监督时长和窗口数未成立，未进行训练集去重，未计入独立原始夜。

## 实验用途

**部分符合。** 20 分钟实测四通道，同一片段的两个版本。没有逐事件暂停或低通气评分。 本次新增严格准入 0 夜。

[发布方说明](<https://www.edfplus.info/downloads/>) · [核查证据与开放范围](<../../catalog/two_tier/round103/checked.json>) · [本批汇总](../../catalog/two_tier/round103/README.md) · [返回来源目录](../README.md)
