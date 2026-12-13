# ASPEN 可读波形、重复命名与呼吸传感器检索

澳大利亚 ASPEN 的 Figshare v1 已归档全部 23 个原始路径。7 个记录编号中有 6 对有效的可穿戴信号与头文件，共 59.80 小时。研究保留了真实佩戴干扰，未标出各段的起止时间。该公开版本缺鼻部气流、SpO₂ 及临床 PSG 呼吸事件。[逐记录明细、下载与读取器](../../../partially_compatible/ASPEN_7/README.md)

- 005 与 007 的 DAT 有相同的 SHA-256。该波形在 007 头下，帧数、七列首样本和七列校验和全匹配；在 005 头下，帧数和七列检查均不匹配。005 不能补作一条独立记录。[整件配对核验](pair_audit.json)
- 在此前 9 个原始路径的基础上，本次补充 5 个波形和 9 个作者说明文件，合计 243,624,464 字节。全部 23 个公开下载地址通过匿名整件 SHA-256 复核。作者文件名和字节均保留，23 个路径对应 22 份不同内容。[GitHub Release](https://github.com/Edward-ekkk/SleepFM-datasets/releases/tag/aspen-wearable-figshare-v1) · [逐件回执](public_readback.json)
- 在 DataCite 中分别检索气道闭合压、热敏气流、咽压、睡眠内镜、胸腹努力带、呼吸电感描记以及多语种鼻流词。7 个检索式共返回 40 次命中，按 DOI 去重为 35 条。概念 DOI、版本、统计附件和既有队列另行区分。高相关命中包括已有 APSAA、PSG 雷达、儿童数据和术后夜间指标研究。[全部检索式与 DOI](datacite_search.json)

两项新索引的来源分别公开了[睡眠呼吸暂停患者的吞咽压力表](../../../partially_compatible/OSA_SWALLOW_PRESSURE_TABLES_20014363/README.md)和[呼吸肌训练综述附件](../../../partially_compatible/SCI_RESP_MUSCLE_REVIEW_33071105/README.md)。两者均未提供满足条件的原始夜。严格新增 0 条，旧候选修复至准入 0 条。
