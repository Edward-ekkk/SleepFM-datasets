# bigsasi 觉醒检测示例中的睡眠分期和记录边界

## 原件下载

[arousals-detection.zip](<https://codeload.github.com/bigsasi/arousals-detection/zip/7034ef739e0d34e5a8b1e0bed0f6ec8d2ab7624b>)

[发布页](<https://github.com/bigsasi/arousals-detection/tree/7034ef739e0d34e5a8b1e0bed0f6ec8d2ab7624b/DemoFiles>) · [文件核验](<../../catalog/two_tier/round107/downloads.json>) · [读取程序](<../../catalog/two_tier/round107/read_examples.py>) · [统计结果](<../../catalog/two_tier/round107/checked.json>)

## 实际文件

作者在觉醒检测软件中给出一对 EDF。原始 ZIP 为 48,549,402 字节，按固定版本取得。两份 EDF 的 Git 对象及完整文件摘要见上方索引和结果。只按字节解析文件，不运行第三方软件。文件名提示儿童，未核实招募流程、监测设备和人工评分者。代码许可不能单独证明临床数据的再分发许可，原件由作者仓库提供。

## 信号、分期与可用范围

脑电、颏肌电和心电各 256 Hz。信号与评分文件头的受试者和起始时钟字段相符。波形含 1,312 个 30 秒块，共 39,360 秒。评分含 92 段首尾相连的睡眠分期，共 39,600 秒，末段清醒超出波形 240 秒。读取时只按共同时间范围计算，不补齐信号。

在信号范围内，清醒 275 个时期、N1 30 个、N2 258 个、N3 507 个、REM 242 个。配套文件还含关灯、开灯时刻，未找到呼吸暂停或低通气起止。有效四路事件监督时长 0，监督窗口 0。

## 实验范围

没有同时满足当前四通道和人工事件要求的可验证配对。有效监督时长和窗口数未成立，未进行训练集去重，未计入独立原始夜。

## 实验用途

**部分符合。** 儿童演示记录只有脑电、颏肌电和心电。可测试分期越界处理。没有可供成人呼吸模型使用的四通道或事件。 本次新增严格准入 0 夜。

[发布方说明](<https://github.com/bigsasi/arousals-detection/tree/7034ef739e0d34e5a8b1e0bed0f6ec8d2ab7624b/DemoFiles>) · [核查证据与开放范围](<../../catalog/two_tier/round107/checked.json>) · [本批汇总](../../catalog/two_tier/round107/README.md) · [返回来源目录](../README.md)
