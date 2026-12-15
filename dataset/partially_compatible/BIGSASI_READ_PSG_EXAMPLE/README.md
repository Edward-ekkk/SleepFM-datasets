# bigsasi 读取示例中的四通道与 XML 呼吸事件

## 原件与访问条件

[原始说明](<https://github.com/bigsasi/read-psg/tree/2c4356e6512bf341b2d83c1a7b742d549f931044>)。仅作来源甄别。配置与[既有参考的公开采集说明](https://sleepdata.org/datasets/shhs/pages/10-montage-and-sampling-rate-information-shhs1.md)相似。对照已有去重参考时，8,080 份中有 3 份声明相同时长，均未同时匹配呼吸事件数量和标签时间摘要。参考范围和标签预处理有局限，不能据此认定新队列或排除原库衍生。[核对范围](../../catalog/two_tier/round107/timeline_check.json)

## 采集条件和样本范围

仓库列出 1 份 EDF 和 1 份 XML。仅核对信号前 32 KiB 和完整 XML，未下载整夜波形。EDF 头为 32,520 个 1 秒块，文件目录所列大小与头部声明相符。气流 NEW AIR、胸带、腹带均为 10 Hz，血氧为 1 Hz。

XML 有 1,084 个 30 秒分期。实际 370 行事件包含 85 次低通气和 2 次阻塞性暂停，均在声明时长内。36 行事件设置未当作评分。人工判读来源、时钟起点、受试者年龄和整夜质量未证实。[核对结果](../../catalog/two_tier/round107/checked.json) · [读取代码](../../catalog/two_tier/round107/read_examples.py)

## 当前状态

来源和研究再使用许可未明确。单列为待溯源示例，不作独立原始夜。 没有进入 TimeBase 训练或整夜 AHI 评估。有效四路监督时长及窗口数未核定，没有通过训练集去重。

## 实验用途

**部分符合。** 来源和研究再使用许可未明确。单列为待溯源示例，不作独立原始夜。 本次新增严格准入 0 夜。

[发布方说明](<https://github.com/bigsasi/read-psg/tree/2c4356e6512bf341b2d83c1a7b742d549f931044>) · [核查证据与开放范围](<../../catalog/two_tier/round107/clinical.json>) · [本批汇总](../../catalog/two_tier/round107/README.md) · [返回来源目录](../README.md)
