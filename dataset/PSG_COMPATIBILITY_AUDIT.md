# PSG通道、重复和当前模型兼容性复核

核验日期：2026-11-29。对象为本批已下载的14个来源，以及项目当前使用的MESA、MrOS、SHHS参照协议。

本文保留适配前的核查状态。随后完成的UCDDB/iSLEEPS专用读取器、精确窗口标签和MESA/MrOS重复筛查，统一见 [experiment_ready/](experiment_ready/README.md)；最新可用清单以该目录的最终准入及逐记录限制为准。

**结论：本批并非全部为完整PSG；184条表示已准备四通道输入和原生标签的试验记录，不表示184条已经能直接进入当前冻结训练。** 新数据中存在已经确认的重复和同源重发布；本批与既有NSRR队列的全量跨库波形去重尚未完成。

## 1. “完整PSG”与“四通道可用”分别判断

本表将EEG、EOG、颏肌EMG、ECG、气流、胸带、腹带、SpO2作为八类核心模态。它是此次审计的操作定义，不表示所有可选导联、整夜有效信号或全部标签均齐全。通道名、完整文件、有效波形、正确时间轴和合适标签分别验收。

| 来源 | 已下载包是否具备八类核心模态 | GitHub实际保存内容与当前任务限制 |
|---|---|---|
| UCDDB，25夜 | 25/25具备；官方资料明确EMG为颏肌 | 原生PSG及配对Holter、25份四导NPZ；旧分期/事件标准，分期起点仍依赖源序列约定 |
| iSLEEPS，100发布记录 | 93份有EEG/EOG/EMG/ECG/气流/胸/腹/血氧；7份缺腹带。只有2份明确标Chin，其余通用EMG名称不能逐例证明部位 | 90份四导波形NPZ及9份仅标签包；未再发布原始多模态EDF。另排除全零、血氧校准问题和重复别名 |
| Respiration insomnia，82记录 | 否；下载包只有鼻压、热敏气流、胸带、腹带、血氧及文本标签 | 70份四导HDF5，其中69份有严格80秒窗口；另1份仅适合带mask输入，12份对齐待核 |
| PSG-IPA，20 PSG | 20/20具备 | 20份去标识原生EDF；其中5例呼吸任务提供四导包。20例不是都做同一呼吸标注任务，500套评分不是500个受试者 |
| OSASUD，30人 | 否；原采集是Level III，无EEG/EOG/颏肌EMG | 30份原生数值HDF5；可做呼吸事件辅助任务，无人工睡眠/TST，不能完成当前人工睡眠辅助AHI流程 |
| MIT-BIH PSG，18记录 | 按本次八类定义不齐；导联随记录不同 | 有脑电等部分PSG信号，但缺当前完整四呼吸导；事件为30秒标注，不能充当精确边界 |
| Apnea-ECG，70 ECG | 否；仅8例另有配对四呼吸导，无完整脑电分期组合 | ECG及呼吸原件、分钟级标签；无TST，分钟阳性不能还原中央10秒事件标签 |
| APNIWAVE，1,011片段 | 否；雷达数据 | 1,009个唯一信号片段；无受试者映射，不适合随机片段拆分后宣称跨人验证 |
| HuGCDN2014-OXI，83记录 | 否；实际下载是RR间期和SpO2 | 5分钟滚动窗及标签；没有原始ECG，窗口与分钟标签的精确对应仍待核 |
| Robin neonatal，19记录（作者报告19婴儿） | 否；没有EEG/EOG/颏肌EMG | 保留全部11通道数值、作者时间轴、事件及mask；新生儿短事件规则、EDF头时间倍率错误，无睡眠/TST；未获跨库身份对照 |
| Pediatric PSG，9记录 | 9/9名义齐全 | 原生多模态数值包；婴儿分期与成人不同，时钟/缺段问题使精确事件及联合任务暂缓 |
| RichSleep，24记录 | 24/24名义齐全 | 原始波形留本地，仓库仅清单/QC；全部分期长度不齐，且无呼吸事件真值 |
| GitHub wearable PPG sleep，2 PSG夜 | 否；有睡眠相关电生理，缺气流/胸腹带和呼吸事件真值 | 原件留本地；同步、身份字段及数据专用许可未解决，未发布波形 |
| GitHub HST，15记录 | 否；家庭呼吸监测，无脑电睡眠/TST | 原件留本地；许可及评分来源待核，不能把REI称为AHI |

iSLEEPS上述93份包括重复和低质量记录，不能等同93份可用完整PSG；颏肌部位明确的2份也不是全部质量验收的替代。逐记录通道名、采样率、恒值检查及源包/发布包区别见[通道覆盖清单](catalog/psg_modality_coverage.json)和[通道审计证据](qc/psg_channel_comparison_audit.json)。

## 2. 与MESA、MrOS、SHHS的主要区别

以下是NSRR官方标准配置，不保证每一个实际EDF都完全符合；仍需逐条读取原始头信息。四导重采样到32Hz不会消除传感器、带宽或评分差异。

| 队列 | 官方气流/胸腹带配置 | 血氧 | 与本批比较时需保留的区别 |
|---|---|---|---|
| MESA | `Flow`是32Hz鼻压，另有32Hz热敏；胸腹32Hz | 1Hz | 有完整睡眠电生理；多族裔社区队列。不能看到Flow名称就认为是热敏 |
| MrOS Visit1 / Visit2 | 鼻压64Hz；热敏及胸腹分别16/32Hz | 1Hz | 老年男性；两次访视有相同受试者，不能按两套独立人群拆分 |
| SHHS | 主要为热敏；SHHS1/SHHS2v3呼吸10Hz，SHHS2v4为8Hz | 1Hz | 社区成人；多访视按人分组，旧分期/呼吸评分及设备版本需记录 |
| UCDDB | 热敏、胸腹8Hz | 存储8Hz | 成人疑似呼吸障碍临床样本；旧R&K分期和原生事件标准 |
| iSLEEPS | 本次派生选`Flow Th`热敏；常见胸腹32Hz，部分EDF已存储成更高频网格 | 常见4Hz，部分导出网格更高 | 缺血性卒中人群；导出采样网格不等于设备原始带宽 |
| Respiration insomnia | 源包同时有鼻压256Hz及热敏32Hz；本次派生选鼻压，胸腹32Hz | 4Hz | 正常睡眠/失眠相关人群；MAT和文本时钟需额外配准 |
| PSG-IPA呼吸任务 | 当前选256Hz鼻压，胸腹32Hz | 4Hz | 同一病例多专家评分，不能混合作为独立病例或默认为一致金标准 |
| OSASUD | 鼻压20Hz，胸腹10Hz | 公开主包为床旁监护1Hz | 原level3采集无脑电；公开包选取ECG/PPG80Hz及呼吸信号，部分信号已由作者标准化 |

睡眠电生理和心电的频率也不同：MESA的EEG/EOG/颏肌/ECG标称256Hz；MrOS的EEG/EOG/颏肌为256Hz、ECG为512Hz。SHHS1的EEG/颏肌/ECG为125Hz、EOG为50Hz；SHHS2v3的ECG升至250Hz，SHHS2v4则分别采用EEG/颏肌128Hz、EOG64Hz、ECG256Hz。上述频率仍以各实际文件头为准。

标准配置来源：[MESA](https://raw.githubusercontent.com/nsrr/mesa-documentation/master/pages/equipment/montage-and-sampling-rate-information.md)、[MrOS1](https://raw.githubusercontent.com/nsrr/mros-documentation/master/pages/equipment-mros1.md)、[MrOS2](https://raw.githubusercontent.com/nsrr/mros-documentation/master/pages/equipment-mros2.md)、[SHHS1](https://raw.githubusercontent.com/nsrr/shhs-documentation/master/pages/10-montage-and-sampling-rate-information-shhs1.md)、[SHHS2](https://raw.githubusercontent.com/nsrr/shhs-documentation/master/pages/11-montage-and-sampling-rate-information-shhs2.md)。本批原生参数绑定在上述逐记录覆盖清单。

标签也不能统一改名后合并：apnea/hypopnea的检测、3%或4%血氧下降、觉醒关联、最短持续时间、睡眠范围及评分者均影响结果。MESA的[官方AHI3A定义](https://sleepdata.org/datasets/mesa/variables/ahi_a0h3a)不能自动赋给新库的原生事件。MrOS的原始XML标签还存在专门的[Hypopnea/Unsure解释](https://raw.githubusercontent.com/nsrr/mros-documentation/master/pages/polysomnography-introduction.md)。新生儿、婴儿数据不能直接套用成人事件与分期规则。

## 3. 当前模型能否直接使用

本次按项目2026-11-29最新范围核查：CURRENT主线是**84,082参数的TimeBase呼吸窗口分类器**，AHI使用相同有效观察范围内的人工睡眠作分母。历史dense事件/睡眠/边界模型是另一条实现；仓库叫SleepFM，不代表当前主线在使用全部PSG模态。

当前输入为`float32 [B,4,2560]`，顺序`Flow, SpO2, Thor, Abdo`，32Hz、80秒上下文、中央`[40,50)`秒目标、10秒步长、两端各裁900秒。整个80秒须四通道均有效且数值有限。Flow/Thor/Abdo按保留记录中四导共同有效的源样本计算`robust95`归一化，不按窗口或标签筛选统计量；SpO2按百分数除100并截断到`[0,1]`。缺导、全零、校准错误和未知标签均不能填成正常。

**已经实测“能进入网络”，尚未确认“可原样接入当前实验”。** UCDDB、iSLEEPS、Respiration insomnia、PSG-IPA、OSASUD各选1条记录、3个代表窗口，共15窗；显式转换接口后，真实模型CPU前向及已有损失函数均得到有限结果。这15窗的标量损失探测使用原生逐秒标签汇总，仅验证数据传递；CURRENT精确32Hz目标另作下述5窗检查。使用的是新鲜初始化，没有加载已训练权重、训练或评估准确率，不能据此声称全库可用或泛化良好。

已实测的接口障碍：

- 当前训练/预测接口要求`(x, scalar_y)`，五库原始字典读取器均不能直接传入；Respiration/OSASUD还使用不同字段，OSASUD需转换float64为float32。
- 当前阳性规则是中央320个采样点中存在连续160个非零标签；不能直接用逐秒标签的`anchor`替代。在PSG-IPA `SN2_Respiration/manual1`的1,377个有效窗口中，两者有2个标签不同。另取5窗使用原生32Hz事件计算精确目标，真实前向/损失通过；仍不代表临床评分定义已统一。
- 现有focal loss不接受未知标签`-1`，必须先按任务剔除或使用明确适配的mask逻辑。源目录清单也不是当前带患者角色、来源哈希、窗口计划和目标哈希的注册表。
- 新原始EDF入口要求明确的热敏气流，鼻压声明会被拒绝。现有HDF入口保留已验证的热敏覆盖修正；其余登记HDF不代表全部已经独立确认传感器类型。
- 本批Respiration/OSASUD的HDF结构不能直接冒充原训练HDF；实测原读取器会拒绝。AHI还要求可信人工睡眠和一致的有效观察范围，不能拿有标签窗口数量作为TST。

| 新数据用途 | 当前结论 |
|---|---|
| UCDDB 25 + iSLEEPS 90 | 四呼吸导最接近现有输入，可优先完成独立新协议适配；仍须重建精确窗口目标、未知标签规则和按人分组注册表 |
| Respiration insomnia 69 | 有严格四导窗口；当前派生Flow是鼻压，需明确鼻压实验协议，或从热敏原件重做适配后验收 |
| PSG-IPA 5个呼吸病例 | 适合单列多评分者一致性/事件试验；需固定评分设置和评分者，处理鼻压输入与原生标签差异 |
| OSASUD 30 | 可做事件辅助实验；缺人工睡眠，不能直接产出当前口径AHI评价 |
| 其余来源 | 依据缺导、标签时间分辨率、人群、时钟或许可问题，保留辅助用途/HOLD，不能凑入主实验样本数 |

因此“184”仍只指25+90+69条原生标签试验输入，不包括PSG-IPA、OSASUD，也不是184份完整PSG或184份CURRENT已准入记录。没有把新资料加入既有训练/测试划分。

详细源代码哈希、实际接口错误、检查范围和CPU结果见[模型兼容性审计](qc/current_model_compatibility_audit.json)及[实测原始证据](qc/current_model_compatibility_cpu_results.json)。

## 4. 已确认的重复与尚未覆盖的范围

| 对象 | 实际证据 | 处理原则 |
|---|---|---|
| iSLEEPS SN15 / SN28 | 完整规范波形及派生输入/标签一致，EDF文件哈希却不同 | 只保留SN15作为输入；SN28作为来源别名 |
| iSLEEPS Figshare / Zenodo | 同一队列镜像/版本；后者补齐3份缺件 | 合并为100发布记录、99种完整波形，不当两个数据集 |
| Apnea-ECG c05 / c06 | 错位80秒后2,793,000个重叠样本完全相同 | 同一来源人组，禁止跨训练/验证拆分 |
| APNIWAVE | 1,011片段中两对信号重复，只有1,009个唯一片段 | 重复片段合并；无患者ID仍无法保证跨人独立 |
| UCDDB PSG / Holter | 同25人的配对模态 | 不是50人 |
| MIT-BIH slp01a/b、slp02a/b | 同源分段记录 | 18记录按16个已知来源人组处理 |
| PSG-IPA | 同20病例的多评分者/多设置重标注，来源于HMC | 不按500套标签增加患者数；今后新增HMC需检查父队列重用 |
| HuGCDN | 相邻5分钟窗共享4分钟 | 同记录整体分组，不能随机窗级拆分 |
| GitHub HST | 8个容器与外置EDF是同一物理信号；其余重写/分段关系未全部解决 | 不将容器和EDF算成不同病例，暂缓不确定部分 |

发布存储层有919个数据文件、894个唯一LFS对象；其差值主要含重复注释等文件，**不能据此推算独立患者数**。

MIT-BIH PSG与Apnea-ECG又进行了跨库ECG筛查：18×70共1,260对记录，3,780个120秒模板进行时移/增益/反相容许的筛查，未发现达到阈值的复用候选；c05/c06阳性对照检出成功。这是有限方法的阴性证据，不能排除未覆盖裁剪、严重非线性变换或同一人的不同夜晚。

对既有队列，已将本批8个来源的**265个原生EDF/REC等信号文件唯一哈希**与**8,020条SHHS原EDF哈希**交叉比较，未发现整文件匹配。SHHS证据为5,474条SHHS1、2,546条SHHS2，来自现行及历史来源清单的并集，不等同当前训练划分。新侧计数包含配对Holter和容器片段，不是265人；排除了ZIP、标签EDF、趋势EDF和派生NPZ/HDF，另外6个来源没有可与原EDF直接相比的同格式文件证据。RichSleep的24个解包EDF已补算全文件SHA256，共6,360,683,136字节。

**MESA、MrOS1、MrOS2在本轮取得的逐原EDF哈希覆盖均为0**，不能声称已完成其跨库波形去重。已有SHHS四导处理缓存或血氧哈希也没有混作原始完整EDF哈希。尚没有三个既有队列与新资料全部波形/身份的完整交叉覆盖：来源国家不同、整文件哈希不同或未检出相似片段，均不能证明没有裁剪、重编码或同人不同夜。MrOS1/2、SHHS1/2的同人访视必须保持同人分组。既有NSRR逐受试者哈希全表只留本地，仓库发布方法、来源摘要哈希和覆盖统计。

MrOS官方还记录了2025年3月替换`aa1510`、`aa1876`、`aa3545`的错误重复导出。既有本地/服务器版本是否包含修复，必须以实际文件版本或校验码核实，本轮未因此自动更换现有实验数据。[官方变更记录](https://raw.githubusercontent.com/nsrr/mros-documentation/master/pages/polysomnography-introduction.md)

去重清单及实际覆盖以[统一重复分组](catalog/unified_duplicate_groups.jsonl)、[跨库去重审计](qc/cross_dataset_duplicate_audit.json)和[MIT/Apnea波形筛查](qc/MITBIH_APNEA_ECG_waveform_overlap_audit.json)为准。本次只核查和补充证据，没有启动训练或变更原实验划分。
