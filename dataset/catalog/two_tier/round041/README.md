# 可下载的热敏与视频呼吸示例，以及日本研究数据登记核查

**Hypnodyne 的三个原包已匿名下载并核验，共 57,929,207 字节。** 其中一个包提供左右鼻孔热敏和同段视频呼吸，另一个包含近十小时视频呼吸信号，作者说明人在部分时段离开或改变体位。第三个包单独提供热敏和光学血氧相关文件。已随来源提供校验清单与读取代码。发布资料没有给出人工呼吸事件或逐段干扰时点，三个包的人员重叠也未证实。[独立来源 README](../../../partially_compatible/HYPNODYNE_NASAL_VIDEO_RESPIRATION/README.md)

| 查到的来源 | 文件或说明提供了什么 | 分类与计数 |
|---|---|---|
| [Hypnodyne 原件](../../../partially_compatible/HYPNODYNE_NASAL_VIDEO_RESPIRATION/ORIGINALS_SOURCE_DOWNLOAD.json) | 两小时示例的热敏和视频 EDF 表头均为 6,495 秒；长视频呼吸为 35,685 秒。七个 EDF 均以 256 Hz 导出。 | 新增部分符合。验证代码保留原始有符号计数和尾部未满一秒的真实样本。[读取回执](reader_verification.json) |
| [RIKEN 日本健康青年研究](../../../partially_compatible/RIKEN_SLEEP_CSF_RESPIRATION/README.md) | 设备方法列出 100 Hz 指端 PPG 与呼吸带；作者将原始数据指向 RIKEN。 | 新增部分符合。缺公开的临床呼吸事件与四路配置证据；未确认原包可匿名取得。 |
| [Nox 厂商演示](../../../partially_compatible/PRIMARY278_NOX_RESOURCE_DEMO/README.md) | 技师手工评分适用于同夜 SAS 与常规 PSG 这对演示。另一个 T3s 原包的 ZIP 目录明确列有压力和热敏、胸腹及血氧。 | 更新既有卡。两个同步包算同一示例；T3s 的人工标注归属仍待证实。[评分说明](https://noxmedical.com/wp-content/uploads/2023/08/Nox-SAS-Comparison-Notes.docx.pdf) · [原包目录核查](nox_directories.json) |
| 日本睡眠学会、帝京大学与 NCNP | 学会给出教学图谱、波形格式文档与查看器；帝京大学 85 人研究已有来源卡；NCNP 数据银行面向协作项目。 | 仅有教学图或论文入口的条目不计入原始夜。学会查看器附件的包体未核实。[学会下载页](https://www.jssr.jp/download.php) · [帝京条目](../../../partially_compatible/PRIMARY284_SUZUKI_ORAL_FLOW_85/README.md) · [NCNP 访问条件](../../../partially_compatible/PRIMARY255_NCNP_PSG_DATABANK_B2021_128/README.md) |

JaLC 对一个已知 J-STAGE Data DOI 通过了对象与题名阳性对照。按研究数据类型检索，英文 sleep 返回 8 个 DOI，其中 RIKEN 的睡眠与呼吸记录值得追查。Japan Search 的特定日文组合还返回了交通安全白皮书。这里按字段检索范围报告，不能据此排除整个日本库。[查询式、覆盖范围与 DOI](japan_search.json)

本批新增部分符合来源 2 个，其中 1 个已核原包并配有读取器。新增严格准入原始夜 0，旧波形修复 0，新增 Release 附件 0。[长期工作清单](../WORKLIST.md)
