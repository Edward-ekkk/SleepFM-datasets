# APNEA_Project 的四通道 EDF 样例

## 原件下载

[项目主页](<https://github.com/ZachLoschin/APNEA_Project>) · [项目说明](<https://raw.githubusercontent.com/ZachLoschin/APNEA_Project/HEAD/README.md>) · [文件目录快照](<https://api.github.com/repos/ZachLoschin/APNEA_Project/git/trees/7fceb4b75623917a14cc527610d0f7c102b6aade?recursive=1>)

[固定版本 EDF 原件](<https://raw.githubusercontent.com/ZachLoschin/APNEA_Project/7fceb4b75623917a14cc527610d0f7c102b6aade/PythonCode/data/20180529_121901_0000204000027_Export.edf>) · [原始文件清单](../../catalog/two_tier/round094/samples.json) · [输入检查](../../catalog/two_tier/round094/psg_checks.json)

完整读取 99,475,904 字节，并比对 Git blob 及 SHA-256。仅保留仓库提供的链接和读取代码，未确认允许另行分发。文件的 SHA-256 为 d28567907f39fa76fba00dd30226445661679a42469c0330b4b07c95f3db97d4。

## 四通道与时间轴

项目分析霍奇金淋巴瘤幸存者及暂停患者的纺锤波。目录内找到 1 份 EDF，13 个通道，53,595 个连续一秒数据块，合计 14 小时 53 分 15 秒。原始记录时长包括非睡眠时段的可能性，无法确认该文件对应的成人身份、睡眠时长以及是否只含一次检查。

| 输入 | 原名 | 采样率 | 观测到的问题 |
|---|---|---|---|
| 气流 | Airflow | 16 Hz | 120 个一秒区间内值不变，最长连续 18 秒。传感器类型未标明 |
| 血氧 | SpO2 | 1 Hz | 116 秒为零，其中最长连续 100 秒 |
| 胸带 | Thorax | 64 Hz | 141 个样点触及量程端点 |
| 腹带 | Abdom | 64 Hz | 49 个样点触及量程端点 |

逐通道数字量与 pyEDFlib 完全一致。气流上采样、胸腹带降采样至 32 Hz，血氧保持原始秒值。按滤波器支撑范围排除量程端点影响，使用项目原归一化与窗口函数。未额外放宽触顶条件，也未据单秒恒值推断传感器脱落。

## 能读入的窗口和能监督的窗口

首尾各去掉 900 秒后保留 51,795 秒，四路联合有效 51,665 秒。80 秒上下文，步长 10 秒，候选 5,172 个，实际读出 5,069 个有限的四路输入。98.0% 是输入通过比例。已保留窗口仍覆盖 109 秒气流恒值，建议作为质量检查样例。未运行冻结模型。

EDF 没有事件注释通道。项目的 5 个 XLSX、2 个 CSV 及 JASP 表结构提供统计信息，见到 AHI 等汇总字段，未核实与此文件对应的逐次人工暂停和低通气起止。可认证的事件监督窗口为 0，未将缺失标注记作阴性。

[输入读取器](../../catalog/two_tier/round094/read_psg.py) · [表结构核查](../../catalog/two_tier/round094/tables.json) · [公开去重范围](../../catalog/two_tier/round094/public_identity.json)。与 32 份已有清单的 1,515 行整路信号散列未发现完全相同项。无法排除片段重叠、处理差异或同人复测，训练库仍待查。

## 准入判断

实际取得一份四通道 EDF，缺少与原件对应的逐次人工呼吸事件。可测试读取和真实量程触顶。

同一仓库的其他入口为 [GITHUB_ZachLoschin_APNEA_Project](../GITHUB_ZachLoschin_APNEA_Project/README.md)。合并追踪此仓库，不重复计数。仓库身份相同不能证明受试者与其他队列无重叠。

部分符合，严格准入新增 0 条。[仓库级依据](../../catalog/two_tier/round094/repository_checks.json) · [目录类型统计](../../catalog/two_tier/round094/trees.json)

[历史来源登记](metadata.json) · [本批复核](../../catalog/two_tier/round094/README.md) · [返回部分符合目录](../README.md)
