# 厂商两份双气流演示记录有人工键下的呼吸事件

**Nox A1s Mild、Severe 均在同一包列出鼻压、热敏、胸带、腹带和血氧。** 公开评分数据库中，标作 manual 的正时长呼吸暂停和低通气分别有 152 行、245 行。第三份 T3s Flow+Thermistor+Bruxism 也提供所需信号，34 条呼吸事件均标为 automatic。按数据集级别，这两份 A1s 资料是优先双气流候选。它们是厂家演示包，年龄与研究来源、专家独立性、最终评分修订版、有效时长和与训练集的重叠尚未逐项证实，未计入严格目标。[厂商来源说明](https://noxmedical.com/resources/) · [来源卡](../../../partially_compatible/PRIMARY278_NOX_RESOURCE_DEMO/README.md)

| 厂家提供的下载包 | manual 键呼吸事件行数 | automatic 键呼吸事件行数 |
|---|---:|---:|
| [Demo Studies: Concurrent PSG - Nox SAS Data](https://noxmedical.com/wp-content/uploads/2023/05/Concurrent-PSG-Nox-SAS-Data-20230526T141231Z-001.zip) | 1 | 210 |
| [Demo Studies: Concurrent PSG - PSG Data](https://noxmedical.com/wp-content/uploads/2023/05/Concurrent-PSG-PSG-Data-20230526T141239Z-001.zip) | 80 | 190 |
| [Demo Studies: Nox SAS - Healthy Individual](https://noxmedical.com/wp-content/uploads/2023/05/Nox-SAS-Healthy-Individual-20230526T213837Z-001.zip) | 7 | 40 |
| [Demo Recordings - cRIP Flow+PLM](https://noxmedical.com/wp-content/uploads/2020/07/Nox-T3s-Demo-cRip-Flow-PLM-20200708T102319Z-001.zip) | 0 | 143 |
| [Demo Recordings - Flow+Thermistor+Bruxism](https://noxmedical.com/wp-content/uploads/2020/07/Nox-T3s-Demo-FlowThermistorBruxism-20200708T105125Z-001.zip) | 0 | 34 |
| [Demo Recordings - Mask Pressure+PLM](https://noxmedical.com/wp-content/uploads/2020/07/Nox-T3s-Demo-Mask-PressurePLM-20200708T105806Z-001.zip) | 0 | 19 |
| [Demo recording - Healthy Individual](https://noxmedical.com/wp-content/uploads/2023/05/Nox-PSG-SAS-A1s-Complete-Diagnostic-Healthy-Individual-20230523T104701Z-001.zip) | 0 | 35 |
| [Demo recording - Mild AHI](https://noxmedical.com/wp-content/uploads/2023/05/Nox-PSG-1-Diagnostic-Nox-A1s-PSG-Mild_AHI-20230523T105730Z-001.zip) | 152 | 33 |
| [Demo recording - Severe AHI](https://noxmedical.com/wp-content/uploads/2023/05/Nox-PSG-2-Diagnostic-Nox-A1s-PSG-Severe_AHI-20230523T105726Z-001.zip) | 245 | 0 |

计数来自原始 SQLite 中未删除且结束晚于开始的 apnea、central、mixed、obstructive 和 hypopnea 行；没有合并同一时段在不同评分键或修订表留下的标记。Mild 的人工行来自常规评分表，Severe 的人工行来自库中名为 temporary 的评分表。152 和 245 都不能直接作为整夜 AHI 的分子。T3s 的 `signal-artifact` 行也属于自动键，这些行不能作为人工掉线真值。[逐包评分来源统计](nox_scoring_sources.json) · [成员目录及评分类型](nox_archives.json)

**同步的两个包只能作为一次采集看待。** 厂商的 Concurrent PSG 与 Concurrent SAS 两个包分别提供不同的评分数据库。解出每包各自的鼻压、胸带、腹带、SpO₂ 共四份完整原始通道成员，逐通道 SHA-256 全部相同。设备包数、评分键数均不用于推算独立夜数。脚本按 HTTP Range 读取 ZIP 目录、指定原始成员和 SQLite。仅保存通道名、校验值和汇总计数，不分发病人文件。[复核脚本](inspect_nox.py) · [厂家允许非商业下载及其再分发条件](https://noxmedical.com/legal-disclaimer/)

### 同期核查的其他来源

| 来源 | 对实验的意义 |
|---|---|
| [佐治亚理工与忠南大学鼻贴](../../../partially_compatible/GATECH_NASAL_DEFORMATION_PATCH/README.md) | 新来源，超过 5 小时的健康人鼻导管对照。附录 PDF 和 3 段演示视频，缺少四路与人工事件。 |
| [日本秋田](../../../partially_compatible/PRIMARY278_ITASAKA_AKITA/README.md) | 29 人同夜压力和热敏分开人工评分，期刊列出 0 个电子附件。 |
| [四川达州](../../../partially_compatible/DAZHOU_SLEEP83_1929036/README.md) | 83 人临床队列与既有雅典数据分开；论文未给本地队列原件下载地址。 |
| [韩国 KVSS](../../../partially_compatible/KVSS/README.md) | 936 人、三个中心、专家评分；个体数据需通过 NIA AI Hub 审批。 |

```sh
python inspect_nox.py nox_archives.json
```

Python 需支持 SQLite 数据库反序列化，并安装 requests 和 beautifulsoup4。输入取自厂商公开目录，版本可与本次结果的压缩包大小、逐成员 CRC 和评分数据库 SHA-256 对照。
