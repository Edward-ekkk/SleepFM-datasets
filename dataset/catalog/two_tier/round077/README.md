# 同夜双气流研究实际开放了什么

**卡利亚里和 Belun 两项研究都在同夜采集了鼻压、热敏、胸腹带和血氧，并做了人工呼吸事件评分。** 作者公开的材料可以分析人群严重度或设备差异，缺少用同一冻结模型重新推理所需的波形和逐事件起止。新增 4 个部分符合来源、5 份期刊原件，严格新增 0 夜。

| 来源 | 已取得的证据 |
|---|---|
| [卡利亚里卒中住院队列的同夜鼻压与口部热敏](../../../partially_compatible/CAGLIARI_STROKE_HSAT/README.md) | 同夜有两种气流和人工事件，公开附件只有患者级变量。 |
| [Belun 戒指与实验室 PSG 的同夜 AHI 和睡眠时长](../../../partially_compatible/BELUN_RING_PSG_PAIRED/README.md) | 同夜有戒指及双气流 PSG，公开表提供 AHI 和睡眠时长。 |
| [巴利亚多利德院内与居家血氧的 COPD 对照](../../../partially_compatible/VALLADOLID_PORTABLE_OXIMETRY_COPD/README.md) | 有两份按人配对的设备汇总，缺少气流波形与事件时间。 |
| [住院便携监测与出院后 PSG 的 AHI 配对](../../../partially_compatible/INPATIENT_PORTABLE_PSG_FOLLOWUP/README.md) | 有住院和出院后两次检查的配对结果，两次采集日期不同。 |

卡利亚里的 116 位患者均有 AHI，按 5/15/30 划分共有 34、40、19、23 人。Belun 原件中有 78 行同时给出戒指和 PSG 的 AHI、总睡眠时间。另两项研究分别公开了院内与居家血氧的 110 位非 COPD 和 68 位 COPD 患者汇总，以及住院便携监测和出院后 PSG 的 71 对 AHI。这些数值描述研究资料。 [复算结果](clinical_counts.json) · [读取原表](read_clinical_tables.py)

**180 条检索命中已核对为 179 个 PMCID 加 1 篇已发表研究的预印本。** 对其中 178 篇从 PMC 开放对象库读取正文和附件目录，其余 1 篇儿童研究通过 PLOS 原站核对，4 个附件均是摘要翻译。PMC 目录共列出 264 份非图片附件；16 个 ZIP 中，13 个取得完整文件并计算 SHA-256，3 个核对包内目录。另对 19 篇的 25 个表格、统计文件或可能含信号的附件取得完整原件并校验摘要。表格查看工作表结构，MAT 查看变量，其他统计格式在清单标明已读范围。文件后缀和正文关键词只用于初筛。 [检索身份与预印本](search_identity.json) · [机构仓储链接](repository_links.jsonl) · [附件目录](attachments.jsonl) · [文件结构](file_schemas.json)

唯一含 MAT 的公开 ZIP 来自 McGill 婴儿评分工具，其中两份五列预处理示例确有胸腹带、PPG 和 SpO₂。未发现气流列。ABED 的另一官方入口则给出了已归档的同一个 ZIP，11 张科学数据表的散列和历史记录相符。Surrey 论文描述的实际掉线为设备无线链路问题；DREAMT 记载的部分缺段为睡眠分期标签。四项均已回填原来源页。 [McGill](../../../partially_compatible/DRYAD_72DK5/README.md) · [ABED](../../../partially_compatible/SOURCE_RuudeResearch_ABED/README.md) · [Surrey](../../../partially_compatible/PRIMARY278_SURREY_SOMNOFY/README.md) · [DREAMT](../../../partially_compatible/DREAMT_2_2/README.md)
