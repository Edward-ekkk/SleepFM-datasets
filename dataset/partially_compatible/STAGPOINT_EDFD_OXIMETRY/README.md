# StagPoint 不连续血氧记录与三个连续分段

## 原件下载

[Discontinuous2.edf](<https://raw.githubusercontent.com/EEGKit/StagPoint.EuropeanDataFormat.Net/ef55beeddceae45fc529fc1e508b7102f343fbfa/StagPoint.Edf.Tests/Test%20Files/Discontinuous2.edf>) · [PulseOximetry1.EDF](<https://raw.githubusercontent.com/EEGKit/StagPoint.EuropeanDataFormat.Net/ef55beeddceae45fc529fc1e508b7102f343fbfa/StagPoint.Edf.Tests/Test%20Files/PulseOximetry1.EDF>) · [PulseOximetry2.EDF](<https://raw.githubusercontent.com/EEGKit/StagPoint.EuropeanDataFormat.Net/ef55beeddceae45fc529fc1e508b7102f343fbfa/StagPoint.Edf.Tests/Test%20Files/PulseOximetry2.EDF>) · [PulseOximetry3.EDF](<https://raw.githubusercontent.com/EEGKit/StagPoint.EuropeanDataFormat.Net/ef55beeddceae45fc529fc1e508b7102f343fbfa/StagPoint.Edf.Tests/Test%20Files/PulseOximetry3.EDF>)

[发布页](<https://github.com/EEGKit/StagPoint.EuropeanDataFormat.Net/tree/ef55beeddceae45fc529fc1e508b7102f343fbfa/StagPoint.Edf.Tests/Test%20Files>) · [文件核验](<../../catalog/two_tier/round106/downloads.json>) · [读取程序](<../../catalog/two_tier/round106/read_examples.py>) · [统计结果](<../../catalog/two_tier/round106/checked.json>)

## 时间轴核对

材料来自 EEGKit 维护的 EDF 软件测试文件。四份原始文件均按固定提交下载并核对 Git 对象和 SHA-256。未找到可确认参与者年龄、设备和招募过程的说明。仅提供原址和读取程序。

文件 01 为 EDF+D，包含血氧、心率、运动，每 4 秒每路各 1 点。文件 05、06、07 为 EDF+C。三段共 2,748 块，数字量与刻度和文件 01 一致，8,244 个数值全部匹配。起点和结束都按合并文件的起始时钟换算。

| 分段 | 起点（秒） | 结束（秒，右端不含） | 有信号（秒） | 之后空档（秒） |
|---|---:|---:|---:|---:|
| 05 | 0 | 2,724 | 2,724 | 2,907 |
| 06 | 5,631 | 11,715 | 6,084 | 1,941 |
| 07 | 13,656 | 15,840 | 2,184 | 0 |

实际记录 10,992 秒，时间轴长 15,840 秒。拼接时跳过两处空档会让第三段提前 4,848 秒。源文件存在拼接说明，无法把空档归因为真实设备掉线。四份文件只作一组读取测试。

## 同一目录下的重复示例

另有两个文件与[Polyman 第一例完整信号](../EDFPLUS_POLYMAN_SCORED_PSG/README.md)的 SHA-256 相同。另一个文件的 3,600 个血氧点和 8 次阻塞性暂停的起点与时长也都相同。还有一份评分文件与[报告软件第二份示例](../POLYMAN_ANNOTATION_DEMOS/README.md)字节相同。未给血氧分段附加这些事件。详见[复用文件校验与源对象](../../catalog/two_tier/round106/mirrors.json)。

## 实验范围

没有同时满足当前四通道和人工事件要求的可验证配对。有效监督时长和窗口数未成立，未进行训练集去重，未计入独立原始夜。

## 实验用途

**部分符合。** 不连续 EDF 与分段逐点相同。可测读取器是否误把时间缺口拼接。没有四通道和人工呼吸事件配对。 本次新增严格准入 0 夜。

[发布方说明](<https://github.com/EEGKit/StagPoint.EuropeanDataFormat.Net/tree/ef55beeddceae45fc529fc1e508b7102f343fbfa/StagPoint.Edf.Tests/Test%20Files>) · [核查证据与开放范围](<../../catalog/two_tier/round106/checked.json>) · [本批汇总](../../catalog/two_tier/round106/README.md) · [返回来源目录](../README.md)
