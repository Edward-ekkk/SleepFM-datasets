<!-- two-tier-current -->
# 当前目标：广泛收集与两类归档

持续搜集与睡眠呼吸及真实采集条件研究有关的数据来源，不限于 GitHub，覆盖论文附件、机构仓库和公开数据平台。保留此前因通道、标签、时长、质量、人群、时间对齐或访问条件不满足而排除的来源；分为完全符合当前 TimeBase 模型标准和部分符合两个目录。每个数据集/候选来源单独提供 README，记录来源、采集条件、通道、标签、时钟、原始记录数、有效时长和监督窗口、去重、读取方式、许可、现有用途与缺项。可合法公开取得且有明确研究用途的部分模态数据也允许抽样、下载和适配，不再只因未达到完整训练门槛而从目录丢弃。访问受限或资质未满足的来源保留元数据与原因，不绕过条件或再分发受限原件。完全符合类须逐记录完成四个实测通道、人工事件时间轴、完整性、质量/时长、实际模型读取及完整训练集去重的核验；既有训练门槛不降低。来源不等于原始夜，镜像、评分者、传感器版本和窗口不重复计样本；保留每一原始夜的状态。继续服务于冻结 TimeBase 在不同设备、气流传感器及真实缺损条件下的验证，按条件、来源和可评范围报告结果。2,000 条无需新申请即可下载的独立成人事件监督原始记录仍为次要严格目标，部分符合和仅线索不计入；新增采集、既有修复、归档恢复与严格准入分开统计。

[新的持久化工作清单](../two_tier/WORKLIST.md) · [分类标准](../two_tier/POLICY.md) · [完整类](../../fully_compatible/README.md) · [部分符合类](../../partially_compatible/README.md)

以下旧轮次只作历史证据；过去的来源排除不再表示从资料目录删除。

<!-- /two-tier-current -->

# 数据检索与模型验证工作清单

首个里程碑为 2026 年 12 月 6 日导师汇报。17 夜外部验证、APSAA 的 32 夜同夜传感器配对验证及 OSASUD 的 30 夜血氧缺失核查均已完成。鼻压与热敏在共同窗口上的阳性召回率分别为 86.58% 和 80.84%。2,000 个公开训练夜列入后续扩库工作，历史 1,108 个质量候选的正式准入仍待补审。

[当前工作清单](acquisition_robustness/mentor_20261206/WORKLIST.json) · [导师汇报](acquisition_robustness/mentor_20261206/导师汇报.pdf)

[12 月 5 日八小时验证计划](acquisition_robustness/overnight_20261205/protocol.json)。本班次优先验证外部中心的传感器差异及人工评分者分歧。

[夜间已核验结果](acquisition_robustness/overnight_20261205/README.md)

## 以往轮次记录

## 第 276 轮 · 冻结模型的采集条件验证

已固定 17 个既有中等覆盖率原始夜，本轮完成冻结 TimeBase 评分 17 夜。新增 3 条论文来源线索，均待可公开获取的逐夜原件和人工标注。本轮新取得的独立队列为 0 个，新收录训练夜为 0 条。

[逐条件性能、原始故障复核和后续任务](acquisition_robustness/README.md)

## 第 275 轮 · 事件监督与整夜 AHI 分期检索

近期先找到 1 个新独立采集队列，再寻找第 2 个。事件监督的长期目标为 2,000 条最终合格的独立原始夜。

| 本轮新增 | 独立队列 | 取得的原始夜 | 通过本线验证的原始夜 |
|---|---:|---:|---:|
| 人工呼吸事件监督 | 0 | 0 | 0 |
| 官方整夜 AHI 与同步分期 | 0 | 0 | 0 |

既有原始夜中，本轮首次证实可用于整夜 AHI 与同步分期的记录有 0 条。

PSG-IPA 的作者补充表 C6 给出了 5 个既有原始夜的人工 AHI 参考值（12 名评分者的中位数）。5 份 EDF 和 60 份人工评分文件均通过原始校验；各夜 12 份分期序列一致，起点与 EDF 对齐。5 夜的有效四通道输入窗覆盖率为 8.45% 至 73.05%，均低于 80% 门槛。这 5 条计为既有数据补齐标签关联。

UCDDB 有 25 夜的官方 AHI 已与原始文件配对，已从缓存实读 3 夜的完整四通道，分期起点仍待证实。iSLEEPS 的 100 个数值尚无可验证的临床行到原始夜对应关系。新核查的法国学会教学页面公开了呼吸事件示意图，未列出可研究使用的成对原始文件。

[已查文件清单与核查结果](evidence/round275_parallel_source_search.json)

## 第 274 轮 · 官方文件清单核查

本轮新确认独立队列 0 个，实际取得可供抽样的新原始夜 0 条，最终准入的新原始记录 0 条。

BDSP 的 HLG 发布要求签署协议才能取得原始 H5，作者公开的 5 份信号示例缺少独立气流和胸带。另一项 Figshare 发布只含一张临床登记表。Mendeley 既有来源的第 2 版仍为按窗口计算的脑电特征，已核读 README 和字段说明。

存量核验方面，SHHS 补充参考库 18 批已完成，1,108 条质量候选与 541 个参考视图共比对 599,428 对，已核范围内未发现候选重复。整体训练清单仍待终审。

[已查文件清单与核查结果](evidence/round274_manifest_first_discovery.json)

## 第 273 轮 · 官方文件清单核查

本轮新确认独立队列 0 个，实际取得可供抽样的新原始夜 0 条，最终准入的新原始记录 0 条。

Harvard Dataverse 和 Borealis 的 EDF 文件索引合并后有 23 个发布 DOI。MASS 三个子集共有 128 个夜晚能按文件名配对，发布方将配套的原始 PSG 全部标为受限。iSLEEPS 两个发布平台上的 100 份波形和 100 份标注全部匹配已有回执。另据公开 README 核清，一项雷达数据每人两段采集合计只有 4 分钟。

[已查文件清单与核查结果](evidence/round273_manifest_first_discovery.json)

## 第 272 轮 · 原始发布核查与跨队列去重

沿论文数据声明追查原始文件。中山大学 QSA600 研究的 PSG 需要联系作者、通过伦理审批并签署数据共享协议。另有一篇音频论文指向已登记的 PSG-Audio 派生数据。新增合格原始记录和修复均为 0，排除 1 个需申请的来源。

首批遗留 122 个参考视图已独立复核 118 个。已核结果中 4 对匹配对应同一原始记录，另有 5 对待终审。这 5 对的 19,225 个待判定时移位置在分段波形复核中均低于重复候选阈值。

MESA/MrOS 已独立复核前 2 批，共 709,376 对。SHHS 补充参考库已复核前 7 批，共 242,368 对。两者的已核范围均未发现候选重复。公开参考库第 7 批已有 52 份结果通过独立检查。最终训练准入仍待完成。

[来源与去重复核证据](evidence/round272_primary_release_and_cross_cohort_checks.json)

## 第 271 轮 · 首批遗留结果和来源核查

首批 122 个缺口已合并复核 69 个参考视图。新旧任务的 49 份重合结果完全一致，加速任务新增 9 份已核验结果，旧任务保留产物后暫停执行。已核范围内未出现不同原始记录的候选重复，另有 3 对待判定。

公开参考库第二批已完成全部 1,630 份结果文件的独立核验，共 104,320 次原始记录与参考视图对照。64 对匹配均对应既有原始记录，另有 7 对仍待判定。

韩国 KVSS 原始 PSG 需经 NIA AI Hub 审批，已关闭原有下载候选。另登记两篇 SAGIC 人工评分研究，公开原始信号和事件文件清单仍待确认。新增合格原始记录和修复均为 0。

[比对和来源核查证据](evidence/round271_packed_public_recovery_and_original_source_checks.json)

## 第 270 轮 · SHHS 完整批次与分段波形复核

SHHS 主库已独立复核前 14 批，共 7,239,680 对记录。补充参考库已复核前 6 批，共 207,744 对。已核范围均未发现候选重复。

公开参考库第二批的 7 对未决配对通过分段复核，共覆盖 44,602 个原生时移位置，均低于候选阈值。官方资料将这些记录分别绑定到美国、荷兰及伊朗的采集队列。连续 600 秒的主比对状态仍待终审。

根据当前 NSRR 说明，将需要批准才能下载原始记录的 STAGES 移出候选下载队列。新增合格原始记录和修复均为 0。

[对照结果、来源和访问证据](evidence/round270_shhs_check_and_public_fragmented_waveform_results.json)

## 第 269 轮 · 公开参考库第四批与来源核查

首批缺口已复核 6/122，第二批 430/1,630，第三批 93/1,630，第四批已启动并复核 68/1,630。第二批后续回读把 64 对候选匹配全部绑定到同一原始记录的全波形指纹。第二批另有 7 对跨记录配对仍待判定。后续诊断发现这些配对在同一时移下可累积至少 600 秒两路有限值，片段连续性和波形相似性尚未通过。

核实 UC San Diego 同步床垫传感器与 PSG 研究需要作者和机构批准，停止跟进这一来源。另登记一篇指向既有华沙 PSGWatch 的论文。新增合格原始记录和修复均为 0。

[参考库复核和来源核查证据](evidence/round269_public_batch4_joint_finite_support_and_source_access.json)

## 第 268 轮 · 公开参考库第三批与未决配对

首批缺口已独立复核 5/122 个参考视图，第二批已复核 250/1,630 个，第三批已启动并复核 69/1,630 个。上述已核范围未发现达到阈值的候选重复。对第二批稍后写出的结果做额外诊断，7 对记录在检查过的所有原生起点相位上都缺少连续 600 秒的两路有限且有变化的呼吸信号。这些配对仍待判定。

SHHS 补充参考范围前五批已独立复核，共 173,120 对记录，该范围未发现候选重复。论文和机构目录核对新增 4 个已知来源入口。新增合格原始记录、修复和独立来源排除均为 0。

[波形比对与来源核查证据](evidence/round268_public_batch3_and_unresolved_phase_diagnostics.json)

## 第 267 轮 · 研究资料库的发布文件核查

检索覆盖论文附件、机构资料库、PhysioNet、Science Data Bank、Zenodo、Figshare 和 GitHub。DataCite 的四个查询返回 124 个不同的 DOI 标识，其中包括同一发布的不同版本。逐项核对 6 个 Figshare 发布清单后，停止跟进这些仅含论文图、表或统计指标的附件。新增合格原始记录、已有记录修复和新增独立来源排除均为 0。

公开参考库首批缺口已复核 3/122 个参考视图，第二批已复核 93/1,630 个。两者已核范围内均未发现达到阈值的候选重复。完整去重和训练终审待完成。

[资料库清单和去重复核证据](evidence/round267_repository_manifests_and_public_reference_results.json)

## 第 266 轮 · 公开参考库分批复核

首批缺口已有 1 个参考视图通过结果文件复核。第二批启动 1,630 个参考视图的计算，已有 67 个输出通过独立核查。这两项已核范围内均未发现候选重复，完整去重仍在进行。

试验中加速后的窗口定位与原方法选择相同的可比区间，分类结果一致。沿用 600 秒窗口和原有相关性阈值。

SHHS 补充参考范围第四批已独立复核，前四批累计 138,496 对记录，已核范围内未发现候选重复。

根据两篇正式论文的数据声明，Mainz 睡眠研究的原始 PSG 需要向作者申请。已关闭一个原有候选来源，新增合格记录 0 条，修复 0 条。

[比对和来源核查证据](evidence/round266_public_reference_results_and_mainz_access.json)

## 第 265 轮 · SHHS 去重进度与公开参考恢复

SHHS 主库 13 批累计独立复核 6,722,560 对记录。补充范围前三批累计独立复核 103,872 对。上述范围均未发现候选重复。

针对公开参考库先前缺少可比窗口的记录，在三对试验记录中用同一时间偏移寻找其他 600 秒的两路可比区间。已复核这三对的全部 54 处候选峰，未发现达到阈值的匹配。分组计算与逐位置计算的试验分类一致，已启动首批 122 个缺口的复核。全库比对和训练终审仍未完成。

登记了五个指向已知 PSG-Audio、SHHS 和 Human Sleep Project 的论文或官方目录入口。新增合格记录、已有记录修复和新增排除来源均为 0。

[波形比对和来源证据](evidence/round265_shhs_batch13_and_public_alignment_recovery.json)

## 第 264 轮 · 跨队列去重复核与公开参考故障定位

MESA/MrOS 首批完成独立复核，覆盖 354,688 对记录。SHHS 补充范围前两批累计独立复核 69,248 对。这些批次均未发现候选重复。

公开参考库首批的 1,508 份结果已逐份复核，另有 122 个参考视图因部分波形窗口不足两路可比呼吸信号而未完成。现有 1,108 对全波形指纹匹配和首批 60 对强匹配，均核实为同一原始记录的已有版本。公开参考库的完整去重仍在核验。

核查一份 PLOS 论文附件、一项澳洲经费目录和一项需申请的临床研究。ASPEN 的澳洲官方数据目录已关联已有数据项。本轮新增合格记录和修复均为 0。

[比对、故障和来源核查证据](evidence/round264_reference_reconciliation_and_metadata_routes.json)

## 第 263 轮 · SHHS 补充范围首批复核

SHHS 补充参考范围首批独立复核覆盖 34,624 对记录，未发现候选重复。公开参考库的首批比对已开始处理记录，仍待完整结果。

核实 Sleep Revolution 的欧洲诊疗随机试验和较早的 50 份 PSG 评分研究。两项原始数据都要求申请，各论文和试验登记入口已经关联。Human Sleep Project 的正式论文已关联到原有工作项，研究者资格和数据使用协议仍为其官方访问条件。新增原始记录和已有记录修复均为 0。

[论文与首批波形比对验证证据](evidence/round263_additional_shhs_first_batch_and_access.json)

## 第 262 轮 · 论文原始数据核查

工作清单覆盖论文附件、机构资料库、PhysioNet、Zenodo、Figshare 等数据平台和 GitHub。来源核查优先沿论文的数据声明追到官方文件清单。

SOMNIA 的一项成人 PSG 研究明确要求申请数据。SANSA 论文记录了所需通道和人工评分，原始波形与事件文件的公开清单待确认。另一篇论文使用已有 SHHS 记录，已登记其 DOI 对应关系。新增原始记录和已有记录修复均为 0。

1,108 条历史质量候选已开始与 1,630 个既有公开参考视图进行波形比对。完整去重和最终数量待核验。

[论文来源和比对启动证据](evidence/round262_non_github_primary_sources.json)

## 第 261 轮 · SHHS 第 12 批与 DOI 查重

SHHS 前 12 批的 6,205,440 对记录比对结果均已独立复核，已核查范围未发现候选配对。其余批次和参考范围继续比对。

核查波兰弗罗茨瓦夫和广东中山两项临床研究后，确认其原始数据获取均需申请。弗罗茨瓦夫的两篇论文已归入同一研究项目。另核查 15 个 DataCite 发布标识，校正已有数据的版本索引。新增可训练原始记录和修复均为 0。

[比对和来源证据](evidence/round261_shhs_batch12_and_source_routes.json)

## 第 260 轮 · 对照回执与来源复核

复核 MESA/MrOS、公开参考库和额外 SHHS 参考范围的 54 批对照回执，全部通过并与输入记录绑定。完整波形比对仍在进行。

DormoTech Vlab 的临床研究明确限制公开原始数据，新增排除 1 个来源。另将三篇文章索引到既有 MESA、SHHS 或 Princess Alexandra Hospital 数据入口。新增可训练原始记录和修复均为 0。

[对照和来源证据](evidence/round260_control_bindings_and_publication_access.json)

## 第 259 轮 · 平台访问核查与论文归并

四个 Dataverse 站点的公开查询返回 33 个去重发布标识。MASS 五个子集的官方清单涵盖 200 份原始 PSG 和 200 份分期文件，全部需要申请。MASS 的限制已有记录，本轮补齐逐子集证据。另核实复旦眼耳鼻喉科医院 SPSleepNet 数据和德黑兰 Masih Daneshvari 医院队列均需经数据持有者授权，新增排除 2 个来源。

通过论文的 DOI 关联，将一篇预印本归入同一正式发表研究。原始记录新增和修复均为 0，训练准入等待完整波形比对。

[来源与运行证据](evidence/round259_provider_access_and_study_identity.json)

## 第 258 轮 · 原始文件清单核查

Onera 多中心研究有常规 PSG 和三位评分员，论文明确说明不公开临床数据。排除新增 1 个来源。Harvard 的 20 个 DOI 已归并到同一已登记来源。公开呼吸波形缺血氧，所有发布版本均未发现包含血氧的完整 PSG 文件。新增原始记录和已有记录修复均为 0。

MESA 和 MrOS 的 18 批对照全部通过，已启动 1,108 条记录与 5,542 个参考视图的波形比对。

[来源证据和运行记录](evidence/round258_primary_manifests_and_screen_start.json)

## 第 257 轮 · 论文开放条件与去重复核

新增排除 1 个来源。胡志明市研究报告了 185 名成人的技师评分，但论文明确说明数据仅可能向符合条件的申请人提供。新增原始记录和已有记录修复均为 0。

SHHS 已独立复核 11 批，覆盖 5,688,320 对记录。该范围未发现波形重叠候选。MESA 和 MrOS 的 5,542 个参考视图已完成缓存和历史信号哈希核验，完整比对与训练终审仍待完成。

[论文来源核查](evidence/round257_primary_release_review.json) · [去重验证](evidence/round257_shhs_batch11_verification.json)

## 第 256 轮 · 原始数据核查与去重进度

新增两项论文线索。华山医院研究明确需向作者申请数据，记录级重合尚未核定。MGH 研究描述了技师标注，但未查到可直接下载的原始文件清单。新增原始记录和已有记录修复均为 0。

SHHS 前 10 批已独立复核，覆盖 5,171,200 对记录，本范围未找到波形重叠候选。已补齐 145 个真实气流视图，附加 SHHS 参考范围的 541 个视图通过文件和通道覆盖校验，等待比对。MESA、MrOS 和既有公开参考库正在准备完整比对，最终可训练数量待定。

[论文核查](evidence/round256_source_followthrough.json) · [去重进度](evidence/round256_cross_cohort_validation.json)

## 第 255 轮 · 日韩官方资料库

韩国 AI-Hub 自测数据包含体动、心电和睡眠音频，使用需申请线上安全区。日本 NCNP 睡眠数据银行的下载按合作研究项目授权。另确认 AI-Hub 210 为已登记 KISS 队列的官方入口，需申请线下安全区。新增来源排除 2 项，新增原始记录 0 条，修复 0 条。

[官方来源核查](evidence/round255_asia_source_access.json)

## 第 253–254 轮来源与去重补审

多语种检索和原文核查确认两个来源未公开原始数据。哥伦比亚胸肺基金会的论文附件仅提供脚本与图，作者说明临床数据库因隐私原因未共享。挪威 Haukeland 队列的论文也明确说明数据无法公开。两项已记入工作清单和来源排除台账，本轮新增原始记录 0 条，已有记录修复 0 条。

SHHS 额外参考范围已复核 364 个原件的文件头及 396 个现有视图。发现其中 145 个原件还有未纳入的 AIRFLOW 通道，预计本组需覆盖 541 个视图。纳入和比对尚待完成。当前最终可训练记录数仍待完整核验。

[第 253 轮证据](evidence/round253_bounded_discovery.json) · [原文核查](evidence/round254_primary_source_review.json) · [额外气流通道核查](evidence/round254_additional_SHHS_flow_scope.json)

## 第252轮：逐命中纠正路由并核查非 GitHub 原论文（2026-12-03）

8个限定发现查询的35个实际命中已逐项核查：3个确认为已有论文，8个仅确认引用了已有发布，其余24个未因熟悉的数据集名称而关闭。另做2个精确标题查询及1个 Europe PMC 身份解析查询；查询、接口请求和来源数量分别统计，不能把35个命中算作数据集。

工作清单1,679→1,684项：原3条路线加Catathrenia及UFU两个论文入口；NCMI重复跟进合并同一项。Zenodo教学论文和UFU完整论文附件路线各停止1项，另以新证据关闭IRgas及strain-belt两个已有论文入口。相关附件停止累计39→43；独立来源排除0、别名新增0、新原始记录0、修复成功0。Catathrenia虽确认整夜PSG和人工呼吸事件评分，公开原生四通道与事件文件仍未建立；NCMI与Scientific Data线索保留未核，均不抽样原件。

历史质量清单保留1,108条，当前最终完整验证数量和实际剩余数仍未知；目标2,000条，4h/1,440/80%/80%门槛不变。顶层准入保持 `HOLD_FINAL_VALIDATION_PENDING`，读取器仍应拒绝 `V2_ADMISSION_NOT_FINAL`。

原停止流程的部分失败已按独立恢复计划处理，五个原进程均有退出证明，2634对旧结果及原失败证据保全。新内存读取版本已实际启动32个工作进程；16:18:52 UTC首批报告进度750/8080，18批全量筛查尚未完成。supervisor初始命令行捕获为空导致持续身份监控误报，原证据保留；独立只读观察已核实当前完整命令、启动身份、父子关系、运行锁和32个工作进程。历史质量清单仍为1108，当前最终合格数未知，准入保持HOLD。

完整补审继续包括SHHS8,080及额外328/65/3个参考表示、MESA/MrOS5,542和既有公开1,630个表示；局部进度、参考转换或对照通过均不等于全量去重完成。

[实际非 GitHub 平台覆盖及边界](evidence/round252_platform_coverage.json)。

[逐项路由](evidence/round252_routing_audit.json) · [来源核查](evidence/round252_source_discovery.json) · [三项原文/清单核查](evidence/round252_three_candidate_followthrough.json) · [旧线索结论](evidence/round252_existing_lead_resolutions.json) · [运行快照与范围](evidence/round252_reference_and_runtime.json) · [搜索规则](SEARCH_POLICY.md)

## 第251轮：最终准入暂停，继续完整范围核验（2026-12-03）

历史质量清单保留 **1,108条**，按该历史数值距2,000条缺892条；**当前最终完整验证数量及实际剩余数待补审确定**。顶层准入状态已为 `HOLD_FINAL_VALIDATION_PENDING`，现有训练读取器实际拒绝并返回 `V2_ADMISSION_NOT_FINAL`。这不是删除历史记录，也不允许绕过暂停直接训练。

本轮工作清单1,674→1,679项：2条需要申请的论文附件路线停止、1条文献线索待核、2条已知论文/附件集合的新增入口。新增原始记录0、修复成功0、独立来源排除0；不能把临床表格行数或论文受试者数算作记录。

14:48:45UTC的旧波形任务快照完成首批1,811/8,080参考，局部未见候选；全量仍未完成。新内存读取版本已迁移1,108查询/8,080缓存并真实通过全部18批对照及独立复核，当前证据尚未部署切换、未启动32worker新筛查。另328个既有参考表示、33条保留原件的65个表示、2隔离内容组的3个表示仍需独立绑定覆盖；隔离身份未解且禁止训练/选择/评价。MESA/MrOS5,542及全部既有公开1,630个表示的补审范围继续保留。

两条旧iSLEEPS质量HOLD按新增更严格的“EDF编码端点”候选规则重算后仍未达标，未准入。31条历史质量记录的3条有界位置抽查只证明编码端点及其持续时间；不能认定硬件ADC饱和、推断25条或31条都失败，也未把该候选规则推广为新标准。

[准入暂停证据](evidence/round251_validation_hold.json) · [来源核查](evidence/round251_source_discovery.json) · [运行与参考范围](evidence/round251_reference_and_runtime.json) · [编码端点解释边界](evidence/isleeps_EDF_endpoint_hardware_provenance_public.json)


## 第 250 轮：参考数据补齐与读取效率核查（2026-12-03）

历史训练质量清单仍为 **1,108 条**，数值上距目标缺 **892 条**；最终跨队列去重补审仍未完成。本轮新增原始记录 **0**、修复 **0**、来源排除 **0**。12 个跨平台定向查询后，仅对一个既有论文线索补读官方完整 HTML/XML；当前发布路由未建立原始信号/事件附件，不据此排除整个队列。工作清单仍为 **1,674 项**。

此前保留的 33 条 SHHS 参考现已完成全部 **65 个候选表示**的转换：3/5 小试后分 20/40 和 10/20 两批执行，逐条回执及两批 60 个输出容器完整哈希均通过独立核查。另 3 个身份隔离原件经完整文件哈希分为 2 个内容组，保留全部别名、身份未知和模型使用禁令；尚未转换其信号。参考准备不增加训练记录，也尚未并入正在执行的 8,080 条参考计划。

截至 `2026-12-03T12:56:27.206982+00:00`，当前运行已通过 18 批对照，首个查询批次存有 **478 / 8,080** 个完成回执，其中未发现候选命中；其他范围不能据此记为通过。另在 3 条既有参考上核对了全部 19,604 个候选的窗口与精比曲线，内存读取逐字节一致、约快 2.7 倍。候选版本尚未部署。MESA/MrOS 和既有公开参考也保留完整补审范围。

[本轮来源核查](evidence/round250_source_discovery.json) · [参考准备及执行证据](evidence/round250_reference_and_runtime.json)

## 第 249 轮：具体来源附件与 phase10 执行快照（2026-12-03）

历史训练质量清单仍为 **1,108 条**，距 2,000 条数量目标缺 **892 条**；全跨队列去重补审未完，不能将历史质量准入等同于最终验证完成。本轮新增原始记录 **0**、修复 **0**，来源排除 **1**、当前附件停止 **1**；目录 **1,672 → 1,674**，别名路线累计仍为 **6**。

12 个定向查询核实两个新 DOI：6T6MLB 的官方描述和完整清单明确为受限患者问卷；LLJM2U 的公开附件经大小、MD5、SHA256 与只读结构核查为 134×16 临床协变量表，没有原始信号/事件流或外链，只停止该附件路线，不排除整个来源队列。第二批原始格式入口检索没有新入口，也不增加任何计数；未声明全网穷尽。

phase10 已核验迁移 1,108 个查询与 8,080 个参考缓存（合计 9,188）；新控制 18/18 通过、0 批失败、0 批尚缺回执。快照状态 `RUNNING`、阶段 `screen`、核实活动验证任务 1 个。正式波形筛查已开始，但全量 SHHS 及跨队列补审仍未完成。 快照时间为 `2026-12-03T12:20:13.250990+00:00`。迁移未复制旧控制或筛查结论，也未静默加入另外 328 条参考或 remaining36。冻结的 361 条转换仍为 328 通过、24 AUX 保留、9 重复 Flow 保留、0 异常。remaining36 仅完成范围审查，小试/实现尚不能记为完成；身份隔离不解除，所有这些工作只用于私有比对，不增加训练记录。既有 MESA/MrOS 及其他公开参考的负筛查也须补审。

[来源与附件证据](evidence/round249_source_scope_public.json) · [当前执行快照](evidence/round249_runtime_public.json)

## 第 248 轮：来源正文核查与 SHHS 比对准备（2026-12-03）

现有训练质量准入清单仍为 **1,108 条**，距离 2,000 条数量目标缺 **892 条**；修复后的跨队列去重补审尚未完成，不能把这 1,108 条称为已完成全部最终验证。本轮新增原始记录 **0**，已有记录修复 **0**，新增独立来源排除 **1**，相关附件关闭 **0**；工作清单由 1,671 项增至 1,672 项。

Medical Radar 的官方说明和论文明确为每人 10 分钟采集，完整描述的信号结构也不满足四通道要求，因此停止当前版本。实际文件清单未取得，这项传输限制单独记录，不作为排除依据。另核读两条既有论文线索的官方方法正文：Strain Belt 的“Flow”是腹带产品名称；另一项研究的公开 D1 与自行采集 D2 不能混为同一个公开来源。两条均尚未建立可下载的原始四通道及人工事件文件清单，继续保留为线索，不增加样本数。Strain Belt 的发表 DOI 和 URL 归回原工作项，计 1 条论文别名路线，不计新来源。

SHHS 的 8,080 条参考缓存与 1,108 条查询模板已完成各自准备核验。18 个控制批次中，10 个通过、1 个失败、7 个未执行；当前状态 `FAILED_OR_INCOMPLETE`，退出码 `1`。失败批次为 `[10]`，错误 `HDF_EXTRACTION_CONTROL_FAILED`；不能将该控制标记为通过。 已复现固定 10 秒粗筛起点会漏掉 12 秒移位的真实匹配，原生精比仍可恢复该匹配。修复尚未完成验证。MESA/MrOS 既有粗筛范围也需重新评估，不能把当前 1,108 条表述为已完成全量跨队列去重。新版本已通过原失败模板及其时间偏移的 15 个有界回归；这不等于全部 18 批对照或全部记录已复核。 **尚未开始正式波形筛查，全量 SHHS 去重仍未完成。**

固定 3 条转换小试已通过独立证据复核，包括 36 段物理标定、重采样/裁剪和 HDF 回读；小试通过不等于全量通过。361 条独立私有参考转换已结束，本次快照处理 361 条：328 条通过、33 条保留、0 条失败；退出码 `2`。当前不能声称 361 条全部通过。其中 AUX Flow 保留 24 条，重复 Flow 别名保留 9 条；这些尚待来源证据消歧，不能据此断言生理通道不存在。另 3 条身份隔离记录未纳入当前冻结的 361 条转换，身份仍未解决；隔离禁止拟合、模型选择和评估，是否另建仅信号比对参考须单独记录。所有参考转换均不计入新训练样本，也不改变准入标准。

[本轮来源范围](evidence/round248_primary_source_scope.json) · [来源排除依据](evidence/medical_radar_public_evidence.json) · [既有论文正文核读](evidence/concrete_paper_followthrough.json) · [SHHS 执行快照](evidence/round248_shhs_reference_and_controls.json)

## 第 247 轮：非 GitHub 文件清单核查与 SHHS 去重补齐（2026-12-03）

正式准入仍为 **1,108 / 2,000 条**，缺 **892 条**。新增原始记录 **0**，已有记录修复 **0**。

### 新来源核查

本轮新增 5 项有范围限制的工作清单记录：2 条论文附件/软件路线已关闭，3 条论文线索仍待核验；独立来源排除计数不增加。UNSW 的前端页面经普通公开配置及 API 链接解析后，完整清单只有论文 PDF 和缩略图，不能把该路线当原始 PSG。SOMAS 的机构附件及软件发布也未建立原始信号/人工事件清单。另将一篇新论文关联到已核查的短时主动屏气数据，避免重复计数。打不开的页面、浏览器验证和空的动态界面均不作为数据不存在的证明。

### SHHS 去重范围补齐

服务器已有 **8,444** 个唯一 SHHS 原始 EDF 记录标识，旧文件哈希索引为 **8,020** 条，差 **424** 条。当前可绑定的 32Hz 四通道索引为 **8,080** 条，另外 **364** 条原件仍在索引外；目录中还有 3 个额外处理文件待核对身份。当前 **1,108** 条准入记录都有现成信号缓存，**1,028** 条可复用精确匹配的模板，另 **80** 条需从缓存生成。正在补齐这项波形比对，**尚未完成全量 SHHS 去重验证**；该工作不增加样本数，也不改变训练准入标准。

[来源核查证据](evidence/round247_primary_source_scope.json) · [SHHS 输入范围与执行状态](evidence/round247_shhs_comparison_preparation.json)

## 第 246 轮：目标已恢复，继续非 GitHub 原始来源核查（2026-12-03）

目标引擎已确认 **active**；本次恢复后的审计从第 246 轮重新计数，不沿用此前受阻轮次。正式准入仍为 **1,108 / 2,000 条**，缺 **892 条**。

### 新来源核查

本轮完成 8 项新的论文/机构入口核查。4 个具名来源由官方说明确认需要联系或申请获取，单独计入来源排除；2 项论文/补充材料路线停止，另 2 项仅有索引文字或协议线索，保留未核验状态。新增原始记录 **0**，没有来源进入抽样或批量下载。6 份官方清单/页面响应及一份机构页面的本地哈希已复核。补充 Researchdata 同一记录的语言地址别名，减少重复核查；不按地址数量扩增数据集。

### 已有记录修复

另对 PSG-Audio 的原生 ADC 边界判定开展有范围限制的核查，具体原始证据和限制见下方独立报告。静态代码行为不直接等于实现错误；本轮修复计数 **0**，未改变准入阈值、质量掩码或实验名单。

当前可直接进入获取的来源队列仍为空；这不代表非 GitHub 来源已经穷尽。继续依据具体原始文件和人工标注证据筛查，保持所有准入标准。

[来源与计数证据](evidence/round246_nongithub_source_scope.json) · [ADC 边界核查](evidence/round246_adc_rail_hypothesis.json)

## 第 245 轮：核对非 GitHub 来源覆盖（2026-12-03）

**此前“没有其他有效搜索行动”的判断范围过大，现予以纠正。** 已有证据只能说明当前通过来源门槛、可直接进入抽样/批量验证的队列为空，不能说明 GitHub 以外的数据已经找完。此前确实检查过 Zenodo、Figshare、Mendeley、OSF、PhysioNet、机构资料库等；但平台覆盖与逐条原始文件核验不是一回事。

本轮按用户要求重新核查论文附件和机构入口。SIESTA 人类 PSG 数据库的当前公开原始文件入口尚未确定，保留为来源线索；Leuven 一篇研究明确需向作者申请；PeerJ 一篇声称提供 raw data 的论文，附件说明实际是患者指标表和网络布局，未建立原始四通道释放依据。另补上 MASS 的精确 DOI 路由：官方清单中 106 个文件均受限，属于已知来源，不增加记录。Refubium、Marburg、Fraunhofer 三个文献入口已作有限补查，仍缺合格原始文件清单，保留未核验状态。

同时纠正旧状态字段：OSF 的冻结 84 项线索在第 219 轮已经全部路由，未路由数是 0，不是残留字段中的 70；这不代表 OSF 全站已搜尽。DataCite 的 2,650 个未解决元数据族是历史发现池，不能当作已排除数据集，也不能当作潜在可用记录数。摘要未出现四通道关键词只用于排序。

**新增记录 0、修复 0，正式名单仍为 1,108 / 2,000 条，缺 892 条。** 本轮没有下载原始信号，也未修改 `experiment_ready` 或准入标准。目标引擎仍保留第 244 轮的 blocked 状态；本轮是已执行的人工请求复查，不声称后台自动恢复。未核验的论文与机构来源仍可按具体文件证据继续查。

[本轮来源、覆盖范围与纠正依据](evidence/round245_nongithub_reassessment.json)

## 第 244 轮核查（2026-12-03，目标状态：受阻）

正式准入仍为 **1,108 / 2,000 条**，缺 **892 条**。本轮新增原始记录 0、已有记录修复 0、新增独立数据来源排除 0；完成上一轮剩余 9 个仓库及 1 个同作者项目的核查，共停止追查 10 项相关软件材料。累计相关材料和独立数据来源分开记账，不能折算为 sample。

核对了 12 份完整文档并验证其 Git 对象哈希，另检查了 PhysioEx 的完整 482 项目录。候选主要是分期模型、健康设备接口、CPAP 导出工具和 NSRR 格式说明。PhysioEx 列出的两组 Leuven 临床数据，经同作者 ProtoSleepNet 的原始说明确认需要联系作者、属于受限获取；其论文人数不计入可下载记录。其他仓库仅作说明文档层面的来源筛查，没有声称检查了全部二进制、笔记本或原始信号，也未将这两组临床数据另计为独立来源排除。

恢复后的第 242—244 轮连续存在同一获取障碍：当前已核查队列没有可执行的新四通道人工事件原始数据来源，也没有已证实的记录修复缺陷。已将目标状态记为 **blocked（受阻，未完成）**，停止重复现有查询。2,000 条目标、许可范围和 4 小时 / 1,440 窗 / 80% / 80% 标准保持不变。未核验的元数据线索仍保留，不据此声称全网数据已经穷尽；重新开展获取需要具体的新原始文件、标注、来源说明或正常访问恢复证据。

本轮没有下载原始记录、运行模型或恢复旧下载任务；只读检查的两个已知服务器进程中，一个仍被操作系统停止，另一个已不存在。这不是全服务器进程普查。`experiment_ready` 内容保持不变。

[来源核查](evidence/round244_source_screening_scope.json) · [检索范围](evidence/round244_search_scope.json) · [受阻核查依据](evidence/round244_blocked_audit.json)

## 第 243 轮核查（2026-12-03，目标保持 active）

正式准入仍为 **1,108 / 2,000 条**，缺 **892 条**。本轮新增原始记录 0、已有记录修复 0、新增独立数据来源排除 0；另停止 2 项相关代码材料，跳过 13 个已核查仓库。

两次事件标签代码检索返回 40 个文件命中、24 个仓库。其中新检查的睡眠可视化仓库，其 README 只建立了事件片段、SpO2/脉率及睡眠分期表的用途；完整 Git 树中两组 CSV 对象各被 6 个路径引用，不能据文件名扩增样本。另一仓库只有格式转换工具、说明、许可和依赖。两者均未建立新原始四通道和人工事件文件的来源依据。CSV、临床文件及笔记本正文未读取；其余 9 个仓库只做摘要分流，不作科学排除。

另外对当前 iSLEEPS 和 PSG-Audio 有效信号判定代码做了范围明确的静态检查：iSLEEPS 不会仅因一个呼吸通道变平而触发冻结剔除；冻结规则要求四通道连续不变。未发现据此重算原始记录的实现缺陷，未修改代码、阈值或实验名单。这不是对全部历史 QC 执行和所有原始信号的重新验证。

[来源核查](evidence/round243_source_screening_scope.json) · [检索与去重范围](evidence/round243_search_scope.json) · [静态 QC 检查](evidence/round243_bounded_qc_review.json)

## 恢复推进后的核查（第 242 轮，2026-12-03）

用户已恢复目标，当前按新一轮推进；上一轮受阻记录保留为历史。正式名单仍为 **1,108 / 2,000 条**，缺 **892 条**。准入标准、读取代码和已准入数据均未修改。

两条此前只有搜索摘要的巴西高校线索已补充官方页面核查：USP 的 304 名成人研究和 UnB 的 60 名成人研究，当前论文入口都未建立原始四通道与人工事件文件的公开下载依据。UnB 完整页面 47,638 字节已保存并校验，列出一份论文 PDF；USP 本地请求发生 TLS 超时，仅有网页读取器提供的页面内容，不能声称获得了该页最新完整原始字节。两份论文正文均未下载，也未检查 PDF 内嵌附件。

本轮新增原始记录 **0**、已有记录修复 **0**、新增独立数据来源排除 **0**；另有 **2 项论文材料入口停止**，不计为两批临床队列排除。累计 worklist 为 1,640 项，包含别名和相关材料，不能视为数据集或样本数。近期重复命中的受限队列、单通道衍生数据和镜像保持原结论；未启动任何原始信号批量下载。

[核查证据](evidence/round242_source_screening_scope.json) · [检索范围与限制](evidence/round242_search_scope.json)

## 历史瓶颈核算（第 241 轮，2026-12-03；此后用户已恢复目标）

目标尚未完成：正式准入 **1,108 / 2,000 条**，仍缺 **892 条**。本轮新增原始记录 0、已有记录修复 0、新增独立来源排除 0。最近三轮均未形成可进入抽样的新来源；这些轮次有来源核查工作，但没有增加实验记录。

已核查的 1,475 条中，367 条仍未通过：19 条属于新生儿；140 条成人记录按当前固定裁剪和窗口规则，即使每个可能的窗口都有有效信号和已知标签，也不足 4 小时；另外 208 条仅在时长上存在理论空间，仍未通过信号或标签等准入要求。即使这 208 条全部通过，当前这批也只有 1,316 条，仍缺 684 条。这不是可修复数量的预测，也不是对原始整夜时长的重新测量。

当前 worklist 共 1,638 个条目，包含别名和相关材料；来源确认、抽样通过和批量下载队列均为空。ISRUC、DCSM 等已查版本缺少所需人工呼吸事件；PAAWS 尚无正常访问恢复证据；其他若干完整 PSG 来源需要申请或已有资质。DREAMS 仍保留具体使用范围的不确定性，不将其描述为所有数值分析都被禁止。

当前已知来源的自动推进处于受阻状态。只有明确的新原始四通道及人工事件发布、官方访问恢复、来源/时间轴修正，或原始数据支持的读取代码缺陷，才能重新进入工作队列。准入阈值不变；未核验的论文线索和元数据不按“不存在数据”排除。这是现有候选池的瓶颈结论，不是穷尽整个互联网的结论。

[逐项证据和可复核统计](evidence/round241_supply_and_repair_audit.json) · [本轮检索范围](evidence/round241_search_scope.json)

[当前目标详情](GOAL_DETAILS.md) · [机器可读目标](GOAL_DETAILS.json)：只计事件监督原始记录，当前 1,108 / 2,000，尚缺 892；新版目标现已启用；172 / 305 旧计数和推理可选口径已废止。

**当前执行策略（2026-12-03）**：先确认公开四通道与人工呼吸事件文件，再抽样验证，通过后每批最多20条下载。明确不符合的版本停止；旧版下载指令均为历史记录，不能直接执行。Dreem剩余下载不恢复，DCSM不再重复核查。[规则](SEARCH_POLICY.md) · [机器检查](search_gate.py) · [分类统计](ACQUISITION_LEDGER.json)。策略调整首轮（234）新增独立记录0、已有记录修复0、排除来源5（2项新搜索、3项此前材料收尾）。严格准入仍1108条。

第235轮按新策略核查2项发布：一项EDF仅读取11,008字节完整文件头，42通道中缺所需呼吸四通道；配套74,847字节标签仅为睡眠分期，因此停止整条信号下载。另一项仅发布论文，明确不公开原始数据，作为与已有队列相关的材料单列。本轮新增记录0、已有修复0、新增独立来源排除1、关联材料停止1、已知来源跳过8。[本轮证据](evidence/round235_source_screening_scope.json) · [后续工作](evidence/round235_progress_and_queue.json)。

第236轮启用新版目标并按来源先行策略搜索：两个临床汇总发布在完整文件清单阶段停止，一项仅列体位比较工作簿的来源保留待澄清；两个新入口归入既有队列，13项已知搜索命中直接跳过。两个限定DOI查询返回157项元数据，44项可匹配既有来源、6项仅有版本关系、107项待核对；均不是原始记录计数。新增记录0、已有修复0、独立来源排除2、待澄清1，未下载任何信号或临床表格正文。[来源证据](evidence/round236_source_screening_scope.json) · [元数据范围](evidence/round236_metadata_discovery_scope.json) · [后续步骤](evidence/round236_progress_and_queue.json)。

第237轮采用通道/事件组合查询：三项完整元数据查询返回29条（25个不同DOI）；17条归回11个已有工作项，另外8条对应4个论文材料发布。原站逐项核查后，一项38人研究仅发布4张图片，计1个来源排除；三个综述/荟萃分析附件单独停止，不计新的原始队列。GitHub查询的19个命中全部已有审查，未重新取文件。新增原始记录0、已有修复0，严格准入仍1108；没有下载信号或附件正文。版本关系与精确入口分开保存，避免元数据被当作新记录。[来源证据](evidence/round237_source_screening_scope.json) · [元数据路由](evidence/round237_metadata_routes.json) · [下一步](evidence/round237_progress_and_queue.json)。

第238轮利用跨平台目录筛出5个此前未审查的上传入口，逐一核对原站完整文件清单和固定版本说明/代码；结果为EEG分期转换、情绪识别切片或EEG配图，均未确认原始呼吸四通道及人工事件文件。另2个教程/合成示例停止跟进。这7项仅计关联材料，不计7个独立临床队列排除；10个已有入口直接归回原工作项，未重取原件。新增原始记录0、已有修复0，严格准入仍1108。未下载信号或标签正文。[来源证据](evidence/round238_source_screening_scope.json) · [身份路由](evidence/round238_metadata_routes.json) · [下一步](evidence/round238_progress_and_queue.json)。

第239轮从已保存元数据补回原始资源类型，用于区分研究方法描述与实际数据发布；该排序不构成逐条数据验证或排除。三个新入口中，一个114人研究的发布包只有Word附件，计1项来源排除；一个PSG图片发布单独停止；一个55人整夜PSG研究未确认公开信号/人工事件文件，保留待澄清。6个已知入口直接归回原工作项。新增原始记录0、已有修复0，严格准入仍1108，未下载信号或标签正文。[原站证据](evidence/round239_source_screening_scope.json) · [元数据优先级范围](evidence/round239_metadata_priority_scope.json) · [下一步](evidence/round239_progress_and_queue.json)。

第240轮按RML事件字段与EDF解析词检索，45个文件命中来自33个仓库；核查其中5个新入口，跳过5个已审查仓库和本项目自身命中。2个新入口明确引用已有PSG-Audio，其余为处理代码或尚未确认原始四通道的示例。4项关联材料停止、1项来源暂存，未计独立临床队列排除，也未将代码文件或RML示例计为记录。新增原始记录0、已有修复0，严格准入仍1108；未下载临床信号、事件文件或执行第三方代码。[核查证据](evidence/round240_source_screening_scope.json) · [搜索范围](evidence/round240_search_scope.json) · [下一步](evidence/round240_progress_and_queue.json)。

原1,475条逐条复筛后，**1,108条通过，367条未入选**；2,614,494个监督窗口，对应7,262.48小时不重复目标时间。目标2,000条，仍缺892条。

新标准同时要求：至少4小时有效监督（1,440个10秒窗）、有效四通道窗口覆盖率≥80%、有效输入中的已知标签比例≥80%，且保留原始完整性、人工时轴、去重及读取验证。新生儿不计成人目标，各传感器/人群/治疗域显式分开。

用户已恢复任务并授权所需文件转移。新清单已完成匿名公开下载及实际读取验证，继续搜索，范围包括论文附件、机构资料库、Zenodo、Figshare、Mendeley、ScienceDB、PhysioNet、OSF、Dataverse、OpenNeuro及GitHub。

[当前工作步骤](training_v2_workplan.json) · [1638项来源历史及新策略绑定](worklist.jsonl) · [实际进度](state.json) · [新筛选结果](../../experiment_ready/training_ready_v2/README.md)。

刷新命令 `python dataset/scripts/manage_event2000_worklist.py refresh` 已改为验证新清单及哈希绑定。旧批次技术FINAL不能增加目标计数；窗口、镜像、评分版本和推理专用记录仍不计数。当前只开展分阶段候选筛查；旧下载和去重进程不自动恢复。所有新候选必须通过v2门槛后重新完成最新去重与发布验收。

第150轮完成4个新来源和1个既有来源的主来源核查，新增合格记录0条。论文格式映射代码、补充图表及临床统计表不计原始记录；PAAWS官方原件入口仍为403。见[来源证据](evidence/primary_round150_training_v2_source_reviews.json)及[新清单公开回读](evidence/training_v2_publication_readback.json)。

第151轮收尾8个GitHub来源，并核查1篇论文来源、复核2个既有来源；新增合格记录0条。新完成的PSG-Audio 1075仅有33个有效输入窗口、11个监督窗口（110秒独立监督时长），不满足v2门槛。下载继续。见[来源核查](evidence/round151_training_v2_source_reviews.json)、[逐条拒收证据](evidence/training_v2_pending_legacy1075_rejection.json)与[后续队列](evidence/round151_progress_and_queue.json)。

第152轮完成7个新来源和DREAMS条款复核，新增合格记录0条。新下载的1165与1002分别只有95和972个监督窗口，均不通过v2。ASPEN官方发布缺配套PSG和事件标注；七份头文件另发现内部编号及文件大小问题，未计入。见[来源证据](evidence/round152_training_v2_source_reviews.json)、[候选结果与队列](evidence/round152_progress_and_queue.json)。

后续候选可运行 `python dataset/scripts/inspect_candidate_training_quality.py --receipt CANDIDATE.json --plan PLAN.npz --output REVIEW.json`。该[只读筛选脚本](../../scripts/inspect_candidate_training_quality.py)核对真实计划与固定策略，输出定量结果；定量通过仍需完整去重、模型读取和公开发布验收，不会自动修改实验清单。

第153轮逐个核查16个GitHub来源，新增合格记录0条。其中5个仓库的25个AP01–AP05导出对象分别与同一既有版本的Git内容哈希一致，且缺腹部通道；APSAA、UCDDB、SHHS、Sleep-EDF的代码入口不重复计数。新完成1055记录只有994个监督窗口（9940秒独立监督时长），不通过v2。见[来源核查](evidence/round153_training_v2_source_reviews.json)、[重复对象证据](evidence/round153_AP_export_duplicate_review.json)与[候选进度](evidence/round153_progress_and_queue.json)。

第154轮逐个核查16个GitHub来源：5个仓库重复既有AP导出，另2个仓库互相重复另一版本的25个导出文件；两组均缺腹部通道。另有2个仓库的“2000条记录”只是代码生成的界面元数据。下一批7条候选的45个原始文件现已全部下载并完成原生检查，全部未通过v2；最后的993仅660个监督窗口、6600秒独立监督时长。当前仍为1093条，GitHub待查入口209个，继续搜索论文和机构数据。见[来源核查](evidence/round154_training_v2_source_reviews.json)、[重复对象证据](evidence/round154_AP_export_duplicate_review.json)与[整批最终结果](evidence/round154_progress_and_queue.json)。

第155轮核查16个GitHub入口及2篇原始论文。四个HST教程仓库的108个Git对象完全相同；逐份读取其中15份EDF头信息，全部缺腹部通道，不能计为60条新记录。另一个仓库的三个HDF5路径指向同一个96字节截断文件。ApneaEye论文的261条临床记录仅限获授权研究团队访问；雷达60人数据的公开字段仍未建立气流和血氧通道。新增准入0条，保持1093条，GitHub待查193个。见[逐项核查](evidence/round155_training_v2_source_reviews.json)、[15份原生通道检查](evidence/round155_HST_native_header_review.json)和[重复对象证据](evidence/round155_repository_duplicate_review.json)。

第156轮核查20个GitHub入口和2篇论文，新增准入0条。三个论文目录仓库的6个文件完全相同，两个书目目录也互相重复；六个NSRR仓库是下载客户端，未提供新原始记录。UNC季节性研究的6851例是论文分析规模，未建立公开原始波形下载；CASTLE试验需要专门的数据申请和协议。当前仍为1093条，GitHub待查173个。见[逐项来源证据](evidence/round156_training_v2_source_reviews.json)、[重复目录核查](evidence/round156_repository_duplicate_review.json)和[后续工作清单](evidence/round156_progress_and_queue.json)。

第157轮核查20个GitHub入口，新增准入0条。实际解码3个MAT和4个NPZ，检查1个EDF文件头及1个ZIP目录；四个NPZ只有ECG和分钟标签，EDF缺少血氧、胸带和腹带，HuGCDN示例也不具备所需四通道。另核验一份论文补充图PDF，未将图片或研究人数计为原始记录。当前仍为1093条，GitHub待查153个。见[逐项来源核查](evidence/round157_training_v2_source_reviews.json)、[实际文件结构](evidence/round157_native_source_object_review.json)、[重复仓库核查](evidence/round157_repository_duplicate_review.json)和[后续工作清单](evidence/round157_progress_and_queue.json)。

第158轮重新读取278条PSG-Audio的哈希绑定信号和标签掩码，逐条复现旧窗口计数。274条未准入记录中，233条即使仅将气流换成理想信号也仍无法达标；其余41条已检查实际热敏气流，其中0条全程恒定、0条缺少完整明确热敏通道、41条待进一步核验。另核查20个仓库和1项正在招募的研究方案，未新增准入。当前仍为1093条，GitHub待查133个。见[逐通道复算](evidence/round158_psgaudio_channel_feasibility.json)、[真实热敏信号检查](evidence/round158_psgaudio_thermal_screen.json)、[来源核查](evidence/round158_training_v2_source_reviews.json)和[后续工作清单](evidence/round158_progress_and_queue.json)。

第159轮将41条备用气流线索筛为15条真实热敏恢复候选：均通过固定训练质量门槛、完整原始文件校验及实际CURRENT检查，合计27,185个监督窗/75.51h。波形去重仍在进行；**未新增正式准入，总数仍1093条**。这些是同一原始记录的传感器适配，不另计新采集。见[逐条恢复核验](evidence/round159_thermal_recovery_review.md)和[运行工作清单](evidence/round159_progress_and_queue.json)。

第160轮修复了备用传感器适配共用缓存路径的问题：14条旧鼻压力缓存按原SHA256恢复，热敏适配改为独立缓存，并以真实双传感器记录验证不可互相覆盖。新去重批次全部1630个参照表示哈希预检查通过，正在重跑完整比较；正式清单仍1093条。见[修复及实测结果](evidence/round160_cache_isolation_fix.md)。

第161轮15条原未达标PSG-Audio记录的实测热敏适配通过完整核验；当前1,108条，367条未入选，距目标892条。见[逐项结果](evidence/round161_thermal_admission.md)。原始采集总数没有因多传感器表示增加。

第162轮核查20个GitHub入口和2份论文公开数据，新增准入0条。完整下载并校验的TURKAPNE文件是12,715人的临床汇总表；另一ZIP中的754,238行是既有队列的睡眠分期/CAP等注释，没有目标波形或呼吸事件。另确认一个41文件仓库与既有版本完全相同。Dreem两个官方压缩包约58GB已在服务器下载，计划逐份检查81个真实HDF，尚未作为实验准入。当前仍为1,108条，待查GitHub入口113个。见[逐项来源核查](evidence/round162_training_v2_source_reviews.json)、[完整附件结构核查](evidence/round162_primary_original_schema_review.json)、[重复对象证据](evidence/round162_repository_duplicate_review.json)与[实际下载状态快照](evidence/round162_dreem_acquisition_status.json)。

第163轮逐条读取DCSM全部255份完整分期标签和255份EDF文件头，255份头信息具备目标四通道；配套标签只有睡眠分期，不能当呼吸事件阴性标签。此轮未读取EDF内嵌注释正文，不将单份旧试点结论外推到其余254份。另核查5个新论文/官方来源，并完整校验一个代码RAR和其中4个示例信号文件；它们均未提供新的合格PSG。当前仍为1,108条，Dreem完整下载继续。见[逐项来源](evidence/round163_training_v2_source_reviews.json)、[255份标签与文件头证据](evidence/round163_dcsm_all255_label_header_review.json)、[代码附件示例结构](evidence/round163_ecg_code_native_example_review.json)和[后续清单](evidence/round163_progress_and_queue.json)。

第164轮逐条核查20个GitHub仓库，完整校验26份文档/代码和47个数据文件；7个仓库的178个AP导出文件中177个与既有版本完全相同，另1个未判重复。两套各8,800窗口的NumPy文件仍只有AP01–AP05三通道，另有一份8,800窗标签全为Normal的CSV及随机生成生命体征示例，均不准入。当前仍为1,108条，待查GitHub入口93个。Dreem一包因短响应中断，已保留原字节并启动严格Range续传，另一包继续下载；两包均须完成官方校验和全部HDF审查。见[逐项结论](evidence/round164_training_v2_source_reviews.json)、[数据对象去重](evidence/round164_AP_export_duplicate_review.json)、[47文件结构](evidence/round164_complete_payload_schema_review.json)、[下载状态](evidence/round164_dreem_transport_resume_status.json)及[后续清单](evidence/round164_progress_and_queue.json)。

第165轮补查Sentec全部110份完整XLSX：107份含时间样本、3份只有表头，共3,583,358行；逐行时间为1Hz，但均缺Flow/Thor/Abdo和呼吸事件标注，零准入。另核查一篇新预印本，公开的是既有队列的衍生结果。DCSM剩余254份完整EDF已启动下载和内嵌注释检查，复用了此前1份完整试点；Dreem两包也继续下载。未完成的文件尚不计数，当前仍为1,108/2,000条。见[来源结论](evidence/round165_training_v2_source_reviews.json)、[110文件和完整时间列证据](evidence/round165_sentec_all110_schema_time_review.json)、[DCSM实际任务](evidence/round165_dcsm_full_edf_acquisition.json)、[Dreem状态](evidence/round165_dreem_live_snapshot.json)与[后续清单](evidence/round165_progress_and_queue.json)。

第166轮核查20个GitHub仓库和3份论文配套发布：125份AP导出文件与既有版本完全相同；另检查52个文件路径（含重复CSV、2份LFS指针和1份编码修复README）及3份完整官方附件，未发现新的合格原始记录。DCSM新增4份完整EDF的603条注释均为睡眠分期，与对应时间轴一致；加上既有试点，目前完整注释检查覆盖5/255份，不能据此外推剩余文件。Dreem及DCSM下载继续运行，当前计数仍为1,108/2,000。见[逐来源结论](evidence/round166_training_v2_source_reviews.json)、[哈希和重复证据](evidence/round166_github_integrity_and_duplicate_review.json)、[文件结构](evidence/round166_github_payload_review.json)、[论文附件](evidence/round166_primary_payload_review.json)、[完整EDF范围](evidence/round166_acquisition_scope.json)及[后续清单](evidence/round166_progress_and_queue.json)。

第167轮核查20个GitHub来源及1个Hugging Face发布：DOSED两个完整HDF5试点各为6分钟双通道EEG与纺锤波标注，六个分支的12条路径重复这两个文件；Hugging Face全部32个数据JSON和README已校验，实际为既有队列衍生统计与3条合成演示信号，没有新原始PSG。DCSM又完成4份完整EDF注释检查，当前覆盖9/255份，仍只有睡眠分期；剩余246份继续下载检查，不能据试点外推。当前严格准入1,108/2,000条不变。见[来源结论](evidence/round167_training_v2_source_reviews.json)、[完整文件与去重证据](evidence/round167_github_integrity_and_fixture_review.json)、[Hugging Face文件核查](evidence/round167_huggingface_snapshot_review.json)、[完整EDF范围](evidence/round167_acquisition_scope.json)和[后续清单](evidence/round167_progress_and_queue.json)。

第168轮检查12个GitHub来源和2条论文数据线索，完成300个实际文件的完整字节校验。197个EDF均为既有Sleep-EDF分期标签文件，另有3个ECG文件与官方Apnea-ECG完全一致，均不新增记录；7个分期EDF无法通过严格读取，已单独记录限制。实际特征表缺少原生四通道，另有项目的数据说明标明合成演示，不能按README中的真实数据描述计数。DCSM新增4份完整EDF注释检查，当前覆盖13/255份，仍只有分期标签；剩余242份继续检查。严格准入仍为1,108/2,000条。见[来源结论](evidence/round168_training_v2_source_reviews.json)、[完整文件和去重证据](evidence/round168_github_integrity_and_payload_review.json)、[DCSM检查范围](evidence/round168_acquisition_scope.json)和[后续清单](evidence/round168_progress_and_queue.json)。

第169轮完成此前待查的41个GitHub来源，并检查1个Hugging Face镜像和1条机构数据发布。36条CSV文件路径主要为预测、特征或分组表；10个DOSED分支的20条HDF5路径重复两个已检查EEG试点。五折表同一ID重复出现，不能按行数计原始记录。DREAMS镜像所标示的呼吸暂停压缩包哈希与既有官方包一致，许可文件也未改变，故不新增记录。DCSM新增3份完整EDF注释检查，当前覆盖16/255份，仍只有分期标签；239份继续检查。严格准入仍为1,108/2,000条。见[逐来源结论](evidence/round169_training_v2_source_reviews.json)、[文件与去重证据](evidence/round169_github_integrity_and_payload_review.json)、[镜像核对](evidence/round169_hf_dreams_mirror_review.json)、[完整注释检查范围](evidence/round169_acquisition_scope.json)和[下一步](evidence/round169_progress_and_queue.json)。

第170轮跟进4篇雷达/血氧论文的原始来源，另核查Withings研究的访问条件，新增5项来源结论；3项尚未核实公开原始文件，儿童研究及Withings研究需向作者或数据保管方申请，均未计入。两篇ROSA论文存在队列重叠线索，尚无记录级证明，不能把论文样本数相加。再次确认NEMAR的1,983条是既有PhysioNet2018的994条带标注训练记录和989条无标注测试记录，不能新增计数。DCSM新增3份完整EDF注释检查，当前覆盖19/255份，236份继续检查；本轮完整标注仍只有睡眠分期。严格准入保持1,108/2,000条。见[逐来源结论](evidence/round170_training_v2_source_reviews.json)、[完整文件检查范围](evidence/round170_acquisition_scope.json)和[下一步](evidence/round170_progress_and_queue.json)。

第171轮把ISRUC的核查范围从单条试点扩展到官方全部126个记录目录：完整读取508份标注附件、检查127个REC文件头。254份工作簿的epoch长度与各自REC总时长一致，但没有精确呼吸事件起止时间，不能直接作为当前10秒目标窗口的监督；15份分期文本的1,163个空行保留为未知。另证实一对REC文件头虽不同，完整信号样本完全相同，属于重复容器。原始身份字段和报告未发布。DCSM本轮新增9份完整注释核查，累计覆盖28/255份，227份继续下载检查；尚无新准入，总数仍为1,108/2,000。见[ISRUC逐记录检查](evidence/round171_isruc_complete_annotation_scope.json)、[来源结论](evidence/round171_training_v2_source_reviews.json)、[DCSM范围](evidence/round171_acquisition_scope.json)和[下一步](evidence/round171_progress_and_queue.json)。

Round172: Complete MNC author-release inventory and all890 EDF headers,1009 STA and166 DHC small MAT files checked. Stage tables do not provide respiratory-event intervals; missing labels remain unknown. Eight full CNC files contain four proven duplicate pairs. Remaining embedded annotations in68 EDF candidates need full-body review. DCSM full-body annotation scope now39/255. Interrupted Dreem dodh download resumed from9.43GB; three server workers continue. No new admission:1,108/2,000. [MNC evidence](evidence/round172_mnc_complete_header_label_scope.json), [source decisions](evidence/round172_training_v2_source_reviews.json), [acquisition scope](evidence/round172_acquisition_scope.json), [next steps](evidence/round172_progress_and_queue.json).

第173轮完成全部68份FHC原始EDF的完整标注和时间轴核验（新下载67份，复用1份），共4499条非空标注，未找到人工呼吸事件区间；技术性通道饱和提示不作为血氧下降事件。76份已完整核对的MNC容器中保留前轮确认的4对CNC重复文件，没有新增整容器/整负载哈希重复；这不代表完成受试者或全部波形去重。DCSM完整标注范围增至48/255。新增核查PEEP清醒呼吸力学数据，实际文件缺血氧和睡眠事件标签，不纳入。APSAA当前官方匿名下载仍可用，31条既有私有重建准入保持不变。新增合格记录0条，当前1,108/2,000，三个采集任务继续。[FHC完整证据](evidence/round173_fhc_complete_native_annotation_scope.json)、[来源核查](evidence/round173_training_v2_source_reviews.json)、[采集状态](evidence/round173_acquisition_scope.json)、[后续步骤](evidence/round173_progress_and_queue.json)。

第174轮新增核查3个论文/机构数据入口。完整下载并校验一份约242MB的意识障碍睡眠研究附件，341个成员中全部24个CSV和304个TXT已解析，实际为分类/眼睛状态表及模型，不是新原始PSG；Sleep Lift试验需要委员会审批。另一项吞咽刺激研究查到3个根目录附件，但正常下载均返回错误JSON，尚无合格原件。DCSM完整标注核验推进至55/255，已查部分仍为分期标签。原严格准入1,108条不变，仍缺892条；三个采集进程继续。[附件实际结构](evidence/round174_doc_complete_archive_scope.json)、[逐项来源证据](evidence/round174_training_v2_source_reviews.json)、[采集与时间轴核验](evidence/round174_acquisition_scope.json)、[后续步骤](evidence/round174_progress_and_queue.json)。

第175轮补查2个新来源：一份作者仓库的全部6个文件已下载并逐文件核对Git内容哈希，代码用于临床指标预测CPAP使用，RData正文读取仍有格式问题，未计原始记录；另一份机构论文公开的3页摘要没有原始信号附件，全文需要请求副本。DCSM完整标注核验推进至61/255，新增6条已核查，仍仅见分期标签。严格准入保持1,108条，仍缺892条；三个采集进程继续。[仓库文件核验](evidence/round175_repository_payload_scope.json)、[来源证据](evidence/round175_training_v2_source_reviews.json)、[采集与时间轴核验](evidence/round175_acquisition_scope.json)、[后续步骤](evidence/round175_progress_and_queue.json)。

第176轮核查12个Hugging Face入口和4项论文/项目线索。已完整读取16个小文件及1段音频、检查2份ZIP目录；994份标注的公布哈希与PhysioNet2018官方一致，另核对3087项镜像文件公布哈希，实际下载的3份PH2018文件及4份CAP标注也逐字节一致。5015条问答文本不计原始信号。另发现旧TIDIS官网已成域名出售页，并区分了三个同名ApneaSense项目；瑞士486人研究仅作待查线索。DCSM完整标注检查推进到66/255，新增5条仍仅有分期标签。严格准入1,108条不变，仍缺892条。[HF逐项核查](evidence/round176_hf_source_reviews.json)、[限定范围的重复证据](evidence/round176_hf_duplicate_scope.json)、[论文来源](evidence/round176_training_v2_source_reviews.json)、[下一批10个入口](evidence/round176_hf_discovery_queue.json)、[采集核验](evidence/round176_acquisition_scope.json)、[后续步骤](evidence/round176_progress_and_queue.json)。

第177轮完成上一轮待查的10个Hugging Face入口：完整读取并校验16份文件，另检查4份Parquet页脚。发现RR间期/分期表、六路EEG衍生数据、学生睡眠统计、二维特征表及与睡眠无关的图像关系数据；1个入口需人工审批。Sleep-EDF镜像的197份信号公布哈希与官方一致，两份完整分期标注也匹配，均不增加原始记录。瑞士研究已核实官方项目和完整作者论文，但尚未找到原始信号与事件标注的公开下载。DCSM推进至72/255，本轮新增6条仍只有分期标注。严格准入仍为1,108条，差892条。[逐项文件核查](evidence/round177_hf_source_reviews.json)、[重复检查范围](evidence/round177_hf_duplicate_scope.json)、[论文核查](evidence/round177_training_v2_source_reviews.json)、[采集检查](evidence/round177_acquisition_scope.json)、[后续步骤](evidence/round177_progress_and_queue.json)。

第178轮继续检索论文附件和非GitHub平台，新增核查3项来源。MASS-EX的62份CSV已完整读取并核对哈希，59,317行均为既有MASS队列的睡眠分期及解释标注，未提供原始信号。另一篇论文的公开压缩包含24项规范、字典和代码文件，6份表格已检查结构，不是新采集的PSG。近期PSS研究的原始新队列仍有伦理审批及数据协议条件，直接网页只返回验证页面，未作全文下载声明。DCSM推进至75/255，本轮新增3条仍仅有分期标注。严格准入仍1,108条，差892条。[MASS-EX完整标注核查](evidence/round178_mass_ex_annotation_scope.json)、[规范压缩包核查](evidence/round178_harmonized_schema_archive_scope.json)、[论文来源](evidence/round178_training_v2_source_reviews.json)、[搜索与已有来源对照](evidence/round178_discovery_scope.json)、[采集检查](evidence/round178_acquisition_scope.json)、[后续步骤](evidence/round178_progress_and_queue.json)。

第179轮补查MNC的DHC文件：827个MAT结构头已逐一读取、核对缓存哈希并对应83份通道说明，均声明单通道脑电、眼电、肌电或心电数组；这不是827条原始记录，也不是完整波形质检。另完整解析一个DAT文件，其事件和分期数组均为空；一个大BIN文件只检查了32KB前缀，格式仍待查。新论文中的达州83人队列尚未找到原始信号和事件区间的公开下载，另一个研究涉及已有基线及需申请的KISS，均不计数。DCSM完成80/255，本轮新增5条仅见分期标注。严格准入仍1,108条，差892条。[DHC检查范围](evidence/round179_mnc_dhc_matrix_header_scope.json)、[论文来源核查](evidence/round179_training_v2_source_reviews.json)、[搜索与已有来源对照](evidence/round179_discovery_scope.json)、[采集检查](evidence/round179_acquisition_scope.json)、[后续步骤](evidence/round179_progress_and_queue.json)。

第180轮完整下载并核查一个新的可穿戴呼吸数据包：官方MD5及248个压缩包成员CRC通过，104份原始记录工作簿全部解析。按作者10Hz采样率，每条约8–52分钟，只有三种呼吸带信号和清醒活动标签，缺少所需气流、血氧及手工睡眠呼吸事件，因此不准入。另记录ID列和组别标签问题，修订版本不另计记录。Sleep Revolution新论文明确为封闭数据。DCSM已完成82/255条，随后连接拒绝导致任务停止；其余173条未验证，断点保留，恢复代码完成测试但未启动。目前仅两个Dreem下载任务运行。严格准入仍1,108条，差892条。[完整工作簿检查](evidence/round180_wearable_belt_all_workbooks_scope.json)、[来源核查](evidence/round180_training_v2_source_reviews.json)、[搜索对照](evidence/round180_discovery_scope.json)、[下载故障及恢复条件](evidence/round180_acquisition_scope.json)、[后续步骤](evidence/round180_progress_and_queue.json)。

第181轮从Dreem已下载部分中取出31个完整HDF文件，逐个核对压缩成员CRC、长度、完整哈希，并独立重新读取文件验证内部结构。15个DODO、16个DODH均只有脑电、眼电、肌电或心电通道，事件组为空，不符合当前事件监督要求。加上此前另一试读文件，累计检查32/81，另49个尚未检查，两个整包仍下载中，整包官方MD5待完成。新核查的加拿大睡眠资料库、HypnoLaus和EPISONO均有申请或作者请求要求，不计入目标。DCSM仍停在82/255，保留173条未核查状态及恢复条件。严格准入仍1,108条，差892条。[完整HDF检查范围](evidence/round181_dreem_complete_prefix_scope.json)、[官方来源核查](evidence/round181_training_v2_source_reviews.json)、[多语种搜索对照](evidence/round181_discovery_scope.json)、[下载状态](evidence/round181_acquisition_scope.json)、[后续步骤](evidence/round181_progress_and_queue.json)。

第182轮检索并保存569个不同DOI的公开元数据，建立后续逐条核查队列；这些是检索线索，不是569个已验证数据集。补齐9条既有来源的DOI或版本对应关系，其中一个重复图表发布的7项文件名、大小和官方MD5全部对应。新公开的9人儿科PSG不符合当前成人范围；Split的144人研究明确不公开原始数据；SNE论文的公开原始文件尚未找到，均未计入。两个Dreem整包继续下载，DCSM正常地址本轮超时，未启动恢复任务。严格准入仍1,108条，差892条。[来源核查](evidence/round182_training_v2_source_reviews.json)、[DOI检索队列](evidence/round182_datacite_discovery_and_routing.json)、[旧来源对应关系](evidence/round182_alias_bindings.json)、[下载范围](evidence/round182_acquisition_scope.json)、[后续步骤](evidence/round182_progress_and_queue.json)。

第183轮从现有Dreem下载断点中新取出4个完整HDF文件（共3,127,645,287字节），独立复算完整SHA256、CRC并重读结构；这4个文件仍缺少呼吸四通道，事件组为空，不计入实验数据。累计检查36/81，剩余45个；两个整包仍在下载，官方整包MD5待完成。本轮按通道描述检索到243个不同DOI元数据，补齐9条既有来源对应关系；DAPA-LUNG-HF明确限制访问，LOFT-HF要求批准的数据协议，PPG研究附件为特征表和程序。严格准入仍1,108条，差892条。[新增完整文件检查](evidence/round183_dreem_increment_scope.json)、[来源核查](evidence/round183_training_v2_source_reviews.json)、[检索和来源对应](evidence/round183_channel_discovery_and_aliases.json)、[任务状态](evidence/round183_acquisition_scope.json)、[后续步骤](evidence/round183_progress_and_queue.json)。

第184轮核对了Arzi睡眠学习实验的两个公开压缩包目录及完整说明表，确认其通道表缺胸、腹呼吸信号，刺激标记不能用作呼吸事件标签；56个TXT文件不是56条已验证独立记录，其中还有一对CRC和大小相同的重复候选。另一个高海拔研究明确限制访问。PhysioNet2026虽公开提供元数据，但当前项目尚不满足其培训资质条款，未下载原始数据、未计数。严格准入仍1,108条，差892条。[压缩包与通道证据](evidence/round184_arzi_archive_schema_review.json)、[来源核查](evidence/round184_training_v2_source_reviews.json)、[下载任务状态](evidence/round184_acquisition_scope.json)、[后续步骤](evidence/round184_progress_and_queue.json)。

第185轮完成一个OSF睡眠学习数据集全部30条记录的60份信号头和标记文件校验，确认缺少呼吸四通道，标记为实验刺激；根据文件清单推算的信号长度约0.58–2.23小时，不是有效训练时长。另核对4个附件压缩包目录、1个完整代码包及2个完整统计文件，分别属于影像、代码权重和问卷数据，均不计入原始PSG样本。DCSM正常端点仍拒绝连接，保留断点；两个Dreem下载继续。严格准入仍1,108条，差892条。[逐条信号头核查](evidence/round185_sleep_learning_native_scope.json)、[附件证据](evidence/round185_attachment_inventory_scope.json)、[来源结论](evidence/round185_training_v2_source_reviews.json)、[任务状态](evidence/round185_acquisition_scope.json)、[后续步骤](evidence/round185_progress_and_queue.json)。

第186轮又独立复核4个完整Dreem HDF文件（共3,192,545,923字节），仍缺少呼吸四通道、事件组为空；累计40/81，剩余41个。新增OSF标题检索返回84个不同项目元数据，核查5个来源；其中一项研究的322份原始PSG需要数据协议，另一项公开附件的1,066个DAT已全部解析，确认为频率域EEG功率谱，不能算作原始记录。严格准入仍1,108条，差892条。[新增完整文件复核](evidence/round186_dreem_increment_scope.json)、[频谱附件验证](evidence/round186_spectral_payload_scope.json)、[来源结论](evidence/round186_training_v2_source_reviews.json)、[OSF检索和目录](evidence/round186_osf_discovery_and_manifests.json)、[任务状态](evidence/round186_acquisition_scope.json)、[后续步骤](evidence/round186_progress_and_queue.json)。

第187轮核查6个论文数据项目及11个公开子组件，逐条读取并独立复核 Gamma-Sleep 的93个原始 EDF 头文件，均缺少呼吸四通道。另完整下载和校验28个附件（87,473,772字节），确认其为统计表、脑电/心率分析结果或论文；其中一篇算法论文使用已有 UCDDB，已建立来源对应关系，不重复计数。本轮新增准入0条，严格清单仍1,108条，差892条。[原始头文件结论](evidence/round187_gamma_native_header_scope.json)、[附件内容验证](evidence/round187_attachment_format_scope.json)、[来源与去重结论](evidence/round187_training_v2_source_reviews.json)、[完整目录范围](evidence/round187_primary_manifest_scope.json)、[下载状态](evidence/round187_acquisition_scope.json)、[后续步骤](evidence/round187_progress_and_queue.json)。

第188轮新增核查7个公开来源目录，完整下载并校验9个附件（311,182字节），确认统计表、论文补充说明和分析代码均不能替代原始PSG；其中PSG-Audio介绍文件明确指向已有来源，已归并且不重复计数。另1个候选接口返回404，保留待核查。Dreem新增2条完整文件的结构检查，累计42/81条，均未满足四通道和事件标签要求，余39条待查。DCSM官方地址已恢复并通过文件版本核对，已保留旧进度恢复下载；恢复下载尚不代表新增准入。本轮新增准入0条，严格清单仍1,108条，差892条。检索队列已将755个DOI线索按明确来源和版本关系整理为443组；其中338组仍需核查，不能当作已验证数据集。[原始文件验证](evidence/round188_dreem_increment_scope.json)、[附件验证](evidence/round188_attachment_format_scope.json)、[来源结论](evidence/round188_training_v2_source_reviews.json)、[目录核查范围](evidence/round188_primary_manifest_scope.json)、[线索整理](evidence/round188_metadata_family_routing_scope.json)、[下载状态](evidence/round188_acquisition_scope.json)、[后续步骤](evidence/round188_progress_and_queue.json)。

第189轮独立复核2条新完成的DCSM原始EDF（825段标签均为睡眠分期），累计核查84/255条；另核查3条Dreem完整文件，累计45/81条，均未满足呼吸四通道和事件监督要求。新来源检查包括一份完整临床统计表和全部8个铁路噪声刺激音频头文件，另确认CPAP汇总报告、受限数据和申请制数据不符合本项目范围；补齐2处已有来源的DOI对应关系。可用清单仍1,108条，差892条。三个下载进程实际运行中，工作计划内旧的停止状态和过期重试时间已修正。[DCSM原始标签](evidence/round189_dcsm_native_body_scope.json)、[Dreem文件验证](evidence/round189_dreem_increment_scope.json)、[新来源文件检查](evidence/round189_primary_file_scope.json)、[来源结论](evidence/round189_training_v2_source_reviews.json)、[检索线索归并](evidence/round189_metadata_family_routing_scope.json)、[当前下载状态](evidence/round189_acquisition_scope.json)、[后续步骤](evidence/round189_progress_and_queue.json)。

第190轮新增独立核查6条DCSM完整原始EDF（3,633,221,544字节），743段原始标签均为睡眠分期，累计核查90/255条，未增加事件监督记录。另完整校验8个论文工作簿（205,716字节），内容为病例汇总、临床编码及遗传关联统计；其中7个附件属于同一篇论文，已统一归到一个来源。复查PSG-Audio当前259条暂缓记录：233条即使替换为理想气流也不满足其他通道/标签/时长条件，另26条仍不满足热敏设备失效区间的乐观上界；此前15条可恢复记录已全部入选。本轮准入仍1,108条，差892条，三个下载进程继续运行。[DCSM原始核查](evidence/round190_dcsm_native_body_scope.json)、[PSG-Audio暂缓原因复核](evidence/round190_psg_audio_hold_bounds_reconciliation.json)、[附件验证](evidence/round190_primary_file_scope.json)、[来源结论](evidence/round190_training_v2_source_reviews.json)、[检索归并](evidence/round190_metadata_family_routing_scope.json)、[下载状态](evidence/round190_acquisition_scope.json)、[后续步骤](evidence/round190_progress_and_queue.json)。

第191轮新增独立核查5份DCSM完整原始EDF（2,994,617,120字节），548段标注均为睡眠分期，累计核查95/255份，未增加事件监督记录。另完整校验10个公开附件（4,380,333字节）：鼻减充血研究只有15人临床统计表；K-complex研究提供特征和事件关联表，未包含连续四通道；两份PSG报告附件为词语矩阵与分析代码；一个APSAA发布包为既有数据的派生分析。论文所链接的Kaggle压缩包包含10/500/500行表格，两份500行表的共同字段逐行完全一致，仅新增睡眠分期列，均不是原始信号。本轮新增5项来源核查，训练准入仍1,108条，差892条，三个下载进程继续运行。[原始文件核查](evidence/round191_dcsm_native_body_scope.json)、[附件与表格重复核查](evidence/round191_primary_file_scope.json)、[来源结论](evidence/round191_training_v2_source_reviews.json)、[检索归并](evidence/round191_metadata_family_routing_scope.json)、[下载状态](evidence/round191_acquisition_scope.json)、[后续步骤](evidence/round191_progress_and_queue.json)。

第192轮完成DOD-H整包核验（21,872,016,217字节，独立MD5与官方值一致），重新检查全部25份HDF结构，并独立校验此前未检查的3份完整文件；25份均缺少呼吸四通道且事件组为空，不能加入当前训练。Dreem累计核查48/81份，余33份属于仍在下载的DOD-O。另新增核查3份DCSM完整EDF，504段标签均为睡眠分期，累计98/255份。六个OSF项目的公开目录及全部26个附件完成核查：内容为荟萃分析、设备设计、认知测试和海报；两项目的一张海报完全重复。训练准入仍1,108条，差892条；DOD-O和DCSM两个下载进程继续运行。[DOD-H完整核验](evidence/round192_dodh_completion_scope.json)、[DCSM核查](evidence/round192_dcsm_native_body_scope.json)、[OSF附件与重复核查](evidence/round192_primary_file_scope.json)、[来源结论](evidence/round192_training_v2_source_reviews.json)、[检索队列](evidence/round192_OSF_queue_routing_scope.json)、[下载状态](evidence/round192_acquisition_scope.json)、[后续步骤](evidence/round192_progress_and_queue.json)。

第193轮新增独立核查6份完整DCSM原始EDF（3,838,504,584字节），917段标签全部为分期，累计核查104/255份。另核对6个新来源的官方目录，29个附件完成校验；一份临床资料的7个工作表重复使用同一组60个编号，另一份2,000行CSV仅为15.625秒EEG，均不算原始训练记录。一个来源的4个附件返回404，明确保留为未验证；96份头颅影像仅完成目录核对。严格准入仍1,108条，差892条；DOD-O和DCSM两个下载任务继续运行。[DCSM原始文件](evidence/round193_dcsm_native_body_scope.json)、[附件核查及限制](evidence/round193_primary_file_scope.json)、[编号与时间轴核对](evidence/round193_attachment_identity_and_clock_scope.json)、[来源结论](evidence/round193_training_v2_source_reviews.json)、[检索队列](evidence/round193_metadata_family_routing_scope.json)、[下载状态](evidence/round193_acquisition_scope.json)、[后续步骤](evidence/round193_progress_and_queue.json)。

第194轮新增核查4份DCSM完整EDF（563段标签均为分期）和3份DOD-O完整HDF（缺呼吸四通道、事件组为空），累计分别108/255和Dreem51/81。新发现Harespod高海拔实验数据，5个公开文件全部下载并校验，518个压缩包成员和485个CSV时间轴已核对；370个分段CSV全部精确对应连续数据片段，不能另算原始记录。该来源缺少所需四通道和睡眠呼吸事件标签，最长文件约57.7分钟，未达4小时准入标准。严格准入仍1,108条，差892条；两个下载任务继续运行。[DCSM核查](evidence/round194_dcsm_native_body_scope.json)、[DOD-O核查](evidence/round194_dreem_increment_scope.json)、[Harespod文件](evidence/round194_harespod_file_scope.json)、[时间轴与分段去重](evidence/round194_harespod_clock_and_overlap_scope.json)、[来源结论](evidence/round194_training_v2_source_reviews.json)、[任务状态](evidence/round194_acquisition_scope.json)、[后续步骤](evidence/round194_progress_and_queue.json)。

第195轮新增核查7份完整DCSM EDF，757段标签均为分期，累计115/255份。Mendeley的10个附件全部校验，其中8个为新下载、2个复用既有相同文件；发现唐氏综合征数据与Figshare的2个文件完全相同、另2个Excel的7张表全部单元格一致，按同一来源记录。脑卒中研究的两张31行病例表也在共有字段上完全重合，不能重复计数；其余附件为病例汇总或TriNetX统计报告。Dryad婴儿术后呼吸数据和Borealis八分钟儿科数据不符合当前成人整夜准入，后者原始信号受限，均未下载原始数据。严格准入仍1,108条，差892条；DataCite待核查来源族剩291项。[原始EDF](evidence/round195_dcsm_native_body_scope.json)、[附件与访问范围](evidence/round195_primary_file_scope.json)、[跨平台与表格去重](evidence/round195_native_table_overlap_scope.json)、[来源结论](evidence/round195_training_v2_source_reviews.json)、[候选队列](evidence/round195_metadata_family_routing_scope.json)、[任务状态](evidence/round195_acquisition_scope.json)、[后续步骤](evidence/round195_progress_and_queue.json)。

第196轮新增核查4份完整DCSM EDF，420段标签均为分期，累计119/255份；另核查1份DOD-O HDF，缺少所需呼吸四通道且事件组为空，Dreem累计52/81份。URBANOME公开ZIP已完整校验，内部9份工作簿、19张表实际为睡眠问卷和变量字典；项目计划提到将来开放PSG，不能据此计入原始数据。另两项论文来源分别为受限访问和需向作者申请，均未下载受限原始数据。严格准入仍1,108条，差892条。[原始EDF](evidence/round196_dcsm_native_body_scope.json)、[原始HDF](evidence/round196_dreem_native_body_scope.json)、[问卷原生文件与发布范围](evidence/round196_urbanome_native_scope.json)、[来源结论](evidence/round196_training_v2_source_reviews.json)、[候选队列](evidence/round196_metadata_family_routing_scope.json)、[下载状态](evidence/round196_acquisition_scope.json)、[后续步骤](evidence/round196_progress_and_queue.json)。

第197轮新增核查4份DCSM完整EDF、2份DOD-O完整HDF，累计分别为123/255和54/81份；前者520段新增标签全为分期，后者缺少所需四通道且事件组为空。3份公开论文工作簿、24张表已全部校验并解析：STOP-BANG附件有百万行重复内容和残留直接身份信息，原表及单元格值不转载；另外两份分别为六分钟坐位呼吸实验和176人临床随访汇总，均非整夜事件监督信号。BrainAHI和ApneaWhisper指向既有KISS/PSG-Audio来源，不重复计数。严格准入仍1,108条，差892条；DataCite待核查来源族剩288项。[原始EDF](evidence/round197_dcsm_native_body_scope.json)、[原始HDF](evidence/round197_dreem_native_body_scope.json)、[附件原生核查](evidence/round197_native_workbook_scope.json)、[来源结论](evidence/round197_training_v2_source_reviews.json)、[来源别名核对](evidence/round197_primary_alias_scope.json)、[候选队列](evidence/round197_metadata_family_routing_scope.json)、[下载状态](evidence/round197_acquisition_scope.json)、[后续步骤](evidence/round197_progress_and_queue.json)。

第198轮新增核查5份DCSM完整EDF，累计128/255份，603段新增标注全部是睡眠分期，没有可用呼吸事件标签。完整下载并解析1份HSAT个案CSV和2份COPD论文DOCX附表，均为指标或统计汇总；两份附表按明确的母研究关联归为一个来源，不计作两批原始记录。Dryad两份Word附件仅完成官方清单核对，公开下载失败；IEEE来源同样尚未取得原始文件，均未标为正文验证通过。ScienceDB新来源官方标注受限。严格准入仍1,108条，差892条；DataCite待核查来源族剩282项。[原始EDF](evidence/round198_dcsm_native_body_scope.json)、[附件原生核查](evidence/round198_native_attachment_scope.json)、[来源结论](evidence/round198_training_v2_source_reviews.json)、[候选队列](evidence/round198_metadata_family_routing_scope.json)、[下载状态](evidence/round198_acquisition_scope.json)、[后续步骤](evidence/round198_progress_and_queue.json)。

第199轮新增核查4份DCSM完整EDF和1份DOD-O完整HDF，累计132/255与55/81份；前者新增494段标注全为分期，后者无所需四通道且事件组为空。两个新GitHub来源已溯源：249个HuGCDN文件对象与既有镜像完全相同，25份UCDDB原始REC与官方校验绑定的已有完整文件逐一匹配；转换清单、修正导出和模型权重均不增加记录数。Zenodo论文补充材料为同一清醒呼吸实验的统计结果及流程图，Borealis附件为文献检索策略。严格准入仍1,108条，差892条；DataCite待核查来源族剩281项。[原始EDF](evidence/round199_dcsm_native_body_scope.json)、[原始HDF](evidence/round199_dreem_native_body_scope.json)、[GitHub来源去重](evidence/round199_github_alias_scope.json)、[附件核查](evidence/round199_supplement_scope.json)、[来源结论](evidence/round199_training_v2_source_reviews.json)、[候选队列](evidence/round199_metadata_family_routing_scope.json)、[下载状态](evidence/round199_acquisition_scope.json)、[后续步骤](evidence/round199_progress_and_queue.json)。

第200轮新增核查5份DCSM完整EDF，累计137/255份；新增680段标注均为睡眠分期，不能充当呼吸事件监督。Dreem保持55/81份，固定下载前缀中暂无新的完整成员。论文原文确认23例分析来自既有UCDDB的25例子集，不增加独立采集记录；另一篇完整Word附件只有方法和汇总表，无原始波形与事件文件。207例Medicair研究需向作者申请，另一项临床决策研究未提供公开原始数据清单。严格准入仍1,108条，差892条。[原始EDF核查](evidence/round200_dcsm_native_body_scope.json)、[论文与附件核查](evidence/round200_primary_content_scope.json)、[来源结论](evidence/round200_training_v2_source_reviews.json)、[候选队列](evidence/round200_metadata_family_routing_scope.json)、[下载状态](evidence/round200_acquisition_scope.json)、[后续步骤](evidence/round200_progress_and_queue.json)。

第201轮新增核查4份DCSM完整EDF和1份DOD-O完整HDF，累计141/255与56/81份；前者新增522段标注均为睡眠分期，后者缺少所需四通道且事件组为空。另完整读取8份公开论文附件：手术研究提供汇总表、报告清单与流程图；腹部传感器研究的原始数据需向作者申请，附件仅有汇总统计和文字修改记录；牙科实验为清醒短时测量；印尼学位论文的公开章节没有原始数据清单，具体队列仍待证实。严格准入仍1,108条，差892条。[原始EDF](evidence/round201_dcsm_native_body_scope.json)、[原始HDF](evidence/round201_dreem_native_body_scope.json)、[附件核查](evidence/round201_primary_content_scope.json)、[来源结论](evidence/round201_training_v2_source_reviews.json)、[候选队列](evidence/round201_metadata_family_routing_scope.json)、[下载状态](evidence/round201_acquisition_scope.json)、[后续步骤](evidence/round201_progress_and_queue.json)。

第202轮新增核查4份DCSM完整EDF，累计145/255份；新增439段标注均为睡眠分期，不能充当呼吸事件监督。Dreem保持56/81份。追查了整夜呼吸声音、临床气流、腹部传感器和雷达研究，以及一个GitHub肌电项目：已公开的材料未提供可直接纳入的原始四通道与事件文件。另确认一篇新论文复用已有PSG-Audio；两组论文的队列相似性仅标为疑似关联，未冒充记录级去重。严格准入仍1,108条，差892条。[原始EDF](evidence/round202_dcsm_native_body_scope.json)、[GitHub文件核查](evidence/round202_github_native_content_scope.json)、[论文及来源关联](evidence/round202_primary_content_scope.json)、[来源结论](evidence/round202_training_v2_source_reviews.json)、[候选队列](evidence/round202_metadata_family_routing_scope.json)、[下载状态](evidence/round202_acquisition_scope.json)、[后续步骤](evidence/round202_progress_and_queue.json)。

第203轮又独立核查4份完整DCSM EDF，累计149/255份；850段新增标注仍全部是睡眠分期，未增加事件监督记录。继续核查4个论文数据条目：一个136人BCG库公开了单路床垫信号及事件表，实际检查的两个样本缺少四通道，其中一个按作者采样率换算仅2.19小时，时间字段还存在未解释偏移；另有临床变量工作簿、统计表附件和文件处于保密禁运状态的条目，均未加入训练。Dreem保持56/81份；严格准入仍1,108条，差892条。[EDF核查](evidence/round203_dcsm_native_body_scope.json)、[实际文件与论文](evidence/round203_primary_content_scope.json)、[逐来源结论](evidence/round203_training_v2_source_reviews.json)、[候选队列](evidence/round203_metadata_family_routing_scope.json)、[下载状态](evidence/round203_acquisition_scope.json)、[后续步骤](evidence/round203_progress_and_queue.json)。

第204轮独立核查5份新DCSM EDF和1份Dreem HDF，分别累计154/255与57/81份。新增EDF的652段标注均为睡眠分期；新HDF事件组为空且缺少所需四通道，均未加入训练。另核查5个论文或机构数据来源：一项试验12个附件均需申请；一份完整问卷表有619份回答而非PSG记录；两项Dryad补充材料只有文件清单证据，下载失败，尚未检查原文件；Dresden论文明确原始数据不公开。严格准入仍1,108条，差892条。[EDF核查](evidence/round204_dcsm_native_body_scope.json)、[HDF核查](evidence/round204_dreem_native_body_scope.json)、[原文件与来源证据](evidence/round204_primary_content_scope.json)、[逐来源结论](evidence/round204_training_v2_source_reviews.json)、[候选队列](evidence/round204_metadata_family_routing_scope.json)、[下载状态](evidence/round204_acquisition_scope.json)、[后续步骤](evidence/round204_progress_and_queue.json)。

第205轮独立核查4份新DCSM EDF和1份Dreem HDF，分别累计158/255与58/81份。新增EDF的575段标注均为睡眠分期；新HDF事件组为空且缺少所需四通道，均未加入训练。另检查完整心率数据附件及两篇原始论文：20,167个Oura睡眠心率序列缺少四通道和人工呼吸事件；SleePyPhases完整项目清单及6个文件表明它读取外部PSG，示例CSV是训练日志；POLYMAN教学数据原文件仍不可访问，仅有作者说明，不能视为完成信号验证。严格准入仍1,108条，差892条。[EDF核查](evidence/round205_dcsm_native_body_scope.json)、[HDF核查](evidence/round205_dreem_native_body_scope.json)、[原文件与来源证据](evidence/round205_primary_content_scope.json)、[逐来源结论](evidence/round205_training_v2_source_reviews.json)、[候选队列](evidence/round205_metadata_family_routing_scope.json)、[下载状态](evidence/round205_acquisition_scope.json)、[后续步骤](evidence/round205_progress_and_queue.json)。

第206轮独立核查4份新DCSM EDF，累计162/255份；新增509段标注均为睡眠分期，不能作为呼吸事件负标签。Dreem保持58/81份，本轮固定下载前缀没有新完整成员。另核查6个来源、完整下载并解析6份附件：两项Vivli试验需申请；CARE清单、REVEALS附图及儿童临床工作簿不含所需原始PSG；USRP最新版本虽已公开，但只有225次10秒射频实验，32,850行处理后数据不能计作原始整夜记录。严格准入仍1,108条，差892条。[EDF核查](evidence/round206_dcsm_native_body_scope.json)、[原附件与访问证据](evidence/round206_primary_content_scope.json)、[逐来源结论](evidence/round206_training_v2_source_reviews.json)、[候选队列](evidence/round206_metadata_family_routing_scope.json)、[下载状态](evidence/round206_acquisition_scope.json)、[后续步骤](evidence/round206_progress_and_queue.json)。

第207轮独立核查6份新DCSM EDF和1份Dreem HDF，分别累计168/255与59/81份。新增EDF的752段标注均为分期，新HDF事件组为空且缺少所需四通道，均未准入。补齐单独保存的首份DCSM样本后，168份完整EDF的已验证哈希均不同；这仅是文件内容比较，不代替受试者或既有队列去重。另核查4项新的临床研究：Vigo数据暂不共享，MASOS及Bern数据需向作者申请，房颤居家监测研究也未给出直接原始下载。完整Bern附件为4页字段说明；房颤附件下载返回HTML验证页，未误计为已检查DOCX。严格准入仍1,108条，差892条。[EDF与文件去重](evidence/round207_dcsm_native_body_scope.json)、[HDF核查](evidence/round207_dreem_native_body_scope.json)、[论文和附件证据](evidence/round207_primary_content_scope.json)、[逐来源结论](evidence/round207_training_v2_source_reviews.json)、[候选队列](evidence/round207_metadata_family_routing_scope.json)、[下载状态](evidence/round207_acquisition_scope.json)、[后续步骤](evidence/round207_progress_and_queue.json)。

第208轮新增核查4份完整DCSM EDF和1份Dreem HDF，累计172/255与60/81份；新增490段EDF标注均为分期，HDF事件组为空且缺少目标四通道，均未准入。另核查6项论文/软件/预注册发布：RAVEN与TAA仓库仅有代码，APSAA和Apnea-ECG论文属于既有数据再分析，ICP附件是图表，公开预注册目录没有原始文件。7个完整附件共2,084,320字节，包含20页PDF；未将论文人数或重复版本计入。搜索扩展到非Dataset类型发布，增加1,088个元数据DOI；合并队列现1,843个DOI、1,113个版本家族，其中928个待逐项核查，这些数字不是样本数。严格准入仍1,108条，差892条。[EDF与文件去重](evidence/round208_dcsm_native_body_scope.json)、[HDF](evidence/round208_dreem_native_body_scope.json)、[附件与代码](evidence/round208_primary_content_scope.json)、[逐来源结论](evidence/round208_training_v2_source_reviews.json)、[扩展搜索范围](evidence/round208_non_dataset_discovery_scope.json)、[候选队列](evidence/round208_metadata_family_routing_scope.json)、[下载状态](evidence/round208_acquisition_scope.json)、[后续步骤](evidence/round208_progress_and_queue.json)。

第209轮新增核查5份完整DCSM EDF，累计177/255份；新增430段标注均为分期，文件哈希互不重复仍不代表受试者去重或事件监督准入。Dreem当前60/81份，固定下载前缀内暂未出现下一份完整待检文件。新增核查MODA及HR/SpO₂软件：前者公开纺锤波标注、完整PSG需MASS申请，后者复用ScienceDB19070且只含代码和汇总输出；同时补齐SLF、HPP与ROSA的论文别名。元数据查询剩余6页已读完，合并队列4,349个DOI、2,997个版本家族，2,801个仍待逐项检查，不能当成数据集或样本数。严格准入仍1,108条，差892条。[EDF核查](evidence/round209_dcsm_native_body_scope.json)、[Dreem前缀](evidence/round209_dreem_prefix_scope.json)、[附件和标注证据](evidence/round209_primary_content_scope.json)、[来源与别名](evidence/round209_training_v2_source_reviews.json)、[分页范围](evidence/round209_non_dataset_pagination_scope.json)、[候选队列](evidence/round209_metadata_family_routing_scope.json)、[下载状态](evidence/round209_acquisition_scope.json)、[后续步骤](evidence/round209_progress_and_queue.json)。

第210轮新增核查3份完整DCSM EDF及1份Dreem HDF，累计180/255与61/81份；新增EDF的439段标注均为分期，HDF仍缺目标四通道及呼吸事件。另批量核对40份官方文件清单，其中9项完成进一步内容核查：12份完整附件共10,549,547字节。17份午睡评分表声明的记录时长均为4,904—6,073秒，低于4小时；其余主要是代码、模型、既有数据的派生特征、临床研究论文或小鼠电生理。还有31项只检查了清单，保留待内容核查，未提前判为可用或排除。严格准入仍1,108条，差892条。[EDF](evidence/round210_dcsm_native_body_scope.json)、[HDF](evidence/round210_dreem_native_body_scope.json)、[原生附件内容](evidence/round210_primary_content_scope.json)、[来源结论](evidence/round210_training_v2_source_reviews.json)、[40项清单与31项待检](evidence/round210_provider_manifest_scope.json)、[候选队列](evidence/round210_metadata_family_routing_scope.json)、[下载状态](evidence/round210_acquisition_scope.json)、[后续步骤](evidence/round210_progress_and_queue.json)。

第211轮独立核查4份新完成的DCSM EDF，累计184/255份，新增606段标注仍均为睡眠分期。上一轮剩余31个候选已完成有明确范围的内容或来源核查：51个完整公开文件、56,063,830字节；其中有重复分析包、临床统计表、综述和软件。六个名为H5的示例实际为Git LFS指针；未按记录计数。五篇临床论文仍未确认原始信号入口，保留待核查。Dreem累计61/81份，本轮固定下载前缀没有新的完整文件。严格准入仍1,108条，距目标差892条。[EDF核查](evidence/round211_dcsm_native_body_scope.json)、[附件内容](evidence/round211_primary_content_scope.json)、[逐来源结论](evidence/round211_training_v2_source_reviews.json)、[候选队列](evidence/round211_provider_content_queue_scope.json)、[去重路由](evidence/round211_metadata_family_routing_scope.json)、[下载状态](evidence/round211_acquisition_scope.json)、[后续步骤](evidence/round211_progress_and_queue.json)。

第212轮新增核查5份完整DCSM EDF和1份Dreem HDF，累计189/255与62/81份；新增EDF的722段标注仍全部为睡眠分期，HDF仍缺目标四通道与呼吸事件标签。同时检查8份完整PDF（127页）和2篇论文HTML，新增7个来源结论、补充2篇已有研究的关联论文。AirGo论文承诺的10份PSG目前未找到可访问仓库；OSF预注册公开附件为空、父项目需授权，均保留待查。临床论文人数、窗口与重复研究未计入训练清单。严格准入仍1,108条，距目标差892条。[EDF](evidence/round212_dcsm_native_body_scope.json)、[HDF](evidence/round212_dreem_native_body_scope.json)、[原文与访问检查](evidence/round212_primary_content_scope.json)、[逐来源结论](evidence/round212_training_v2_source_reviews.json)、[来源路由](evidence/round212_metadata_family_routing_scope.json)、[下载状态](evidence/round212_acquisition_scope.json)、[后续步骤](evidence/round212_progress_and_queue.json)。

第213轮新增核查4份完整DCSM EDF和1份Dreem HDF，累计193/255和63/81份。新增EDF的478段标注仍为睡眠分期，HDF仍缺目标四通道及呼吸事件标签。另外取得12份官方附件清单，完整下载并解析其中6个来源的10个文件，内容为临床汇总表、生物标志物数据或论文补充材料；其余6个来源的60个附件链接均返回404，保留待获取状态。同一运动研究的两次发布仅确认发布方清单与校验值一致，尚无完整文件去重证据。本轮没有新增准入记录，严格清单仍为1,108条，距目标892条。[EDF核查](evidence/round213_dcsm_native_body_scope.json)、[HDF核查](evidence/round213_dreem_native_body_scope.json)、[附件与访问证据](evidence/round213_primary_content_scope.json)、[逐来源结论](evidence/round213_training_v2_source_reviews.json)、[来源路由](evidence/round213_metadata_family_routing_scope.json)、[下载状态](evidence/round213_acquisition_scope.json)、[后续队列](evidence/round213_progress_and_queue.json)。

第214轮新增核查4份完整DCSM EDF，累计197/255份；625段新增标注仍为睡眠分期。Dreem保持63/81份，本次固定下载快照中没有新的完整文件。另外取得15份官方来源清单，完整下载并解析12个来源的23个附件；三个不同条目中的STROBE报告检查表已证实文件完全相同。其余为临床汇总表、论文补充图表或代码；两个Zenodo来源明确限制访问，Sleep-EDF嵌入数据也不构成新原始记录。严格准入仍为1,108条，距目标892条。[EDF核查](evidence/round214_dcsm_native_body_scope.json)、[Dreem快照](evidence/round214_dreem_prefix_scope.json)、[完整附件及重复证据](evidence/round214_primary_content_scope.json)、[逐来源结论](evidence/round214_training_v2_source_reviews.json)、[来源路由](evidence/round214_metadata_family_routing_scope.json)、[下载状态](evidence/round214_acquisition_scope.json)、[后续队列](evidence/round214_progress_and_queue.json)。

第215轮新增核查2份完整DCSM EDF，累计199/255份；200段新增标注仍为睡眠分期，Dreem保持63/81份。另外完整检查16个OSF项目的公开文件目录，共57个文件，并下载、校验和解析其中29个文件。内容包括设备电路与代码、研究方案、临床汇总表、儿童肢体运动标注及清醒憋气实验数据，均未建立符合要求的成人四通道与呼吸事件监督组合。OSF待处理线索由70个减至54个。严格准入仍为1,108条，距目标892条。[EDF核查](evidence/round215_dcsm_native_body_scope.json)、[Dreem快照](evidence/round215_dreem_prefix_scope.json)、[文件内容证据](evidence/round215_primary_content_scope.json)、[逐来源结论](evidence/round215_training_v2_source_reviews.json)、[来源路由](evidence/round215_metadata_family_routing_scope.json)、[OSF队列](evidence/round215_OSF_queue_routing_scope.json)、[下载状态](evidence/round215_acquisition_scope.json)、[后续队列](evidence/round215_progress_and_queue.json)。未下载的28个文件仅完成目录核查；PDF解析恢复警告已保留，不把正文提取说成视觉验证。

第216轮：严格训练准入仍为 **1,108 / 2,000**，还差892条。本轮独立核验4条新DCSM完整EDF（2,527,170,076字节、419段睡眠分期），累计203/255；未发现呼吸事件标签。新核验1条DODO完整HDF（641,522,837字节），累计Dreem64/81；缺少所需四通道且事件组为空。全文件哈希比较无新增EDF/HDF重复，但不等于受试者或基线队列去重。另核查18个来源：16个OSF公开文件树共200项，完整读取44个选定附件，发现一对同内容认知综述工作簿；其余156项仅清点。Dryad CPAP依从性工作簿入口返回401/403，Mendeley新来源只有ECG/CPC的发布说明，均未认定原始PSG可用。OSF待核查38项，元数据待核查2,719组，训练目录未变。[本轮证据](evidence/round216_training_v2_source_reviews.json) · [文件及重复检查](evidence/round216_primary_content_scope.json) · [下一步](evidence/round216_progress_and_queue.json)。

第217轮：严格训练准入仍为 **1,108 / 2,000**，还差892条。独立核验4条新DCSM完整EDF（2,467,384,036字节、749段睡眠分期），累计207/255；新核验1条DODO完整HDF（660,155,987字节），Dreem累计65/81。本批仍无可用呼吸事件监督，整文件哈希未见新增重复，尚不代表受试者或基线队列去重。本轮另核查12个来源，完整解析9份论文、学位论文或图像文件；一个OSF模型代码包清点614项，仅完整读取README与结果表。发现已有队列衍生分析、模拟台架、仅论文附件及明确不公开的研究数据，均不录入训练清单。待核查元数据来源2,711组，OSF原84项队列仍有38项；训练目录未变。[来源核查](evidence/round217_training_v2_source_reviews.json) · [文件证据](evidence/round217_primary_content_scope.json) · [后续工作](evidence/round217_progress_and_queue.json)。

第218轮：严格训练准入仍为 **1,108 / 2,000**，还差892条。新独立核验6条DCSM完整EDF（3,432,435,684字节、789段睡眠分期），累计213/255，未发现呼吸事件标注；213个完整文件哈希互异，不等于受试者或基线队列去重完成。Dreem仍为65/81，本轮固定下载前缀没有新完整HDF。新核查ABED论文仓库：完整解析1条约8.5小时的预处理测试记录及事件文件，但原始时钟、来源与基线去重未证实，暂不准入；论文附件11张表为结果、预测和临床汇总，不是新PSG。另排除1条科研资助项目元数据，复核2个已知来源。待核查元数据2,709组；训练目录未变。[来源核查](evidence/round218_training_v2_source_reviews.json) · [测试文件证据](evidence/round218_ABED_native_sample_scope.json) · [后续工作](evidence/round218_progress_and_queue.json)。

第219轮：严格训练准入仍为 **1,108 / 2,000**，还差892条。新核验4条完整DCSM EDF（2,359,187,176字节、619段睡眠分期），累计217/255；新核验1条DODO HDF（747,061,416字节），Dreem累计66/81，仍无所需四通道与呼吸事件标签。清点OSF原队列剩余38个项目的41个公开组件，完整校验34个文件：21个项目仅有综述、检索方案或提取表，17个项目没有公开文件；一个零字节附件单独标记。原84项OSF线索均已归入工作清单，不代表搜索完全部OSF。另核查2篇论文和SomnoDex完整目录存档，未发现可新增准入的原始采集。待核查元数据2,705组，训练目录未变。[来源核查](evidence/round219_training_v2_source_reviews.json) · [OSF文件证据](evidence/round219_OSF_content_scope.json) · [后续工作](evidence/round219_progress_and_queue.json)。

第220轮：严格训练准入仍为 **1,108 / 2,000**，还差892条。新增独立核验6条完整DCSM EDF（3,510,739,524字节、831段睡眠分期），累计223/255，均未提供呼吸事件区间。完整核查6篇论文及1份补充材料（共200页），并验证sleep2vec固定版本的1,027项仓库目录及4个完整文本文件。IDUN需要申请和数据协议，CPS需要认证；NAPS的新增BSWR队列为私有；sleep2vec复用已有队列，公开索引未包含对应原始波形。PhyMask和OSV暂未建立无需申请的原始文件清单，保留待核实。Dreem本轮固定下载前缀没有新完整成员，既有核验数66/81不变。新增5项来源记录，待核查元数据降至2,698组，训练目录未变。[来源核查](evidence/round220_training_v2_source_reviews.json) · [文件证据](evidence/round220_primary_content_scope.json) · [后续工作](evidence/round220_progress_and_queue.json)。

第221轮：严格训练准入仍为 **1,108 / 2,000**，还差892条。新增独立核验4条完整DCSM EDF（2,226,123,556字节、450段睡眠分期），累计227/255；新增1条DODO HDF（586,412,822字节），Dreem累计67/81，仍不具备所需四通道及呼吸事件标签。完整核查4份PDF共38页和1份论文XML，并验证PSG-MAE固定版本全部20个文件：公开内容为代码和处理日志，论文提到的371例Clinical-PSG仍无已核实的原始下载清单。DAPHNet论文确认原始数据需申请及数据协议；NAF论文仅核实出版元数据，全文链接403，保留待查。OSV原始采集论文与已有SleepVST来源关联，不重复计数。另校正上一轮sleep2vec的Git树对象字段说明，记录和准入结论不变。新增3项来源记录，待查元数据2,695组。[来源核查](evidence/round221_training_v2_source_reviews.json) · [文件证据](evidence/round221_primary_content_scope.json) · [后续工作](evidence/round221_progress_and_queue.json)。

第222轮：严格训练准入仍为 **1,108 / 2,000**，还差892条。新增独立核验6条DCSM完整EDF（3,557,827,644字节、661段睡眠分期），累计233/255；新增1条DODO完整HDF（638,019,227字节），Dreem累计68/81，仍无所需四通道及呼吸事件标签。完整核查4份PDF共99页，并下载验证eegFloss的7个单通道EDF和Zenodo归档：7个文件属于同一个约8小时示例，两个版本的信号完全相同，标签为自动分期和伪迹评分，不能做人工呼吸事件监督。HFUT的两篇ROSA论文保留独立来源记录：一篇明确需申请，另一篇提到304例PSG但尚无核实的公开原始清单，不与同名上海研究相加。孕妇PSG论文的83例来自既有MSP，官网现已核实需申请，35例北京数据的公开原件仍待查；ASPEN确认是已有来源。新增4项来源记录，待查元数据2,693组。[来源核查](evidence/round222_training_v2_source_reviews.json) · [文件和时间轴证据](evidence/round222_primary_content_scope.json) · [后续工作](evidence/round222_progress_and_queue.json)。

第223轮：严格训练准入仍为 **1,108 / 2,000**，还差892条。新增完整核验4条DCSM EDF（2,487,753,616字节、422段睡眠分期），累计237/255；Dreem本次固定下载前缀没有新增完整HDF，保持68/81。完整核查2份PDF共43页、2篇文章XML及一个临床补充DOCX：SemPSG和PSG-LLaVA复用已有队列；Kinect睡眠研究和意识障碍睡眠研究均需向作者申请原始数据，公开补充表不含PSG。低氧负荷项目的Zenodo四个文件和GitHub当前16文件目录均为软件。LPSGM的完整126文件归档归入已有来源；四张五折划分CSV不是新增样本。新增5项来源记录，6组元数据关联到已核查来源，仍有2,687组待查。本轮新增准入为0。[来源核查](evidence/round223_training_v2_source_reviews.json) · [原件证据](evidence/round223_primary_content_scope.json) · [后续工作](evidence/round223_progress_and_queue.json)。

第224轮：严格训练准入仍为 **1,108 / 2,000**，还差892条。新增完整核验6条DCSM EDF（3,626,078,964字节、1,106段睡眠分期），累计243/255；新增1条DODO完整HDF（603,137,524字节），Dreem累计69/81，仍缺所需四通道与呼吸事件标签。完整核查13页随访论文、Basel研究XML及3表DOCX补充材料：两项研究的原始数据均需向作者申请，40年随访研究还明确第二、三晚未采集呼吸通道。两项酒精睡眠OSF登记已递归检查公开文件目录（28次响应、5个公开对象），没有文件；旧项目401仍保留未知状态。USU条目是资助记录，附件403未核验；LPSGM CodeOcean已通过提供方元数据归入已有软件来源，胶囊内容403未核验。新增5项来源记录，仍有2,681组元数据待查。本轮新增准入0条。[来源核查](evidence/round224_training_v2_source_reviews.json) · [原件证据](evidence/round224_primary_content_scope.json) · [后续工作](evidence/round224_progress_and_queue.json)。

第225轮：严格训练准入仍为 **1,108 / 2,000**，还差892条。新增完整核验3条DCSM EDF（1,833,805,872字节、347段睡眠分期），累计246/255；Dreem本次固定前缀没有新增完整文件，仍为69/81。完整核查3份PDF共40页、1篇文章XML及Mainz全部文件目录：两篇慢性疲劳研究没有额外数据可提供，Mainz研究需联系作者；Nanfang条目只有元数据，原始波形清单未核实。自助居家PSG论文明确不公开临床数据；Sage附件接口404，保留待查。新增6项来源结论，并把同一Split144研究的两条历史工作记录标明主条目/别名，保留证据；实验清单没有重复计入或删除样本。本轮新增准入0条，仍有2,675组元数据待查。[来源核查](evidence/round225_training_v2_source_reviews.json) · [原件与别名证据](evidence/round225_primary_content_scope.json) · [后续工作](evidence/round225_progress_and_queue.json)。

第226轮：严格训练准入仍为 **1,108 / 2,000**，还差892条。新增完整核验5条DCSM EDF（3,129,003,440字节、557段睡眠分期），累计251/255；另有1条Dreem原始HDF完成独立核验，仍缺所需四通道且事件组为空，累计70/81。完整检查80页SAHERZ论文、SAS-CARE-1文章XML及补充DOCX：SAHERZ当前仓库仅提供论文及其派生文件，SAS-CARE-1原始数据需联系作者，补充材料只有汇总表和图。UBC及Bern入口返回浏览器验证页，Sage补充接口404，均保留访问范围限制。本轮新增4项来源结论，新增准入0条，仍有2,671组元数据待查。[来源核查](evidence/round226_training_v2_source_reviews.json) · [原件证据](evidence/round226_primary_content_scope.json) · [后续工作](evidence/round226_progress_and_queue.json)。

第227轮：严格训练准入仍为 **1,108 / 2,000**，还差892条。DCSM最后4条完整EDF已独立核验，全部255条原始记录（153,153,763,380字节）及34,362段原生标注检查完成，标注均为睡眠分期，不能加入呼吸事件监督训练。新增检查Cardiff关系学习论文附带的16个压缩包目录及全部32份原生头文件/标记文件，缺少所需呼吸四通道；关联8份补充文件为行为表和绘图代码。其中一份头文件指向的文件名与包内名称不符，保留对应关系未确认。Dreem累计70/81，本轮固定下载片段没有新增完整记录；后台仅DODO下载继续。新增准入0条，仍有2,671组元数据待查。[来源核查](evidence/round227_training_v2_source_reviews.json) · [DCSM完成证据](evidence/round227_dcsm_completion_scope.json) · [后续工作](evidence/round227_progress_and_queue.json)。

第228轮：严格训练准入仍为 **1,108 / 2,000**，还差892条。新增完整核验1条Dreem原始HDF（667,937,530字节），缺少所需四通道且事件组为空，累计71/81。两项论文附带临床数据分别有142行和183行，但只含AHI、事件总数及临床指标；完整检查14份附件后，未发现连续四通道波形或事件起止时间，因此不计入样本。另完整读取108页Marburg论文并核查全部文件清单，当前仅提供论文及派生文件；Berlin入口为浏览器验证页，保留未验证状态。新增4项来源结论并补强1项既有调查数据结论，新增准入0条，仍有2,669组元数据待查。[来源核查](evidence/round228_training_v2_source_reviews.json) · [原件证据](evidence/round228_primary_content_scope.json) · [后续工作](evidence/round228_progress_and_queue.json)。

第229轮：严格训练准入仍为 **1,108 / 2,000**，还差892条。新增完整核验1条Dreem原始HDF（630,409,533字节），仍缺所需四通道且事件组为空，累计72/81。两个剑桥仓库的完整20页PDF经字节比较完全相同，均为使用既有MESA的分析论文，不构成新队列。OSF呼吸信号质量研究公开归档只有两份方案文本，关联原项目需授权；Mainz完整215页论文及全部4个文件也未附带原始PSG和事件时间表。本轮新增3项来源结论，覆盖4组元数据线索，新增准入0条，仍有2,665组元数据待查。[来源核查](evidence/round229_training_v2_source_reviews.json) · [原件证据](evidence/round229_primary_content_scope.json) · [后续工作](evidence/round229_progress_and_queue.json)。

第230轮：严格训练准入仍为 **1,108 / 2,000**，还差892条。新增完整核验1条Dreem原始HDF（566,947,001字节），仍缺所需四通道和呼吸事件标签，累计73/81。本轮新增4项来源结论：语音辅助OSA研究公开附件只有摘要和海报，两篇分期论文复用Sleep-EDF，Mainz论文库只有论文及其文本、缩略图。全部附件清单和5份完整PDF（106页）已核查，未发现可新增的原始记录。仍有2,661组元数据线索待查。[来源核查](evidence/round230_training_v2_source_reviews.json) · [原件证据](evidence/round230_primary_content_scope.json) · [后续工作](evidence/round230_progress_and_queue.json)。

第231轮：严格训练准入仍为 **1,108 / 2,000**，还差892条。NASA微重力睡眠研究的完整公开元数据确认采集过相关信号，但官方明确说明原始数据受隐私保护、必须申请，当前没有开放原始下载。两项OSF呼吸研究公开归档仅有3份方案文本。另核实两个Dryad子条目属于已检查的发布记录，不新增采集记录。本轮补充3项来源结论和2项既有来源关联，剩余2,656组元数据线索；Dreem保持已核验73/81，本轮无新增原件核验。[来源核查](evidence/round231_training_v2_source_reviews.json) · [公开原件证据](evidence/round231_primary_content_scope.json) · [后续工作](evidence/round231_progress_and_queue.json)。

第232轮：严格训练准入仍为 **1,108 / 2,000**，还差892条。新增完整核验1条Dreem原始HDF（738,267,356字节），仍缺四通道和呼吸事件标签，累计74/81。AttenCRF-U原始临床数据须向作者申请；ABOSA附件是软件及说明，使用者需自行提供血氧信号。GitHub两次搜索共19项结果，18项已登记，更新了其中一个需NSRR授权的数据处理项目的证据；新核查一个Coswara咳嗽分类项目。新增3项来源结论、更新1项已有来源、0条准入；剩余2,655组元数据线索。[来源核查](evidence/round232_training_v2_source_reviews.json) · [原件证据](evidence/round232_primary_content_scope.json) · [后续工作](evidence/round232_progress_and_queue.json)。

<details>
<summary>历史技术验收记录（未应用新4h/80%/80%门槛）</summary>

# 2,000条事件监督记录工作清单

**目标尚未完成：1,475 / 2,000 条，缺 525 条。** 新增旧版 PSG-Audio 原始记录 00001077-100507：5 个分段 EDF 与原始 RML 完整校验，四通道、连续时间轴、人工事件、实际 CURRENT、全部登记 MESA/MrOS 与既有公开记录去重、最终 CPU 读取和 2 个 LFS 对象独立回读均通过。保留 1,020 个输入窗口、973 个监督窗口（58 阳性、915 阴性），47 个 unknown 不进入损失，只计 1 条原始采集。本轮另核查 8 个 GitHub 仓库和 10 份完整文本，无其他合格记录新增；模型、统计特征表、设备自动事件与既有队列重复入口均未计数。worklist 共 945 条来源或别名，余 253 个仓库待查；后续 6 条旧版候选继续下载和验证，4 条人工事件来源不足保持 HOLD。见[新实验批次](../../experiment_ready/event2000_psgaudio_legacy_b007/README.md)、[当前队列](evidence/round148_progress_and_queue.json)、[逐仓库核查](evidence/github_round148_source_reviews.json)。

用户于2026-11-30明确目标为至少2,000条可做呼吸事件监督的原始记录。窗口、评分版本、镜像、重复容器及只有信号的记录均不计数。当前已发布并完成回读1475条，距目标还差525条；信号推理1613条另记。

用户同日进一步明确：只计无需申请即可公开下载的数据。CFS、CHAT等需要申请或研究授权的来源即使服务器已有副本，也不计入目标。公开网页本身不证明原件公开，作者直接公开的原件仍须逐项检查可下载性、使用及发布条款和全部技术准入条件。见[范围确认](evidence/user_source_scope_confirmation.json)。

最新正式增量：[event2000_psgaudio_legacy_b007](../../experiment_ready/event2000_psgaudio_legacy_b007/README.md)，1条原始记录、973个监督窗口，全部2个Git LFS对象独立回读SHA256通过。其余候选继续核验，下载或候选PASS不增加目标数。

[state.json](state.json)统计已发布准入批次，[worklist.jsonl](worklist.jsonl)记录待审来源、优先级和处理状态。本目录的来源候选均不代表实验准入；新下载和暂存适配数据放在采集工作区，只有通过逐条核查的数据才进入 `experiment_ready`。

执行顺序：当前官方来源/条款与文件清单 → 最小配对原件下载 → 四导和完整信号解码 → 原生标签时间轴 → CURRENT窗口和unknown规则 → 全记录扩展 → 文件/波形去重 → 实际模型接口验证 → 按许可发布及回读／独立重建。某来源不满足条件则记录具体证据和HOLD原因，继续下一个来源，不把候选规模写成已完成数量。

PhysioNet2018、PSG-Audio和APSAA当前发布的原始记录已逐条核查完毕。COVISLEEP的37份含EDF注释通道原件已全部完整读取并独立复核，107,973条TAL只有计时信息，配套93份CSV仅含睡眠分期，因此没有事件准入。PhysioNet测试部分没有公开事件真值，不能用于凑监督数量；MESA/MrOS/SHHS既有训练来源不计新增。源访问或许可未解决时不绕过访问控制或发布受限数据。

当前已验证数量为：此前172条 + PhysioNet2018的993条 + PSG-Audio的275条 + APSAA的32条 = **1,472条**，还需528条合格原始记录。PhysioNet2018与PSG-Audio另有13条质量或时间轴HOLD，不能计入。[当前数量核对](evidence/current_primary_source_count_bound.json)和[早期主力来源边界（历史快照）](evidence/selected_source_count_bound.json)均不代表已穷尽所有公开数据。公开网页、论文人数或处理后的表格不增加计数。

使用 `python dataset/scripts/manage_event2000_worklist.py refresh` 从正式批次索引重算进度。达到计数后仍需确认完整性、去重边界和发布状态，不能只凭文件数宣称达标。

恢复获取工作时更新`operational_status.json`为`ACTIVE`并记录新证据；重新执行上述刷新命令。阻塞快照仅在记录数和worklist内容哈希一致时生效，后续来源变更不会被旧状态覆盖。

PhysioNet2018原件逐条通过官方SHA256、全部13导原生校验、呼吸事件区间检查及实际CURRENT数学/CPU验证，再进入去重和正式读取器检查。早期3条记录的[试点证据](evidence/physionet2018_pilot_proof.json)保留历史状态。994条训练原件已全部核查：993条准入，1条因没有合格四通道窗口保留HOLD，见[完整来源核对](evidence/completed_physionet_psgaudio_source_inventory.json)。另对989条测试记录的完整官方文件清单进行了[核查](evidence/physionet2018_test_manifest_audit.json)，未发现其原生事件标签文件，不计入事件监督目标。

MAT与WFDB的睡眠分期导出存在一个200Hz采样点的边界差异；不移动任何原始事件，包含分歧或未定义样本的整秒均设为监督unknown。SpO2采用显式的(1,100]百分比可用范围，排除约0.496%的异常低平台，不插值、不把该值声称为已有文档确认的设备缺失编码。气流传感器类型和逐记录CPAP时段尚未确认，需要显式选择该队列域。

PSG-Audio官方V3清单完成遍历和别名归一化：287个非空EDF记录目录，287个唯一原始RML文件名；2,833个源文件条目归并为2,022个路径/内容对象，811个别名不重复计数，其中93个仅为MD5十六进制大小写差异。287条原件已全部核查，270条事件准入、17条保留质量、时间轴或人工事件来源HOLD；275条信号推理另记。两个同名Flow Patient通道必须使用传感器字段区分；自动清理RML不能充当另一名人工评分者。

APSAA的32条原始记录已全部准入，见[完整来源核对](evidence/completed_apsaa_source_inventory.json)。25条通过严格原生边界检查；7条仅在固定裁掉的尾段发生事件越界，保留原始时间并将截断前缀设为unknown，保留窗口未改变。全部96个私有缓存文件经官方源独立重建后SHA256一致，GitHub只公开清单、代码和证据。该队列是呼吸多导，没有完整PSG的EEG分期/TST参考。

新增52项来源检查没有增加实验准入数，具体范围见[官方附件清单复核](evidence/primary_round57_manifest_reviews.json)和[后续来源复核](evidence/primary_round54_62_source_reviews.json)。其中MPD-DF的50条原始PSG EDF头已逐条读取，全部只有`E1-M2, E2-M2, ECG, Thor`，缺少Flow、SpO2和Abdo；未下载完整波形，也未把50个文件当作合格睡眠记录。论文配图、患者汇总表、问卷、已知队列的派生产品和需要申请的来源均未加入experiment_ready。

Wesper的作者公开目录包含174个会话目录和348个CSV，另有3个notebook检查点目录，见[目录清单](evidence/wesper_author_drive_inventory.json)。这不是已确认的174条独立原始记录。两个完整信号/评分试点已通过匿名链接取得并计算SHA256，但只发布胸腹信号推导的`SUM_Flow`，不能直接等同于现有独立气流传感器。临床试点的104个评分区间还超出信号时间范围，缺少可证明的时钟偏移；没有通过拟合标签擅自平移。保留[原件检查证据](evidence/wesper_complete_original_pair_review.json)，全部174个信号CSV的表头及最初两行已逐项读取，初次5个网络失败均在原公开地址补查成功；均只有`SUM_Flow`，没有新增独立气流字段。见[174项结构检查](evidence/wesper_all174_csv_schema_review.json)。这不等于174条完整波形或评分文件已验证，未执行模型准入或波形去重。

后续又完成[52项官方来源与小文件复核](evidence/primary_round68_source_reviews.json)及[DREAM目录链接的9项新来源复核](evidence/dream_linked_primary_source_reviews.json)，共新增60个worklist条目、更新1个已有条目，正式准入仍为1,472条。7个完整小文件通过发布者校验和；SNORES的1,560行是患者临床指标/结局，DREAM的3,646行是元数据，均不是原始波形记录。MASS-EX完整ZIP的62个CSV实际共59,317行分期解释标签，与元数据宣称的59,193行有差异；它依赖另行取得的MASS信号，不增加原始记录计数。未下载或仅检查元数据的文件均在证据中注明，未加入experiment_ready。

最新[18项来源检查](evidence/primary_round82_source_reviews.json)使worklist达到439项来源条目，均不增加原始记录计数。OpenNeuro ds005530的21个睡眠通道表共享同一内容，全部为6路EEG、2路EOG、2路下颌EMG，缺少目标四通道；SleepyBrain1作者说明原始PSG需要提出请求。

DREAMS的12条原始EDF四通道已完成全样本读取，4,058个手工事件区间均在记录内，见[原始信号与标签检查](evidence/dreams_all12_unmodified_native_QC.json)。作者[说明文件核对](evidence/dreams_native_time_definition_review.json)确认事件以EDF起点为零、单位为秒，分期每5秒一个值；9份分期文件多一个末端值，不能拉伸时轴。第8条腹带约55%样本位于ADC量程端点，仍须完整窗口QC。ND3.0许可限制保留，尚未生成CURRENT窗口或进行跨队列波形去重，0条加入experiment_ready。

沿PILLOW目录又完成[10项来源复核](evidence/primary_round87_source_reviews.json)，worklist现为449项来源，正式准入仍为1,472条。三个OpenNeuro来源的全部1,157个通道表均缺少目标呼吸四通道；其中Siefert的39个文件包含34名受试者及5次系统重启产生的分段，不能当作39个独立夜晚。MWT一个完整MAT和Alpha Waves通道表通过发布者MD5，确认检查范围内为脑电/眼电或睁闭眼任务。原始波形、元数据、处理代码和实验记录数量分别记录。

新一轮[16个GitHub来源检查](evidence/github_round100_101_source_reviews.json)使worklist达到465项来源，事件准入仍为1,472条。OpenPolysom全部7份EDF已完整下载并校验Git内容哈希，均缺少SpO₂；ZeitzerLab的3,164行CSV及PLPSG表格为汇总/行为数据，不增加原始记录数。BOAS的[全部128份原始EDF头](evidence/boas_all128_native_EDF_annotation_header_review.json)已逐条读取，均没有内嵌注释通道，769份既有通道/事件元数据内容未变；其分期标签不能充当呼吸事件阴性标签。

新增[24个GitHub来源核查](evidence/github_round102_103_source_reviews.json)，worklist现有489项来源，准入仍为1,472条。重算完整原件哈希后确认3个改名EDF分别就是已计数的UCDDB003、010、022；另一仓库25份TXT与既有HealthSensing原件Git内容标识完全一致。完整读取的EEGLAB样例仅有7个神经电生理通道；1,750份加噪版本不能计为独立采集记录。未检查的搜索命中单独保存在[候选队列](github_discovery_queue.json)，没有加入experiment_ready。

继续完成[13项GitHub来源核查](evidence/github_round104_source_reviews.json)，worklist达到502项来源，仍是1,472条事件准入记录。5份大CSV完整表头均为气流/胸带/SpO₂窗口向量，缺少腹带；另一个完整ZIP内3份pickle由同类三通道窗口构成，已静态检查但未执行。puddingss仓库与已查HealthSensing的整个Git树完全一致，镜像及滑窗行数不增加原始记录计数。

完成[新12项来源检查](evidence/github_round105_source_reviews.json)，worklist共514项来源。PILLOWcase两份完整CSV已验证Git内容哈希：[目录142行实际包含47个顶层数据集条目](evidence/pillowcase_catalog_hierarchy_and_alias_review.json)，其中21个标为公开的来源全部对应既有已核查来源；分组统计行、改名及版本不增加记录数。当前仍为1,472条事件准入记录，尚差528条，未宣称达到目标。

新增[18项候选核查](evidence/github_round106_source_reviews.json)，其中13项与已检查仓库的整个Git树及全部文件标识完全一致。完整读取的MAT附件包含10名受试者的8,415行EEG/ECG特征，缺少呼吸四通道，不按特征行或合成版本计原始记录。worklist现有532项来源，事件准入仍1,472条，待核查GitHub候选90项。

又核查[15项来源](evidence/github_round107_source_reviews.json)：完整下载并验证的EDF示例仅61秒、64路EEG；其余来源为既有队列的分析代码、局部导出或没有原始记录的应用。worklist共547项来源，待核查候选75项；仍是1,472条事件准入原始记录，尚差528条。

完成[16项新来源核查](evidence/github_round108_source_reviews.json)：18份TXT共10,197条注释与MIT-BIH官方ST原件逐条一致，仅为改名导出。其10,043行配套CSV与前17份文本的定位字段对应，但保留无列名附加字段后仍有108行Aux内容不同，[该CSV不能作为新增实验标签](evidence/github_round108_MITBIH_annotation_duplicate_review.json)。另一传感器原件缺胸/腹带，136行COVID/OSA表为临床汇总。worklist共563项来源，事件准入仍1,472条，差528条。

完成[20项新来源核查](evidence/github_round109_source_reviews.json)：KISS的10,253条图像PSG需申请许可；另有Somnotate动物分期软件、既有SleepEDF/ISRUC/HSP/DREAMT别名、单路ECG ROM及传感器看板。逐一核对完整仓库清单和相关读取代码，不把ID列表、模型文件、窗口或局部ECG算作新原始记录。worklist共583项，待核仓库39项；事件准入仍1,472条，差528条。

完成[20项新来源核查](evidence/github_round110_source_reviews.json)：9个仓库的374行生活方式表逐单元格一致；另一个3,000行表仅372种完整行，均无原始四通道和事件时间轴。OMT表实读126行，与文档87人的说法不一致，保留差异；另有合成汇总表、符号序列、授权队列代码和2个空仓库。worklist共603项，待核仓库19项；事件准入仍1,472条，差528条。

完成[余下19个仓库及1个关联来源核查](evidence/github_round111_source_reviews.json)：8份CPAP原件是48.51–179.98秒的压力ADC片段，3份含无效行，缺原生四通道/人工事件；2个Glasgow代码镜像、OpenNeuro同版本树已确认重复。关联HF来源的1,063万行是HR/RR分期特征窗口。worklist共623项，本批待核仓库清零，不代表互联网来源穷尽；事件准入仍1,472条，差528条，COVISLEEP完整读取仍在继续。

继续完成[6项论文、目录及关联发布核查](evidence/primary_round112_source_reviews.json)：婴儿EEG发布的130份通道表均无已建立的呼吸四通道映射；SSP公开仓库21份CSV全部读完，为汇总/特征数据，其完整设备数据需研究者批准；1,000例成人PSG论文需向作者申请。目录中的212人PSG指向已有PSG-Audio。worklist共629项，事件准入仍1,472条，差528条。

[COVISLEEP独立原件复核](evidence/covisleep_independent_original_annotation_audit.json)已覆盖31/37份、12,537,817,642字节：重新验证SHA256/CRC及原生时轴，83,203条TAL只有计时信息。仍缺6份，完整性校验已实际拒绝将本批标为37份完成。独立读取脚本和来源元数据已保存，下载核查继续。另据[Ear-EEG原论文](evidence/ear_sleep_primary_protocol_followup.json)明确其参考为部分神经PSG，不能将未说明辅助通道认定为呼吸四通道。事件准入仍1,472条，差528条。

[COVISLEEP原始注释流已完成全覆盖复核](evidence/covisleep_independent_original_annotation_audit.json)：37份含注释通道的EDF全部完整读取并独立重算SHA256/CRC，共16,252,775,914字节、107,973条TAL，均只有计时信息，没有事件文本。另56份EDF的原生头部无注释通道；配套93份CSV只有睡眠分期。缺少可用于事件监督的原始呼吸事件标签，因此未加入experiment_ready，也未把未标注区段当阴性。事件准入仍1,472条，差528条。

新增排除项：PhysioNet2026挑战赛虽然提供公开Kaggle页面，但其BDSP许可仍含资质要求和禁止分享条款；DREAMT2.2同样要求项目DUA。两者仅记录来源核查，不抓取或向公开仓库重新发布受限原件。

实现位于 `dataset/scripts/`：`download_physionet2018.py`、`audit_physionet2018.py`、`build_physionet2018_candidates.py`、`inventory_psgaudio_scidb.py`、`download_psgaudio_scidb.py`。候选适配器只向experiment_ready以外的路径输出，逐条保存校验回执；其PASS表示候选阶段通过，绝不等价于最终实验准入。

最新运行快照见 [running_progress_snapshot.json](evidence/running_progress_snapshot.json)，这些下载量和候选PASS均不增加正式准入数。MESA/MrOS的5,542条四通道比较缓存已逐条对照原始HDF和既有完整指纹复核；这只说明比较源完整，新增波形去重仍需逐批完成。已有305条公开准入记录的比较包也已传入服务器并逐文件校验，包中只有信号和信号有效掩码，没有标签。新增批次使用不可变记录集合分配，避免后来下载完成的文件改变排序后导致重复计数。

PSG-Audio首夜5个分段EDF与原始RML在绝对起点、每段长度和连续性上完全一致，官方MD5全部通过。热敏气流受原始ChannelFail和ADC饱和排除后最长连续有效段仅52秒，不能产生当前80秒输入窗，因此该通道视图HOLD。同夜鼻压视图已在正式批次准入，只有9个有效输入/监督窗口，并已通过普通Git LFS下载后的[本地正式读取器复核](evidence/local_psgaudio_reader_smoke.json)。热敏和鼻压视图永远只对应一条原始记录。早期[试点证据](evidence/psgaudio_pilot_proof.json)保留历史状态和质量限制；自动清理RML和标为Machine的事件不充当人工金标准。鼻压队列域必须显式选择，不能默认与MESA/MrOS的传感器域一致。

ISRUC官方新下载页链接的原始Google Drive文件已可访问。对subgroupI记录1的REC头和两名评分者XLSX进行检查后，确认试点没有事件起止时刻/持续时间，只有30秒epoch内的事件存在标记；第二评分者表没有呼吸事件代码。它不能确定当前10秒中心窗内连续5秒的真值，不能把整个30秒填成阳性。[原件结构证据](evidence/isruc_original_pilot_schema.json)明确检查范围仅为这一记录。SleepBRL原始发布说明则只提供16路雷达I/Q和睡眠分期，不能当作四通道呼吸事件PSG。

Dreem原始Zenodo ZIP中一个真实OSA HDF成员经完整解压、CRC和SHA256检查后，只含EEG/EOG/EMG-ECG等12路信号，events为空，缺少本项目四通道。此结论限于已检查成员；未校验整个36GB ZIP的官方MD5，也未将其余80个文件声明为已核查。相关HOLD证据见 [dreem_original_HDF_schema_probe.json](evidence/dreem_original_HDF_schema_probe.json)。

完成[4项来源核查（3项新条目、1项既有来源别名）](evidence/primary_round114_source_reviews.json)：Hillyard研究经[DOI与既有证据去重](evidence/round114_rf_alias_reconciliation.json)，确认就是已检查的RF_PSG20；此前20份目录与README、19份信号前缀证明公开导出缺少SpO₂，本次403仅是访问回执；Respi.AI要求合作/DUA。另两项BCG数据为主动屏息实验或缺少PSG金标准的自然睡眠。后者[压缩包目录与代表性表头](evidence/bcg32_zip_inventory_review.json)实核212份BCG、42份心搏间期、53份单胸带数据，不能计为四通道事件记录。worklist现有633项来源，事件准入仍1,472条，尚差528条。

完成[全部5组相同来源URL的条目核对](evidence/exact_source_url_alias_review.json)，包括RF_PSG20、DREAMT、主动屏息数据、深圳50人发布和Health Sensing。重复名称统一关联原来源，保留历史证据，不新增记录；本次为来源级别去重，不替代原始波形去重。事件准入仍1,472条。

补齐[一个此前目录读取失败的候选](evidence/captain_docker_complete_source_followup.json)：完整26,167项Git目录主要是Google Cloud SDK，项目附带501行SpO₂/BPM监测值，只有488个不同时间戳，且存在倒退及143,002秒间断。4份相关原件Git哈希通过，但缺Flow、Thor、Abdo和人工事件真值；已明确排除，不增加事件记录数。


</details>
