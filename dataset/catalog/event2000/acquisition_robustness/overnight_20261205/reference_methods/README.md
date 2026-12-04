# 人工呼吸事件评分所见的气流信号

印度 iSLEEPS 和雅典 PSG-Audio 的作者均明确写明，人工判读呼吸事件时同时观察 PSG 各导联。两项研究均采集鼻压和热敏气流。两地公开的标准人工呼吸事件表都只提供同一套参考，未给每个事件记录判读时主要依据哪一路气流。与选用热敏或鼻压作为模型输入的同夜对照结合，可评估更换输入后模型与同一临床参考的一致性。单传感器独立人工重评是另一个实验证据层次。

| 来源 | 评分流程证据 | 原始发布文件核对 | 实验解释 |
| --- | --- | --- | --- |
| iSLEEPS，印度班加罗尔 NIMHANS | SOMNOscreen plus 同步记录鼻压、热敏、胸腹努力和血氧。作者明确人工评分时同时观察各 PSG 通道，研究人员使用 Polyman 依照 2017 AASM 规则，神经科睡眠医师监督。 | 逐个核对 100 份原始记录工作簿。每份只有一张 Flow Events。98 份事件表有起止时间、值、事件名称、睡眠期；1 份没有睡眠期一列，1 份有五列表头、无事件行。均无判断依据传感器列。 | 可比较同一完整人工参考下的两种输入。对每个呼吸暂停或低通气指定一个“当时实际采用的传感器”缺少来源依据。 |
| PSG-Audio，希腊雅典 | 人工看全套 PSG，明确涉及热敏与压力两条气流且诊断时不用音频。认证技师先评，临床医生终审增补。 | 在项目服务器已注册的 275 条 V3 记录上，逐个验证原始 APNEA_RML 的 SHA-256 后检查 XML。68,626 个呼吸族事件均有时长、家族、起始及类型；其中 1,430 个还含 Machine 属性。下级字段为心率、血氧或 HasSigh，没有逐事件气流传感器选择。 | 已发表人工标签整合两位人员的临床工作流程。另发布的 clean RML 为对人工标签的自动规则复核；其中气流幅度规则会参考两路，低振幅噪声有特殊处理。模型实验使用原始人工 RML，单独处理机器标记/不可评分范围。 |
| Itasaka 等，日本，29 人、2010 年 | 同时采集口鼻热电偶和口鼻压力。原摘要明确做了仅热电偶、仅压力、二者联合三种人工判读。摘要没有给出读者间独立性或盲法细节。 | J-STAGE 页面给出论文 PDF 入口。未找到可下载的原始波形或三份逐事件表。Crossref 对应条目没有注册关联，DataCite 按论文 DOI 的关联关系与精确题名两种数据集查询均为 0。 | 保留为实验设计文献。当前符合无需申请下载且可实际验证的新增原始记录为 0。 |

印度和雅典所列内容来自作者的方法和技术验证章节，辅以本次对公开源文件结构的核查。雅典论文描述最初收集的受试者，275 是服务器上本次检查的 V3 原始 RML 文件数量。其中 5 条夜记录的全部 1,422 个呼吸事件都标记为 Machine=true，人工呼吸评分覆盖未能确认，故仅保留作信号推理；此次双传感器事件实验的公开冻结名单为 270 夜。275 不能当作新增受试者或性能评估分母。纸面列出的通道频率与具体 EDF 的存储率，在建模时须分别核对。公开工作簿或 RML 缺少逐事件传感器字段，只能确认文件未提供这一信息。

来源与原文

- iSLEEPS 原论文见“Overnight polysomnography”“Medical data annotation process and Data anonymization”和技术验证部分，附表列出 Pressure Flow、Flow Th 及胸腹努力导联。[Scientific Data](https://doi.org/10.1038/s41597-026-06747-w) · [作者列出的数据仓库](https://india-data.org/dataset-details/0b801dfa-4e42-4ec6-9c56-c6892b907ed2)
- PSG-Audio 原论文说明判读流程、专家职责、气流传感器，以及“clean”文件由算法筛选。ScienceDB 提供原始发布版本。[Scientific Data](https://doi.org/10.1038/s41597-021-00977-w) · [ScienceDB](https://doi.org/10.11922/sciencedb.00345)
- 日本论文由秋田大学、滋贺医科大学与京都临床作者发表。对 J-STAGE 补充链接、Crossref 和 DataCite 的查询，均限于公开注册信息；采用其他名称的独立存档仍有可能。[J-STAGE 原始摘要](https://www.jstage.jst.go.jp/article/jibirinsuppl/129/0/129_0_60/_article/-char/en) · [Crossref 条目](https://api.crossref.org/works/10.5631/jibirinsuppl.129.60)

公开复核文件

- [iSLEEPS 原始事件表字段计数](isleeps_fields.json) 和 [PSG-Audio V3 原始事件 XML 字段计数](athens_fields.json) 仅含汇总信息。核查程序按记录筛选技术列名并核验雅典 RML 原始摘要。[核查程序](check_export_fields.py)
- [Itasaka 等研究公开存档查询回执](itasaka_access.json) 含请求 URL、HTTP 状态与查询结果。随注册库更新可重复运行。[出版与注册库复查程序](check_article_links.py)
