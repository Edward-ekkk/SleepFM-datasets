# SHHS 补充记录去重与临床双气流来源

**1,108 条候选对 SHHS 补充库的 541 种四通道表示，整段和首尾各裁 15 分钟两种精确比对均为零匹配。** 541 种表示来自 363 份不同原始文件内容，涉及 364 个文件路径，部分原件保留了多个气流导出。每种范围筛查 599,428 个配对。1,068 条候选仅凭长度即可排除整段相同，另 40 条中整段等长 122 对、裁边等长 49 对，均已核对四路内容。38 条用已绑定的通道哈希，2 条从公开 UCDDB 文件重建比较数组并核验哈希。[逐候选结果](shhs_exact_by_record.jsonl) · [来源统计](shhs_exact_views.json) · [复算代码](compare_shhs_subset.py)

这个子库包括不同气流版本和此前因时长等原因保留作参考的记录。核查使用历史训练波形校验值，限定在同一 32 Hz 表示的整段或固定裁边；SHHS 主库 8,080 份参考的后续回执见[逐条核对结果](../round058/README.md)。任意移位或局部重合以及受试者身份仍需独立证据。严标准目录本轮新增 0 夜。[MESA 与 MrOS 此前的对应比较](../round056/README.md)

| 论文或公开入口 | 可确认的采集和文件 | 本次收录 |
|---|---|---|
| [宾大双气流 70 夜](../../../partially_compatible/PENN_MIDLIFE_PSG70/README.md) | 鼻压、热敏和努力信号至少 5 小时可判读，血氧至少 95%。五中心重复评分同一批文件 | 新来源说明，免申请原件未确认 |
| [斯坦福 101 人](../../../partially_compatible/STANFORD_SAFIRO_101/README.md) | 双气流、胸腹带和指氧。公开附件为 7 张统计表 | 新来源，保存原样附件和来源校验 |
| [科威特 1,026 人](../../../partially_compatible/KUWAIT_SOMNOTOUCH_HSAT/README.md) | 仅明确鼻压、胸带、指氧，资料需申请 | 新来源说明 |
| [SAGIC](../../../partially_compatible/PRIMARY-SAGIC_OSU_MANUAL_RESPIRATORY_SCORING/README.md) 与韩国 KNU Sleepcare Kit 页面 | 前者的三种气流分析源于鼻压、鼻压变换和呼吸带推导，后者的记录编号和拆分与已收录 Apnea-ECG 一致 | 增加来源说明，独立新夜 0 条 |

[公开入口及核对依据](source_checks.json)
