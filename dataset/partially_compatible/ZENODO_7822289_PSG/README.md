# 土耳其睡眠呼吸研究的两组 PSG 与 ProFusion XML

## [第 118 批核对](../../catalog/two_tier/round118/README.md)

[论文第 2.2 节](https://dergipark.org.tr/tr/download/article-file/5483503#page=4)明确由认证技师用 ProFusion 评分。[早期稿](https://www.researchsquare.com/article/rs-2589738/v1)给出 Zenodo 线索。论文描述 32 人，原包有 33 对 EDF/XML，重度 OSA 目录有 5 份，缺少从中识别论文 4 人的独立证据。论文称全通道 256 Hz，实际导出文件有两种采样率组合，按通道头读取。33 份的血氧低点在 5 个测试偏移中均以不移动时吻合最多。XML 记录 4,686 个事件，31 份指向首选气流，其余 2 份共 37 个事件指向另一气流。17 份达到输入数量与覆盖要求，暂不能确定逐份事件标注、时钟和个体独立性。[核查分项](../../catalog/two_tier/round118/clinical.json) 本批未新增严格准入记录。

## [第 107 批复核](../../catalog/two_tier/round107/README.md)

33 份记录对 12 个来源的 1,630 份参考共 53,790 对，其中 30,760 对至少有一次时移具备两路可比信号。最高单路绝对相关 0.8712，未触发复核。仍需核实论文所述 32 人与文件的对应关系、人工事件和时间起点。本次未新增严格准入记录。

## 原件下载

[CSA 压缩包，3.44 GB](<https://zenodo.org/api/records/7822289/files/CSA%20patients%20edf%20data.rar/content>) · [OSA 压缩包，3.55 GB](<https://zenodo.org/api/records/7822289/files/OSA%20patients%20edf%20data.rar/content>) · [发布页与 CC BY 4.0 许可](<https://zenodo.org/records/7822289>)

文件由发布者原址提供。两份 RAR 共 6,987,573,524 字节。[原始大小、发布方 MD5 与本次读取区段的 SHA-256](<../../catalog/two_tier/round100/ranges.json>)。两份原包的发布方 MD5 均通过。[整包大小与 SHA-256](../../catalog/two_tier/round103/verification.json)。EDF 头部含个体字段，读取程序不会导出文件名、身份字段、绝对起始时间或原始波形。

## 为什么值得继续核对

该条目按期刊文章登记，摘要只强调 EEG 与 ECG。程序按 RAR 实际目录逐项核对，发现 33 份 EDF 和 33 份同目录的 XML。其中 32 个信号文件没有扩展名。根据 EDF 文件头、每路采样率和压缩前长度确认格式。每对只计一个待核记录，另一路气流只用于条件对照。

| 文件配置 | 气流 | 胸带和腹带 | 血氧 | 可判定的范围 |
|---|---|---|---|---|
| 30 对 | Nasal Pressure 与 Airflow 均为 32 Hz | 各 32 Hz | 16 Hz | Airflow 没有传感器说明，不能直接认定为热敏 |
| 3 对 | NASAL KANUL 64 Hz，Termistor 或 Thermistor 256 Hz | 各 128 Hz | 1 Hz | 已对照同夜窗口，两个输入版本合计仍只算一条候选 |

第二种配置的部分导联物理量程为递减顺序，读取器保留标定方向。Pressure 和 CPAP Flow 均未作为鼻导管替代。模型输入顺序固定为气流、血氧、胸带、腹带。同一时刻只使用一路气流。

## 时间与标注

XML 中 4,686 个暂停或低通气区间包括 3,178 次低通气、1,039 次阻塞性暂停、262 次中枢性暂停和 207 次混合性暂停。另有 145 行血氧伪差。只读取实际 ScoredEvent，排除了设置表、RERA、觉醒及血氧下降。全部 XML 分期按每段 30 秒展开后比 EDF 多 29 秒。两条呼吸事件结束晚于 EDF 末尾，均位于原有末段裁边之外。未把分期尾差当作时钟偏移，也未增加或外推信号。

试读假设第一采样点和 XML 事件以同一零点计起，且评分覆盖完整记录。仅用于测试读取和窗口几何。还需独立证据核实该假设，不能直接用于整夜 AHI。[全部配对与采样率](<../../catalog/two_tier/round100/paired.json>) · [5 对试读](<../../catalog/two_tier/round100/pilot.json>)

## 整包读取与同夜对照

[第 103 批完整核验](../../catalog/two_tier/round103/README.md)已读完两份原包。主气流下，75,219 个候选窗口有 56,132 个通过信号检查，17/33 条的窗口覆盖率达到 80%。其中 223 个通过信号检查的窗口与血氧伪差区间重叠，已单列。按原时间轴试算的 6,443 个阳性窗口仅供核对读取。逐条的时长、窗口数、标签与时钟证据在[完整清单](../../catalog/two_tier/round103/complete.json)中。

同夜两种气流均有明确名称的 3 条共用 7,558 个窗口起点。C15 如果分别按各自的有效时段归一化，胸腹带数值也会改变。用两种气流共同有效的时段核算后，血氧与两路努力带逐点相同。[原处理对照](../../catalog/two_tier/round103/paired_views.json) · [共同时段对照](../../catalog/two_tier/round103/shared_mask.json)。此检查没有改变训练输入或计算模型准确率。

4,573 段有条件同时比较 5 个偏移量的血氧下降中，原时间最低值与 XML 相同的有 4,469 段。提前或延后 29 秒只有 1,083 和 2,211 段相同。保留原点。这个结果支持血氧与 XML 的时间对应关系，尚不能证明暂停和低通气全部经过人工评分。

## 身份与发表版本

CSA 包有 16 对，四个子组各 4 对。OSA 包有 17 对，四个子组为 4、4、4、5 对。33 份 XML 的哈希及 33 段信号起始样本的哈希分别互异，这只排除了这些内容逐字节相同。没有据此认定 33 人或擅自删除其中一份。

[四位作者的原始预印本](https://www.researchsquare.com/article/rs-2589738/v1)在数据可用性声明中直接指向本发布。第 2.1 节列明安卡拉 Dışkapı 医院的 32 名男性、口鼻热敏、胸腹带和血氧，256 Hz 指心电与脑电。论文说明认证技术员判读脑电。文中两组各 16 人，分别按严重度分为四档，每档 4 人。实际 OSA 重度组有 5 对文件。[用 XML 分期和事件复核](../../catalog/two_tier/round101/groups.json)，这五对均符合重度分组，尚无理由删除任何一对。研究级引用不能确定逐份文件的入组身份。

[另一篇两位作者的相关论文](https://doi.org/10.29109/gujsc.1837129)报告在安卡拉使用 Compumedics E-Series 和 ProFusion 3，临床人工评分，CSA 与 OSA 各 16 人。作者和方法有交集，论文与登记未明确给出这批文件的逐人对应。未将论文的年龄、气流传感器和人工标签归属直接套入所有文件。[版本关系](<../../catalog/two_tier/round100/publication.json>)

## 复核方式

[轻量核查程序](<../../catalog/two_tier/round100/inspect_psg.py>)读取 39 个已核对的区段，合计 34,950,469 字节，包含全部 XML、目录和各 EDF 文件头及少量开头样本。[四路试读程序](<../../catalog/two_tier/round100/read_psg.py>)读取原始 RAR 并核对发布方 MD5，按 32 Hz 的原模型流程构造窗口。旧解码器在 O17 上出现兼容问题。复现全部 33 对请用[完整解码器](../../catalog/two_tier/round103/read_archives.py)和[新版运行说明](../../catalog/two_tier/round103/README.md)。

## 实验用途

**部分符合。** 33 对波形与评分文件，作者摘要为 32 人。身份、评分来源、精确时钟和训练集去重仍待核实。 本次新增严格准入 0 夜。

[发布方说明](<https://zenodo.org/records/7822289>) · [核查证据与开放范围](<../../catalog/two_tier/round100/paired.json>) · [本批汇总](../../catalog/two_tier/round100/README.md) · [返回来源目录](../README.md)

[第 104 批复核](../../catalog/two_tier/round104/README.md) 与公开参考的 53,790 对整段长度中只有 O10 一对等长，鼻导管和热敏两种配置下均无相同波形。尚未排除移位、裁剪或跨库同人。

## [第 106 批复核](../../catalog/two_tier/round106/README.md)

主气流 19,087 个未通过窗口中有 16,705 个仅因胸带或腹带失效。9 条记录出现总计 2,763 秒的气流与努力带同时平直、血氧为零现象。组内 528 对未发现高相关匹配，部分时移缺少两路有效信号。跨库复查仍在进行。[每条记录的窗口和中断](<../../catalog/two_tier/round106/signal_gaps.json>)
