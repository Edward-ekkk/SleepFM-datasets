# 新潟大学医院 OSA 诊断、鼻阻力及 CPAP 随访

## 原件下载

[S2 临床研究原表 pone.0283070.s002.xlsx](<https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0283070.s002>)

260人诊断 AHI、鼻阻力及 CPAP 随访指标。鼻阻力为独立检查结果；公开文件缺夜间连续气流和逐次事件。

[发布方说明](<https://doi.org/10.1371/journal.pone.0283070>) · [项目文件清单或核查记录](<ORIGINALS_SOURCE_DOWNLOAD.json>)

**部分符合。** 260 人公开匿名临床表含诊断 AHI 和鼻阻力，缺整夜波形与逐次事件。

新潟大学医齿学综合医院回顾性纳入 260 名接受 CPAP 的成人，入组门槛为诊断 AHI ≥20。住院 PSG 使用 Somnostar 或 PSG-1100，论文记载口鼻气流、胸腹运动和血氧，未明确气流由鼻压与热敏分别导出。鼻阻力由另一台 HI-801 在卧位、100 Pa 下测量；表中记录的是吸气与呼气的阻力值。[论文方法](https://doi.org/10.1371/journal.pone.0283070)

作者的匿名原表含 260 个不同 ID，260 人有诊断 AHI，257 人有觉醒指数，258 人有血氧低于 90% 的睡眠占比。按表头，治疗 1 个月、3 个月、入组随访时可读的设备 eAHI 分别为 256、255、256 人。设备治疗期间的残余事件与治疗前的诊断 PSG 来自不同条件。鼻阻力为临床测量值，不能作为夜间鼻压波形输入。研究排除的 53 例测量质量问题属于鼻阻力测量，无法据此定位 PSG 掉线。

可用于描述特定临床人群的 AHI 分布或随访缺值。作者附件无逐次事件、连续四通道或整夜时钟。安装 openpyxl 后运行 `python read_patients.py`；读取器用“分组表头、字段名”元组区分访视，保留空值。[作者原表](data/pone.0283070.s002.xlsx) · [读取器](read_patients.py) · [原版链接、许可与校验](ORIGINALS_SOURCE_DOWNLOAD.json)

可计入严格目标的新增原始夜为 0。公开材料无法用于与完整训练集的波形去重。[来源档案](metadata.json)
