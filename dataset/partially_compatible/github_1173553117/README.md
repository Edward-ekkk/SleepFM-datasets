# 240548/ApneaDetection

## 原件与访问条件

[项目主页](<https://github.com/240548/ApneaDetection>) · [项目说明](<https://raw.githubusercontent.com/240548/ApneaDetection/HEAD/README.md>) · [文件目录快照](<https://api.github.com/repos/240548/ApneaDetection/git/trees/f3feaeb0d61002b3b22672e031023276f7fc16ec?recursive=1>)

[技术报告](<https://raw.githubusercontent.com/240548/ApneaDetection/f3feaeb0d61002b3b22672e031023276f7fc16ec/technical_report_Podhorna.pdf>) · [结构和标签统计](../../catalog/two_tier/round094/excerpt_checks.json)

132 个一分钟片段，每段心电和脉搏波各 15,360 个采样值。脚本标为 256 Hz。三类人工事件掩码各 1,920 点，推算 32 Hz，未核实整夜时钟。60 段阻塞、16 段中枢、11 段低通气和 45 段阴性与 Type 字段一致。两段出现非有限值或恒定通道。

技术报告的局限部分提到 MESA，未找到逐段独立来源证明。按可能与训练来源重叠处理。只保留元数据和统计，不提供信号镜像或自动下载入口，片段数不计入独立原始记录。

## 准入判断

双路心电与脉搏波片段有呼吸事件掩码，报告提及 MESA。来源无法排除训练重叠，不加入原件索引。

同一仓库的其他入口为 [GITHUB_240548_ApneaDetection](../GITHUB_240548_ApneaDetection/README.md)。合并追踪此仓库，不重复计数。仓库身份相同不能证明受试者与其他队列无重叠。

本批未核实可做事件监督的四路整夜时长及窗口数，未完成训练集去重。没有将程序、目录或引用的队列计作新数据。访问与许可按发布方说明执行。

部分符合，严格准入新增 0 条。[仓库级依据](../../catalog/two_tier/round094/repository_checks.json) · [目录类型统计](../../catalog/two_tier/round094/trees.json)

[历史来源登记](metadata.json) · [本批复核](../../catalog/two_tier/round094/README.md) · [返回部分符合目录](../README.md)
