# CPAP Exporter 三种设备的血氧占位与事件

## 原件下载

[项目主页](<https://github.com/CascadePass/CPAP-Exporter>) · [项目说明](<https://raw.githubusercontent.com/CascadePass/CPAP-Exporter/HEAD/README.md>) · [文件目录快照](<https://api.github.com/repos/CascadePass/CPAP-Exporter/git/trees/9d6fc359f4ad5d08e89ce42f2eb9c668d8ebcc0c?recursive=1>)

[气流 EDF](<https://raw.githubusercontent.com/CascadePass/CPAP-Exporter/9d6fc359f4ad5d08e89ce42f2eb9c668d8ebcc0c/CPAP-Exporter.Integration.Tests/MachineData/ResMed/AirCurve/10/VAuto/DATALOG/20250202/20250202_223724_BRP.edf>) · [血氧 EDF](<https://raw.githubusercontent.com/CascadePass/CPAP-Exporter/9d6fc359f4ad5d08e89ce42f2eb9c668d8ebcc0c/CPAP-Exporter.Integration.Tests/MachineData/ResMed/AirCurve/10/VAuto/DATALOG/20250202/20250202_223725_SAD.edf>) · [事件 EDF](<https://raw.githubusercontent.com/CascadePass/CPAP-Exporter/9d6fc359f4ad5d08e89ce42f2eb9c668d8ebcc0c/CPAP-Exporter.Integration.Tests/MachineData/ResMed/AirCurve/10/VAuto/DATALOG/20250202/20250202_223717_EVE.edf>) · [全部 49 个固定版本链接与散列](../../catalog/two_tier/round094/samples.json)

作者的集成测试目录共有 52 个 EDF，跳过 3 个 STR 统计文件，检查其余 49 个文件，按 SHA-256 对应 46 份不同内容。每份均比对 Git blob。未确认临床来源、受试者身份或独立分发授权，只保留原站链接。设备名称取自目录。

## 按文件头时间配对

| 目录 | 气流与血氧文件对 | 气流秒数 | 血氧为 −1 的秒数 | 呼吸设备标记 |
|---|---|---|---|---|
| AirBreak AS10 | 4 | 32,700 | 32,700 | 0 |
| AirCurve 10 | 5 | 33,000 | 33,000 | 12 |
| AirSense 11 | 4 | 32,100 | 32,100 | 3 |

治疗气流为 25 Hz，血氧为 1 Hz。按 EDF 内部起点对照，血氧起点比气流晚 0 至 2 秒。13 对片段的血氧值全部为 −1，不能作为生理测量。没有完整胸腹带或合格的四路窗口。组间不能推算独立夜数。

EVE 文件中的 15 个设备标记均完整落在相应气流区间。包含中枢 11 个、阻塞 1 个、低通气 3 个。未确认人工评分。保留用于检查占位值识别、时差处理与设备事件读取。未做整夜 AHI 或训练去重。

[读取器](../../catalog/two_tier/round094/read_samples.py) · [分设备核查](../../catalog/two_tier/round094/device_checks.json)

## 准入判断

三类治疗设备测试数据可检查气流时间轴。13 份血氧全程为 −1，缺胸腹带，设备标记不能用作人工监督。

部分符合，严格准入新增 0 条。[仓库级依据](../../catalog/two_tier/round094/repository_checks.json) · [目录类型统计](../../catalog/two_tier/round094/trees.json)

[历史来源登记](metadata.json) · [本批复核](../../catalog/two_tier/round094/README.md) · [返回部分符合目录](../README.md)
