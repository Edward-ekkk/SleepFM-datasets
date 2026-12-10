# 第 34 轮　成人 PSG 可获取性和设备气流核查

| 成人临床来源 | 已核实的条件 | 当前可评夜数 |
|---|---|---:|
| [PAAWS](../../../partially_compatible/PAAWS/README.md) | 官方手册列出鼻压、胸腹带、血氧和五种人工呼吸事件。发表链接指向同一机构集合，尚未取得同夜 EDF 和事件 CSV | 0 |
| [德国 CPS](../../../partially_compatible/CPS/README.md) | 113 份诊断 PSG 同时采集鼻压和热敏。原件需要培训认证与数据使用协议 | 0 |
| [克罗地亚 SleepLab Split](../../../partially_compatible/SLEEPLAB_SPLIT_COMORBIDITY_144/README.md) | 论文报告 144 份临床 PSG。原始 EDF 未公开，逐事件起止尚未核实 | 0 |

EITprocessing 两份 Timpel 原件共读取 78,617 帧。第一份开头连续 1,284 帧为零，完整读取后仍有 27,033 帧气流非零。两份文件最长连续零段按设备名义采样率计算分别为 52.10 秒和 35.20 秒。这些零段成因缺少逐帧真值。[采集条件、读取代码和作者原件](../../../partially_compatible/EITPROCESSING_TEST_17423608/README.md)

本轮新增成人事件监督原始记录 0 条。已检查的临床入口见[原始来源核对](CLINICAL_SOURCE_FOLLOWUP.json)。下一轮优先[可公开取得同夜波形与标注的临床来源](../round035/WORKLIST.json)。
