# Polyman 官方鼻压四通道与配套评分片段

## 原件下载

[Polyman.zip](<https://www.edfplus.info/downloads/software/Polyman.zip>)

[发布页](<https://www.edfplus.info/downloads/>) · [文件核验](<../../catalog/two_tier/round104/downloads.json>) · [读取程序](<../../catalog/two_tier/round104/read_demo.py>) · [统计结果](<../../catalog/two_tier/round104/checked.json>)

## 波形和评分依据

原件位于上方官方 Polyman.zip 内。[软件作者说明](https://sites.google.com/view/diegoalvarezestevez/projects/polyman)介绍了演示资料。只读四个 EDF+ 文件，不运行安装程序。配对依据为信号与评分文件的共同名称部分、EDF 内对应的受试者字段与起始时钟。这里只保留匿名序号、相对时间和校验值。

两段均含鼻压 128 Hz、血氧 4 Hz、胸带和腹带各 32 Hz。EDF+ 连续记录 90 块，每块 10 秒，分期从起点连续覆盖 900 秒。第一段含 8 个阻塞性暂停，第二段含 2 个，均在波形内。两路努力带偶有采样点达到数字量程边界。

| 片段 | 胸带到达边界点数 | 腹带到达边界点数 | 胸带最长连续边界段 | 腹带最长连续边界段 |
|---|---:|---:|---:|---:|
| 1 | 42 | 34 | 0.375 秒 | 0.594 秒 |
| 2 | 103 | 498 | 2.031 秒 | 5.906 秒 |

每路努力带每段 28,800 点。第一段有 1 次阻塞性暂停与胸带边界点重叠。设备日志和原始电气输入不在资料内，仅将其标为数字量程边界现象，不能断定传感器断线。

两份评分与[报告生成器的纯评分示例](../POLYMAN_ANNOTATION_DEMOS/README.md)的文件散列以及受试者和时钟组合均不同，没有同一相对起点、时长和类别的事件。未把另一软件的 412 次事件移入本片段。还不能据此确认两个独立受试者或排除裁剪发布。仅用于科研教学，按作者原址获取。

## 实验范围

信号与评分时钟可配对。现行模型首尾各裁去 900 秒，两例各自可用监督时长 0 秒、窗口数 0。未确认人工判读流程与评分完整性，不外推整夜 AHI。未进入训练集去重复核。

## 实验用途

**部分符合。** 两个 15 分钟四通道示例各有对应的阻塞性暂停标注。长度不足，人工评分来源未证实。 本次新增严格准入 0 夜。

[发布方说明](<https://www.edfplus.info/downloads/>) · [核查证据与开放范围](<../../catalog/two_tier/round104/checked.json>) · [本批汇总](../../catalog/two_tier/round104/README.md) · [返回来源目录](../README.md)
