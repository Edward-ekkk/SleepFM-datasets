# 数据集可用性逐源排查（2026-12-07）

**12个来源已有当前四通道TimeBase适配与实际推理；其中7个具备成人原生人工事件对照实验。正式训练终审仍为0，不能把这些概念合并。**

本次核对原66个“已有原件/适配材料”条目，并发现另有一个已公开的呼吸相位派生来源不在该标签中，合计审查67个材料来源。不是67个独立临床队列，也不是67个都能直接输入模型。公开原件/附件目录56个，其中55个属于原66条，另一个是派生来源；修正此前“其中56个”的不准确说法。

| 用途分组 | 来源数 | 能否直接用于当前模型 |
|---|---:|---|
| 成人四通道、已有人工事件对照实验 | 7 | 仅已核子集与既有实验协议；不代表全体独立外测或训练终审 |
| 已有四通道推理，但标签/时钟/人群需单列 | 5 | 推理、限定参考或特定人群；不能一概作为成人事件监督 |
| 原生四通道存在，尚未适配当前模型 | 2 | 当前不直接使用，缺事件参考 |
| 其他模态或监护时序 | 48 | 辅助研究或读取诊断；部分时钟/标签仍HOLD，不宣称48个统一通过实验验收 |
| 参数表/汇总表/呼吸相位派生材料 | 4 | 不算原始呼吸波形数据集 |
| 采集身份不足的工具箱示例 | 1 | 仅格式/方法示例，不计人体队列 |

历史读取索引逐文件重计为1,613条四通道记录，事件索引1,475条（含19条新生儿），历史训练质量候选1,108条；这些都是既有清单口径，不是本次新增或完整训练集去重后的独立样本数。门禁HOLD保持不变。全库波形/人员独立性仍未终审，来源内部已有实验不能自动称为无泄漏外部验证。

正式训练终审暂为0的主要原因：此前去重预筛在平移副本对照中出现漏检，修正后的全范围比对尚未完成，须覆盖完整SHHS及5,542条MESA/MrOS参考等范围。这不等于发现全部数据重复，也不等于此前的限定条件实验没有完成。

本次重新计算本地已展开公开文件的完整SHA256，并核对未展开LFS指针的对象身份。没有重新下载全部数据、逐点重跑全部质控或运行新模型。原生解码及模型结论绑定既有证据的精确哈希；个别记录可用不代表整个来源全部可用。

本地完整文件体核验通过：公开目录2,756个文件条目、私有缓存140个文件条目；另3,998个公开目录条目仅有正确的LFS指针，当前工作副本未展开。这些数字不能解释为全部波形都已在当前机器读取。公开清单6,754条对应6,670个不同文件哈希，多出的84条包含重复许可证和配套标签等，不能换算成84条重复原始记录。

[机器清单](DATASET_USABILITY.json) · [证据绑定](EVIDENCE_BINDINGS.json) · [公开目录本地文件体](PAYLOAD_LOCAL_INTEGRITY.json) · [私有缓存文件体](PRIVATE_LOCAL_INTEGRITY.json) · [当前训练门禁](../../../experiment_ready/training_ready_v2/admission.json)

## 当前模型相关来源

| 来源 | 历史四通道记录 | 历史事件记录 | 明确用途及限制 |
|---|---:|---:|---|
| [APSAA](../../../partially_compatible/APSAA/README.md) | 32 | 32 | 同夜鼻压/热敏窗口事件比较；无逐夜人工TST或临床AHI，记录时长指数不能称临床AHI。 |
| [OSASUD](../../../partially_compatible/OSASUD/README.md) | 30 | 30 | 30条已做四通道事件窗口及血氧缺测暴露分析；夜级发布参考按记录时长，不等同睡眠AHI。 |
| [PHYSIONET_2018](../../../partially_compatible/PHYSIONET_2018/README.md) | 993 | 993 | MGH窗口及夜级误差分析；AIRFLOW类型、治疗段、睡眠参考和源内结果需分开，完整训练去重未覆盖全体。 |
| [PSG_AUDIO](../../../partially_compatible/PSG_AUDIO/README.md) | 283 | 278 | 诊断段鼻压/热敏比较、覆盖与AHI误差分析；低覆盖和质控敏感性版本分开，不能推广全夜。 |
| [PSG_IPA](../../../partially_compatible/PSG_IPA/README.md) | 20 | 10 | 20条信号推理；10条有呼吸参考，其中5条多评分者呼吸任务完成专项训练去重，另外5条临床参考单列。 |
| [UCDDB](../../../partially_compatible/UCDDB/README.md) | 25 | 25 | 25条已做事件窗口评估；可对照发布AHI，人工分期起点未核准，不能宣称手工TST复算已通过。 |
| [isleeps_combined](../../../partially_compatible/isleeps_combined/README.md) | 88 | 88 | 卒中成人双气流事件比较；88条有双路输出，83条可按ID匹配官方AHI，镜像与SN28/SN15不新增夜。 |
| [APNEA_ECG](../../../partially_compatible/APNEA_ECG/README.md) | 8 | 0 | 70条来源中只有8条呼吸伴随记录适配四通道；可推理及发布AHI对照，分钟标签不支持精确10秒窗口监督。 |
| [RICHSLEEP](../../../partially_compatible/RICHSLEEP/README.md) | 24 | 0 | 24条四通道推理与信号诊断；无可靠呼吸事件或AHI真值，健康招募不能替代正常标签。 |
| [neonatal_robin](../../../partially_compatible/neonatal_robin/README.md) | 19 | 19 | 19条新生儿四通道推理和历史事件适配；使用作者协议时钟，人群与短事件规则不得混入成人实验，无整夜AHI参考。 |
| [pediatric_psg9](../../../partially_compatible/pediatric_psg9/README.md) | 9 | 0 | 9条儿童四通道推理；事件/分期到EDF时钟未证明，8条固定数值区间分析不能称儿童临床严重程度准确率。 |
| [respiration_insomnia](../../../partially_compatible/respiration_insomnia/README.md) | 82 | 0 | 82条热敏推理、81条鼻压有输出；聚合及条件性对齐分析可复查，精确事件到MAT时钟未最终成立。 |

## 全部材料来源的逐项结论

以下每行均绑定来源内USABILITY.json及审计报告；数量单位按各源说明，不按文件或窗口凑样本。

| 来源 | 分组 | 实际可做与缺项 |
|---|---|---|
| [APSAA](../../../partially_compatible/APSAA/README.md) | 成人四通道及人工事件对照：已有限定条件模型实验 | 同夜鼻压/热敏窗口事件比较；无逐夜人工TST或临床AHI，记录时长指数不能称临床AHI。 |
| [OSASUD](../../../partially_compatible/OSASUD/README.md) | 成人四通道及人工事件对照：已有限定条件模型实验 | 30条已做四通道事件窗口及血氧缺测暴露分析；夜级发布参考按记录时长，不等同睡眠AHI。 |
| [PHYSIONET_2018](../../../partially_compatible/PHYSIONET_2018/README.md) | 成人四通道及人工事件对照：已有限定条件模型实验 | MGH窗口及夜级误差分析；AIRFLOW类型、治疗段、睡眠参考和源内结果需分开，完整训练去重未覆盖全体。 |
| [PSG_AUDIO](../../../partially_compatible/PSG_AUDIO/README.md) | 成人四通道及人工事件对照：已有限定条件模型实验 | 诊断段鼻压/热敏比较、覆盖与AHI误差分析；低覆盖和质控敏感性版本分开，不能推广全夜。 |
| [PSG_IPA](../../../partially_compatible/PSG_IPA/README.md) | 成人四通道及人工事件对照：已有限定条件模型实验 | 20条信号推理；10条有呼吸参考，其中5条多评分者呼吸任务完成专项训练去重，另外5条临床参考单列。 |
| [UCDDB](../../../partially_compatible/UCDDB/README.md) | 成人四通道及人工事件对照：已有限定条件模型实验 | 25条已做事件窗口评估；可对照发布AHI，人工分期起点未核准，不能宣称手工TST复算已通过。 |
| [isleeps_combined](../../../partially_compatible/isleeps_combined/README.md) | 成人四通道及人工事件对照：已有限定条件模型实验 | 卒中成人双气流事件比较；88条有双路输出，83条可按ID匹配官方AHI，镜像与SN28/SN15不新增夜。 |
| [AERATION_2024](../../../partially_compatible/AERATION_2024/README.md) | 其他模态/监护时序：辅助研究或读取诊断 | 按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：3人3试验压力/气流试读及原始设备回查；分离补零、非均匀时钟与错误RR列，缺目标四路与睡眠事件 |
| [APNIWAVE](../../../partially_compatible/APNIWAVE/README.md) | 其他模态/监护时序：辅助研究或读取诊断 | 按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：已有数据/适配材料，最终完整准入未通过；通道不齐或没有四通道发布证据 |
| [CARDIORESPIRATORY_DB_V3](../../../partially_compatible/CARDIORESPIRATORY_DB_V3/README.md) | 其他模态/监护时序：辅助研究或读取诊断 | 按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：原呼吸包 132 MAT 全核；41 人有 RESP，标注单位冲突，缺四通道及睡眠事件 |
| [CASE](../../../partially_compatible/CASE/README.md) | 其他模态/监护时序：辅助研究或读取诊断 | 按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：固定3人原始八路生理与摇杆评分全点核对；评分时钟不均匀，无SpO2/四路和临床事件 |
| [CLINICAL_RADAR_12186516](../../../partially_compatible/CLINICAL_RADAR_12186516/README.md) | 其他模态/监护时序：辅助研究或读取诊断 | 按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：3条临床环境雷达/胸阻抗原件已核；缺TimeBase四路和睡眠事件；存在参数越界与ICG非有限值 |
| [CPAP_CIRCUMFERENCE30](../../../partially_compatible/CPAP_CIRCUMFERENCE30/README.md) | 其他模态/监护时序：辅助研究或读取诊断 | 只用于原生压力、围度及异常时钟诊断；试读未通过单调时钟，不支持连续监督或模型ACC。 |
| [DC-2014db51eba6](../../../partially_compatible/DC-2014db51eba6/README.md) | 其他模态/监护时序：辅助研究或读取诊断 | 按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：89 原始片段全核，88 个唯一波形；一组血氧标签冲突，无精确时钟/四通道 |
| [DC-22a47cfe0368](../../../partially_compatible/DC-22a47cfe0368/README.md) | 其他模态/监护时序：辅助研究或读取诊断 | 按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：1人3段完整HDF已核，胸腹呼吸和血氧存在真实时钟间隙；缺气流和临床事件 |
| [DC-54391ebd3e79](../../../partially_compatible/DC-54391ebd3e79/README.md) | 其他模态/监护时序：辅助研究或读取诊断 | 按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：3名参与者、150段约60秒原始呼吸已核；情绪问卷非事件标签，原件再分发许可未明确 |
| [DC-6058989292ce](../../../partially_compatible/DC-6058989292ce/README.md) | 其他模态/监护时序：辅助研究或读取诊断 | 46组呼吸运动/相位材料可做波形诊断；标签时间支持未核，不能直接声称相位监督可用。 |
| [DC-6de02f22ce1c](../../../partially_compatible/DC-6de02f22ce1c/README.md) | 其他模态/监护时序：辅助研究或读取诊断 | 按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：3 个固定人/曲目导出、33 个 CSV 已核；500 Hz 为作者重采样，PPG 缺失不等于硬件故障真值 |
| [DC-6ec1703b13bd](../../../partially_compatible/DC-6ec1703b13bd/README.md) | 其他模态/监护时序：辅助研究或读取诊断 | 按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：53 段 ICU 短记录已下载；缺气流/双呼吸带及人工呼吸暂停起止；部分标记序列异常 |
| [DC-77a9655da58b](../../../partially_compatible/DC-77a9655da58b/README.md) | 其他模态/监护时序：辅助研究或读取诊断 | 按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：全部 6 发布文件取得；184 呼吸会话/208 RR 会话，部分参考缺失与会话编号待核，无四通道/睡眠事件 |
| [DC-7a3f51a8413a](../../../partially_compatible/DC-7a3f51a8413a/README.md) | 其他模态/监护时序：辅助研究或读取诊断 | 按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：42 例全量原件已核；参考轴偏移，0133 重复吸气及 5 个无穷大 RR，原件再托管待核 |
| [DC-99f0ff27f77f](../../../partially_compatible/DC-99f0ff27f77f/README.md) | 其他模态/监护时序：辅助研究或读取诊断 | 按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：24人48条件全量原件已核，新增42条件、复用6；ECG周期空点保留，无目标四通道和人工睡眠事件 |
| [DC-a8b925363e18](../../../partially_compatible/DC-a8b925363e18/README.md) | 其他模态/监护时序：辅助研究或读取诊断 | 按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：完整24会话/12人胸带与相机导出已核；派生屏息标注，无目标四路/人工睡眠事件，跨设备对齐未认证 |
| [DC-acb04cc12c51](../../../partially_compatible/DC-acb04cc12c51/README.md) | 其他模态/监护时序：辅助研究或读取诊断 | 按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：30 个背心原始文件已取得，3 条完整数值抽样已核；无气流/血氧/独立腹带及临床事件 |
| [DC-d9b36b9171bd](../../../partially_compatible/DC-d9b36b9171bd/README.md) | 其他模态/监护时序：辅助研究或读取诊断 | 按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：72 个原始短实验片段已核；热敏/胸带有实际波形，缺血氧/腹带和临床事件 |
| [DC-f010c851ca7e](../../../partially_compatible/DC-f010c851ca7e/README.md) | 其他模态/监护时序：辅助研究或读取诊断 | 29条热敏/阻抗等波形可用于单模态读取；峰值标记的时间基准HOLD，不直接计算受监督呼吸率性能。 |
| [DC-f6e10cc88fb3](../../../partially_compatible/DC-f6e10cc88fb3/README.md) | 其他模态/监护时序：辅助研究或读取诊断 | 按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：15 条人体原生鼻部呼吸/ECG 已核；另含 1 个动物示例，缺模型四路及睡眠事件 |
| [DRIVEDB](../../../partially_compatible/DRIVEDB/README.md) | 其他模态/监护时序：辅助研究或读取诊断 | 按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：完整18段驾驶原件已核；drive13/14五路整段重复，保守合并16组；无四路PSG及临床事件 |
| [EITPROCESSING_TEST_17423608](../../../partially_compatible/EITPROCESSING_TEST_17423608/README.md) | 其他模态/监护时序：辅助研究或读取诊断 | 按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：Dräger六导出全帧独立读取；跨午夜两版本同记录去重；气流缺失、压力不配对，无睡眠事件 |
| [EMOWEAR](../../../partially_compatible/EMOWEAR/README.md) | 其他模态/监护时序：辅助研究或读取诊断 | 按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：原生胸带呼吸/ECG 与腕带 BVP 三人配对已核，缺模型气流/血氧/独立腹带及临床事件 |
| [FIGSHARE_BCG32_212NIGHTS](../../../partially_compatible/FIGSHARE_BCG32_212NIGHTS/README.md) | 其他模态/监护时序：辅助研究或读取诊断 | 按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：3 个完整呼吸带原始成员已读；212 夜仅为作者总规模，缺模型四通道与事件真值 |
| [FIGSHARE_RADAR_9691544](../../../partially_compatible/FIGSHARE_RADAR_9691544/README.md) | 其他模态/监护时序：辅助研究或读取诊断 | 按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：历史排除来源恢复：265段热敏气流与雷达已全点核查；500/2000Hz并存，16段心音长度不同，77段呼吸评级C |
| [GH_1112971838](../../../partially_compatible/GH_1112971838/README.md) | 其他模态/监护时序：辅助研究或读取诊断 | 按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：20 人处理后热敏片段已核；行为片段不可计为独立 PSG 或临床事件监督 |
| [HAPP](../../../partially_compatible/HAPP/README.md) | 其他模态/监护时序：辅助研究或读取诊断 | 20人发布版1Hz监护参数的缺测/格式分析；作者已填充，RR不是呼吸波形，无原始采集故障真值。 |
| [HARESPOD_6623344](../../../partially_compatible/HARESPOD_6623344/README.md) | 其他模态/监护时序：辅助研究或读取诊断 | 按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：原排除来源恢复：15主组+8不完整组全部数值已核；发布信号已插值/滤波/归一化，6组高度标记有8小时偏差 |
| [INFIVISION_EIT_18363391](../../../partially_compatible/INFIVISION_EIT_18363391/README.md) | 其他模态/监护时序：辅助研究或读取诊断 | 按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：两份EIT原件全浮点解码通过；缺四路PSG与人工睡眠事件，人数及物理标度未核 |
| [MITBIH_PSG](../../../partially_compatible/MITBIH_PSG/README.md) | 其他模态/监护时序：辅助研究或读取诊断 | 按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：已有数据/适配材料，最终完整准入未通过；通道不齐或没有四通道发布证据 |
| [NASAL_HOLTER97](../../../partially_compatible/NASAL_HOLTER97/README.md) | 其他模态/监护时序：辅助研究或读取诊断 | 按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：3 人连续双鼻孔压力及睡眠子片段已读；无四通道/事件，名义时钟与平台段机制待核，原件再托管待核 |
| [OSV](../../../partially_compatible/OSV/README.md) | 其他模态/监护时序：辅助研究或读取诊断 | 按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：36条发布版SpO2全点已核；8条原始文本含230个>100%点，无呼吸波形及临床事件 |
| [PHYSIONET_PEEP_RESPIRATORY](../../../partially_compatible/PHYSIONET_PEEP_RESPIRATORY/README.md) | 其他模态/监护时序：辅助研究或读取诊断 | 按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：历史排除来源恢复：3条压力/流量/胸腹围记录已核，1旧2新；缺SpO2与睡眠事件，处理时间轴为作者重建 |
| [RREST_MIMIC_SQI](../../../partially_compatible/RREST_MIMIC_SQI/README.md) | 其他模态/监护时序：辅助研究或读取诊断 | 按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：100 条 ICU 一小时片段已核；95 条有逐次呼吸标注，无临床 apnea 标签且缺四路 |
| [SAR20](../../../partially_compatible/SAR20/README.md) | 其他模态/监护时序：辅助研究或读取诊断 | 按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：14人42段实测呼吸带已核；1段实测10Hz其余20Hz；深度视频未下载，再分发许可待明确 |
| [SIM_APNOEA](../../../partially_compatible/SIM_APNOEA/README.md) | 其他模态/监护时序：辅助研究或读取诊断 | 只用于原生压力/光电容积及异常时钟诊断；主动屏息不等于临床事件，不支持当前模型ACC。 |
| [SLEEP_EDF](../../../partially_compatible/SLEEP_EDF/README.md) | 其他模态/监护时序：辅助研究或读取诊断 | 按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：3 条 PSG/人工分期配对原件核验；呼吸 1 Hz，缺血氧/胸腹带/呼吸事件 |
| [SLEEP_PPG43](../../../partially_compatible/SLEEP_PPG43/README.md) | 其他模态/监护时序：辅助研究或读取诊断 | 按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：43 个已持有儿童原始片段恢复；混合 artifact 不能作为暂停事件或纯采集故障真值 |
| [STILLNESS2025](../../../partially_compatible/STILLNESS2025/README.md) | 其他模态/监护时序：辅助研究或读取诊断 | 按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：10人实测呼吸及设备质量表已核，5人见边界值，P06时钟倒退93/62ms；无四路与临床事件 |
| [TEXHYPE](../../../partially_compatible/TEXHYPE/README.md) | 其他模态/监护时序：辅助研究或读取诊断 | 10条原件中8条时钟可读、2条HOLD；可做纺织呼吸带和按钮标记诊断，79派生窗不计原始记录。 |
| [THREE_BELT_RESPIRATION](../../../partially_compatible/THREE_BELT_RESPIRATION/README.md) | 其他模态/监护时序：辅助研究或读取诊断 | 按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：104 原始三带工作簿全核；无实测时间戳/睡眠事件，2 份身份或组别标签待核 |
| [VITALDB](../../../partially_compatible/VITALDB/README.md) | 其他模态/监护时序：辅助研究或读取诊断 | 按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：3个手术病例的CO2和SpO2原件已逐值核；CO2不是气流，缺胸腹带和人工睡眠事件 |
| [VITASTRESS](../../../partially_compatible/VITASTRESS/README.md) | 其他模态/监护时序：辅助研究或读取诊断 | 按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：3 人可穿戴抽样已核，实测时间缺口；无原生气流及胸腹双带、无呼吸事件 |
| [WESAD](../../../partially_compatible/WESAD/README.md) | 其他模态/监护时序：辅助研究或读取诊断 | 按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：固定3人胸带原始呼吸及E4已核，约4.95小时胸带；跨设备同步未核，无四路/临床事件，原件再分发暂挂 |
| [WOW_RESPIRATION](../../../partially_compatible/WOW_RESPIRATION/README.md) | 其他模态/监护时序：辅助研究或读取诊断 | 按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：全包 120 原始 CSV 已核；缺血氧/人工呼吸事件，保留不规则时钟和多传感器研究用途 |
| [github:1358907762](../../../partially_compatible/github_1358907762/README.md) | 其他模态/监护时序：辅助研究或读取诊断 | 按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：原生 RESP/ECG 长静息记录已抽样核验；心搏标签不是呼吸事件 |
| [github:1359042545](../../../partially_compatible/github_1359042545/README.md) | 其他模态/监护时序：辅助研究或读取诊断 | 按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：原源 3 条清醒 ECG/呼吸带/心震图核验；非模型四通道，缺呼吸事件 |
| [hugcdn2014_oxi](../../../partially_compatible/hugcdn2014_oxi/README.md) | 其他模态/监护时序：辅助研究或读取诊断 | 按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：已有数据/适配材料，最终完整准入未通过；通道不齐或没有四通道发布证据；包含别名/重复发布，不能计新增记录 |
| [BREATHMETRICS_SAMPLE](../../../partially_compatible/BREATHMETRICS_SAMPLE/README.md) | 工具箱示例：采集身份与用途证据不足 | 一个已解码的呼吸向量可作读取示例；人员、传感器、单位及数据许可未明确，不计独立人体实验数据集。 |
| [BOAS](../../../partially_compatible/BOAS/README.md) | 原生四通道已核：尚未完成当前模型适配 | 20夜原生PSG，19夜双气流；配对气流/分期研究，读取器未实现当前TimeBase窗口，缺人工呼吸事件。 |
| [WESTRO_COPD_AUTHOR_SAMPLE](../../../partially_compatible/WESTRO_COPD_AUTHOR_SAMPLE/README.md) | 原生四通道已核：尚未完成当前模型适配 | 1条13.5小时四路EDF原生解码；可研究气流/胸腹/血氧采集，缺人工事件与分期，未适配当前模型，再分发许可待核。 |
| [APNEA_ECG](../../../partially_compatible/APNEA_ECG/README.md) | 已有模型推理：参考、时钟或人群限制需单列 | 70条来源中只有8条呼吸伴随记录适配四通道；可推理及发布AHI对照，分钟标签不支持精确10秒窗口监督。 |
| [RICHSLEEP](../../../partially_compatible/RICHSLEEP/README.md) | 已有模型推理：参考、时钟或人群限制需单列 | 24条四通道推理与信号诊断；无可靠呼吸事件或AHI真值，健康招募不能替代正常标签。 |
| [neonatal_robin](../../../partially_compatible/neonatal_robin/README.md) | 已有模型推理：参考、时钟或人群限制需单列 | 19条新生儿四通道推理和历史事件适配；使用作者协议时钟，人群与短事件规则不得混入成人实验，无整夜AHI参考。 |
| [pediatric_psg9](../../../partially_compatible/pediatric_psg9/README.md) | 已有模型推理：参考、时钟或人群限制需单列 | 9条儿童四通道推理；事件/分期到EDF时钟未证明，8条固定数值区间分析不能称儿童临床严重程度准确率。 |
| [respiration_insomnia](../../../partially_compatible/respiration_insomnia/README.md) | 已有模型推理：参考、时钟或人群限制需单列 | 82条热敏推理、81条鼻压有输出；聚合及条件性对齐分析可复查，精确事件到MAT时钟未最终成立。 |
| [CONTROLLED_BREATHING_STATS](../../../partially_compatible/CONTROLLED_BREATHING_STATS/README.md) | 仅参数表、汇总表或派生数据 | 控制呼吸研究的34行汇总表；不含原始波形与逐样本时间轴。 |
| [DC-2e72cab440c1](../../../partially_compatible/DC-2e72cab440c1/README.md) | 仅参数表、汇总表或派生数据 | 吞咽与呼吸研究的两份PDF参数表；不是65条连续波形或睡眠事件记录。 |
| [PUPIL_RESP_OSF_NK7ZH](../../../partially_compatible/PUPIL_RESP_OSF_NK7ZH/README.md) | 仅参数表、汇总表或派生数据 | 瞳孔及呼吸相位派生数组，时间/长度不一致；没有原始呼吸波形，不能从相位伪造气流。 |
| [RESPIRATOR_TRAINING](../../../partially_compatible/RESPIRATOR_TRAINING/README.md) | 仅参数表、汇总表或派生数据 | 两份生理参数/呼吸机控制表；1000行不是1000名受试者或原始采集记录。 |
