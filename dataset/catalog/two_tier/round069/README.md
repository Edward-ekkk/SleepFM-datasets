# 有人工呼吸事件参照的热敏气流长恒值段

**UCDDB 全部 25 个成人原始夜中有 6 夜共 9 段热敏读数长时间保持为 0，合计 49 分 33 秒。** 按一个完整秒的 8 个数字样本检查，并要求相邻整秒为同一数值，持续至少 30 秒。原始 EDF 共 805,861,632 字节，逐份验证了作者公布的 SHA-256；全部 25 份人工呼吸事件表也通过校验。[25 夜逐条检查结果](ucddb_thermal_quality.json) · [9 段可直接读的区间](../../../partially_compatible/UCDDB/thermal_flat_intervals.jsonl) · [来源](https://physionet.org/content/ucddb/1.0.0/)

| 检查内容 | 结果 |
|---|---:|
| 热敏在声明数字量程上限或下限的恒值段 | 0/9 |
| 四路各自全段恒定 | 9/9 |
| 热敏、胸带、腹带全段为 0，血氧全段为 −2048（原始数字码） | 9/9 |
| 前后直接相邻的 30 秒内，四路各自可见读数变化 | 18/18 |
| 与 9 段相交的官方暂停／低通气事件 | 0（全队列记录内共有 3,318 条） |

分期 TXT 暂按已有读取器的 EDF 开始时刻作为第一个 30 秒分期的起点。9 段在这个时钟下全部对应人工清醒（0 码），合计 2,973 秒。原始数字码原样保留，发布方未定义的值不归入睡眠或清醒。恒值、达到量程端点、技师标记的呼吸事件分别记录。从已有波形无法确定是探头掉落、离床还是导出补值。这里的 9 段可用于信号异常测试，不作为 9 个新增样本或人工故障真值。此次未运行模型。[四路、同夜前后和原始分期](ucddb_stage_and_belts.json)

```sh
python thermal_quality.py ucddb_thermal_quality.json
python thermal_context.py ucddb_thermal_quality.json ucddb_stage_and_belts.json
```

**其他采集条件。** 悉尼三个研究分组均有基线与治疗后 PSG 及技师评分。鼻压采样有显著差异，分别为 [OSAMAS 以 10 Hz 为主](../../../partially_compatible/SYDNEY_OSAMAS_MAS/README.md)、[CRC 100 Hz](../../../partially_compatible/SYDNEY_CRC_MAS/README.md) 和 [PhysMAS 250 Hz](../../../partially_compatible/SYDNEY_PHYSMAS_MAS/README.md)。大学仓库只提供论文，[原始附件目录](sydney_deposit.json)未列逐夜 EDF、RML 或 CSV。另核[牛津 VitalCSI](../../../partially_compatible/OXFORD_VITALCSI/README.md)的 32 Hz 清醒坐位鼻压，个体数据需申请。

[韩国雷达与 PSG](../../../partially_compatible/RADAR_PSG60/README.md)核对了 ScienceDB V1 和 V2 的 60 份 MAT 及 4 份附件，名称、字节数和发布者 MD5 逐一相同。研究级摘要同时写胸、腹，发布论文的字段表只明确列腹带。按可核字段整理，新增独立夜 0。
