# 第 110 批 | 临床附件与首轮去重进度

[第 111 批](../round111/README.md)增加第 13 至 15 组首轮结果、第 1 组反向核查和 iSLEEPS 采集质量复核。[逐条表](../round111/progress.csv)

**新增 11 项部分符合的来源说明，其中 10 项附有已复核的公开文件。首轮累计核对 832/1,108 条候选，790 条暂未见异常，42 条待复核，276 条尚待核对。严格通过 0/2,000 条。** 本批新增成人事件监督原始记录 0 条，已登记记录修复 0 条。首轮多核对的 64 条均来自已有 MGH 候选。

[逐条进度表](progress.csv) · [状态统计](SUMMARY.json) · [临床附件清单](downloads.json) · [223 项材料索引](../../cloud_archive/downloads/source_links.md) · [下一批](next.json)

## 哪些材料对采集差异有用

- [安特卫普 NOX-T3s 试点](../../../partially_compatible/ANTWERP_NOXFIB_AF_T3S/README.md)记录 30 次首次检查，其中 26 次成功。其余 4 次分别是提前终止、血氧差、鼻气流差、两者都差。设备表明确提供鼻压、两条努力带和血氧。人工判读的是参考 PSG，移动设备端采用自动分析和人工质控。这组数字可说明采集失败的类型，不能确定丢失的时间区间。
- [BedScales](../../../partially_compatible/BEDSCALES_DUAL_AIRFLOW/README.md)、[Siesta](../../../partially_compatible/SIESTA_HOME_BREAST_HYPOXIA/README.md)、[胸阻抗对照](../../../partially_compatible/CRT_APSCAN_DUAL_AIRFLOW/README.md)与 [Somnoscreen Plus](../../../partially_compatible/SOMNOSCREEN_MM_EMGD_2017/README.md)均描述了同夜压力和热敏气流、双带和血氧。未在开放附件中找到整夜通道及人工事件起止。
- [Alice 5 与雷达](../../../partially_compatible/ALICE5_IR_UWB_RADAR_94/README.md)记录暂停和低通气使用不同的传感器判据。94 人只出现在汇总表中。[单纯鼾症](../../../partially_compatible/EMBLA_N7000_CT_SNORING83/README.md)公开了 83 行个体数据，18 个变量均不含逐时波形或事件。两者均未计入监督样本。

| 来源与下载说明 | 当前限制 |
|---|---|
| [安特卫普房颤研究的 NOX-T3s 与实验室 PSG](../../../partially_compatible/ANTWERP_NOXFIB_AF_T3S/README.md) | 四路传感器有明确依据。实际失败原因可作采集质量参考，未取得与事件配对的原始波形。 |
| [膝骨关节炎伴失眠的居家 PSG 与手表](../../../partially_compatible/KNEE_OA_INSOMNIA_HOME_PSG/README.md) | 可参考居家检查失败标准。未见逐通道掉线区间、原始四路及人工呼吸事件配对。 |
| [BedScales 床脚载荷监测与实验室双气流 PSG](../../../partially_compatible/BEDSCALES_DUAL_AIRFLOW/README.md) | 同时具备不同传感器和技师判读的研究设计，未找到免申请的配对整夜文件。 |
| [夜间缺氧与认知研究的 Siesta 居家双气流 PSG](../../../partially_compatible/SIESTA_HOME_BREAST_HYPOXIA/README.md) | 居家双气流和双带已确认，附件不含整夜输入与监督。 |
| [心脏再同步治疗设备的胸阻抗与双气流 PSG 对照](../../../partially_compatible/CRT_APSCAN_DUAL_AIRFLOW/README.md) | 可核对设备与标准 PSG 的测量差异，不能据此还原患者波形和缺损时间。 |
| [韩国 IR-UWB 雷达与 Alice 5 双气流 PSG](../../../partially_compatible/ALICE5_IR_UWB_RADAR_94/README.md) | 包含两种气流在判读中的不同用途，未找到可独立复算的逐夜配对。 |
| [Somnoscreen Plus 下颌运动与膈肌肌电对照](../../../partially_compatible/SOMNOSCREEN_MM_EMGD_2017/README.md) | 可用于呼吸努力测量方法比较，未找到整夜四通道与逐事件评分文件。 |
| [帕金森病研究的 RemLogic 视频 PSG 与影像分析](../../../partially_compatible/REMLOGIC_PARKINSON_VIDEO_PSG/README.md) | 临床监测与分析附表可查，无法从附件获得原始通道和事件起止。 |
| [单纯鼾症的 Embla N7000 与鼻腔、咽腔测量表](../../../partially_compatible/EMBLA_N7000_CT_SNORING83/README.md) | 公开个体测量表可用于解剖特征分析，不能生成逐窗呼吸事件标签。 |
| [从 CPAP 处方到随访的 Nox T3s 呼吸监测](../../../partially_compatible/NOX_T3S_CPAP_LONGITUDINAL/README.md) | 提供了人工复核与随访流程，未确认实测气流文件或可下载的事件起止。 |
| [低成本应变式胸带的呼吸努力和睡姿测量](../../../partially_compatible/STRAIN_GAUGE_CHEST_BELT_2026/README.md) | 低成本应变式胸带与体位检测方法，未见可取的四路整夜信号及事件评分。 |

## 检索和文件验证

[检索清单](search.json)保留有效查询、返回页数和摘要。DataCite 的 8 项查询共 1,628 条返回，Zenodo 的 10 项查询共 1,788 条，OpenAIRE 的 15 项查询共 3,185 条。合计 153 页，6,601 条含重叠的返回记录，按检索标识归并到 5,162 个键。含论文、试验登记、镜像和软件，同一队列仍可对应多个键。只有候选材料再做发布方比对。Zenodo 调整为每页 20 条，OpenAIRE 使用 Graph v2，未将失败请求计入零命中。

另查 Europe PMC 的 6 组全文检索，249 次命中中有 219 个同时有 DOI 的不同 PMC 编号。过滤已查论文、既有来源和明显不适用标题后选择 100 项，99 项的全文与 DOI 相符。剩余 1 项题名为生殖科学期刊社论，编号与全文未对上，没有用作数据证据。

根据[论文方法和说明](clinical.json)选择 10 项研究，取回 20 份官方附件，合计 18,794,063 字节。按外层文件计含 7 份 XLSX、6 份 DOCX、4 份 PDF 和 3 份 ZIP。第二次从原地址下载，长度、完整 SHA-256 和文件结构均相符。使用 [check_materials.py](check_materials.py) 与 openpyxl 可复核，默认仅在内存读取。[结构结果](checked.json)只保留字段与维度。论文方法说明及设备图另行阅读，脚本不判定人工评分来源。

## 防止将示例误当新记录

[软件和作者发布核验](bundles.json)与上表的 20 份附件分开。由 [read_examples.py](read_examples.py) 校验指定版本的 ZIP、EDF 长度和通道表。mrpheus 的两个节选按发布方文件名与原库归并，未把它们视作新的队列，也未声称已经与原整夜逐样点比对。

| 发布 | 可见内容 | 处理 |
|---|---|---|
| [mrpheus](https://zenodo.org/records/25017674) | CAP 40 分钟，胸、腹、血氧齐，未见独立气流 | [沿用 CAP](../../../partially_compatible/CAP/README.md) |
| [同一软件包](https://zenodo.org/records/25017674) | UCDDB 90 分钟，Flow、ribcage、abdo、SpO2 均为 8 Hz | [沿用 UCDDB](../../../partially_compatible/UCDDB/README.md)，时长也不足 |
| [Onera 分析程序](https://github.com/alexandru-lupu-sci/Onera) | 2 小时合成示例，单路 Resp | 仅测试读取，不等同于临床设备研究 |
| [PUMA](https://zenodo.org/records/3843654)、[STAR](https://zenodo.org/records/7056195)、[O2Ring](https://zenodo.org/records/21439509) | 检查的软件包无所需配对整夜文件 | 不计入 |
| [AnySleep](https://zenodo.org/records/23764135) | 仅确认归档前 65,536 字节 | 未核完整包，不推断整包内容 |

## 旧候选去重

第 12 组有 64 条查询，每条核对 1,630 份参考结果，共 104,320 个有向比较，64 条同键对照均命中。61 条在已查范围内没有异常。3 条仅有参考侧信号不足，未增加不同键告警。3 对都是 PSG-IPA 的非呼吸评分任务，SN1 一对、SN4 两对，按对内去重后有 2,531 个不可比时移。未据此认定待查记录重复或自身失效。

| 来源 | 候选 | 首轮已核 | 暂未异常 | 仅缺可比信号 | 仅告警 | 两者都有 | 未核 |
|---|---:|---:|---:|---:|---:|---:|---:|
| APSAA | 31 | 31 | 30 | 1 | 0 | 0 | 0 |
| OSASUD | 24 | 24 | 23 | 1 | 0 | 0 | 0 |
| MGH | 978 | 777 | 737 | 37 | 2 | 1 | 201 |
| 雅典 PSG-Audio | 19 | 0 | 0 | 0 | 0 | 0 | 19 |
| UCDDB | 25 | 0 | 0 | 0 | 0 | 0 | 25 |
| iSLEEPS | 31 | 0 | 0 | 0 | 0 | 0 | 31 |
| 合计 | 1,108 | 832 | 790 | 39 | 2 | 1 | 276 |

40 条涉及不可比时移，3 条触发告警，1 条重合。累计 49 对参考比较有 44,755 个不可比时移，5 对不同键告警仍需复核。第 11 组两次独立核验的排序摘要、峰值计数及备用时移计数均一致。逐条结果只合并第 0、3 组已完成的反向补查，其他组未完成的字段保持空白。完整训练集和外部源去重仍在进行。

[第 12 组回执](checks.json) · [第 11 组队列回执](repeat11.json) · [第 11 组先期回执](../round109/checks.json) · [逐条表复算](progress.py) · [上一批](../round109/README.md)
