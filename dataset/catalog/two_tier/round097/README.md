# 第 97 批 | PSG-IPA 评分时钟与设备故障记录

**严格新增 0 条，实验记录修复 0 条。** 新增 14 张来源卡，含 13 项可读取材料和 1 项受限研究说明。5 个既有来源补入材料入口。本批 18 个新入口中仅 2 个指向原始信号包，另外 2 个提供处理后的标签或日志，14 个提供论文附件。历史 1,108 条候选仍需终审，完整训练集比对尚未完成。未改变模型、训练门槛或模型评估结果。

## 同一夜为什么有两套时间

[论文](https://doi.org/10.1371/journal.pone.0275530)的[补充评分包](https://pmc-oa-opendata.s3.amazonaws.com/PMC9522290.1/pone.0275530.s005.zip)有 480 个 EDF+ 评分文件。按评分任务、夜编号、人工或半自动模式和评分者关联至 [PhysioNet 版本](https://physionet.org/content/psg-ipa/1.0.0/)，对应的 480 对整文件哈希没有一对相同。[公开说明](https://physionet.org/content/psg-ipa/1.0.0/#description)说明发布时裁剪了开灯前后的记录区间。

其中呼吸和肢动任务共 10 夜、240 对文件。以每夜熄灯时间之差求出偏移，再用开灯时间独立验算。同一夜所有评分者得到同一偏移。不同夜的偏移不能通用。将论文版起止时刻分别减去下表第二列，即可与 PhysioNet 版对应。类型、十进制秒起止和重复次数同时匹配的呼吸事件行从 0 变成 **19,073 / 19,073**，按 32 Hz 换算也完全一致。统计覆盖暂停和低通气七种原标签，未检验其他评分类型的逐项等价性。

| 任务 | 减去秒数 | 已有合格输入窗 / 候选窗 | 四路覆盖 | 已有可监督窗 |
|---|---:|---:|---:|---:|
| 呼吸任务 SN1 | 3180 | 181 / 2141 | 8.45% | 181 |
| 呼吸任务 SN2 | 44760 | 1377 / 1885 | 73.05% | 1,373 |
| 呼吸任务 SN3 | 32160 | 206 / 2177 | 9.46% | 206 |
| 呼吸任务 SN4 | 34770 | 1875 / 2840 | 66.02% | 1,689 |
| 呼吸任务 SN5 | 33810 | 387 / 2474 | 15.64% | 387 |
| 肢动任务 SN1 | 38610 | 1213 / 2459 | 49.33% | 1,210 |
| 肢动任务 SN2 | 58380 | 1180 / 2344 | 50.34% | 1,177 |
| 肢动任务 SN3 | 26520 | 1821 / 2615 | 69.64% | 1,687 |
| 肢动任务 SN4 | 300 | 463 / 2351 | 19.69% | 448 |
| 肢动任务 SN5 | 1110 | 1431 / 2438 | 58.70% | 1,004 |

- 呼吸任务有 11,919 行，含 12 人各自的纯人工与半自动评分。可监督窗沿用[第 90 批](../round090/README.md)的人工参考结果。每夜只计一次。
- 肢动任务有 7,154 行。每夜 24 份专家文件的呼吸事件去掉重复行后完全相同，5 夜合计 298 个不同区间。呼吸标记是固定临床背景，评分者复评的是肢动。另核对的自动文件在 SN2 和 SN5 的精确事件集合与专家文件有差异，SN5 换算成 32 Hz 后仍有差异。自动结果不作为真值。
- 已有读取流程使用 PhysioNet 时钟，并将肢动任务的呼吸标记归为单一背景。此次没有改动既有事件或平移模型输入。仅核对了两个发布版本的评分和已有读入记录。窗口数来自[既有逐记录登记](../../../experiment_ready/additional_v1/all_records.jsonl)，未重新下载十夜原始 PSG。最高输入覆盖 73.05%，没有达到 80% 的夜。

[验证代码](verify_psgipa.py) · [逐对结果](psgipa.json) · [原始信号版本比对](../round066/README.md) · [PSG-IPA 下载说明](../../../partially_compatible/PSG_IPA/README.md)

## 能检验什么采集问题

- [居家手表与额贴](../../../partially_compatible/DC-44ee65720a42/README.md)有 128 个日志块，纳入日期唯一对应 30 人 60 夜。四款手表每人各有一次，每夜两款与额贴同测，每对手表仅 7–13 夜。设备脱落、参考停录和手表数据丢失各有 8、6、5 条，不能确定故障精确时长。退出栏另有一处歧义和一处缺少唯一匹配。
- [相机与额贴](../../../partially_compatible/DC-cbe5a9bc521e/README.md)用两夜独立时钟说明初始偏移和累计漂移的区别。EDF 头与六份分期文件对应，完整 30 秒分期后各剩 4 和 16 秒。只读取指定区段及作者说明，没有读取相机画面或验证整份 ZIP。
- [高密度脑电](../../../partially_compatible/DC-72f7926e430e/README.md)有 3 组异常起止、坏导和分期文件。采集中断与异常峰分开记录。[prefSLEEP-8](../../../partially_compatible/PREFSLEEP_8_ZMAX/README.md)中 4 份 EDF 先右后左，另 4 份先左后右。7,829 段分期有 1,399 个觉醒或伪迹合并标志，无法把它们全部视作掉线。

## 检索及排除

上轮排定的 255 项 DOI 全部查阅注册信息，238 项有摘要，33 项获得额外的公开目录响应，包含空目录。转入材料 3 项，198 项登记限制或缺失证据，54 项属于派生、镜像或无关命中。旧条目筛选没有将缺少描述解释为不存在数据。另做 6 组 Europe PMC 查询，返回 113 项，去重后 96 篇有 DOI 和 PMC 标识，排除历史命中或题名不符后核对 42 份全文 XML。4 组 DataCite 检索返回 254 项、231 个不同 DOI，78 项进入额外题名初筛。检索命中不能与材料来源数相加。

[中国临床睡眠数据库](../../../partially_compatible/CCSD_NANFANG_PSG/README.md)的资料需要研究方案审核，未计入公开原始记录。NEMAR 的两个发布均为既有队列，PSG-IPA 仍须向 PhysioNet 下载评分。MGH 有 1,983 个 BDF 路径，994 张事件表全部位于训练分区，另外 989 条不计监督样本。

| 本批新增材料入口 | 可用范围 |
|---|---|
| [高密度睡眠脑电的坏导与异常时段](../../../partially_compatible/DC-72f7926e430e/README.md) | 高密度 EEG 有坏导名、带时间的异常段和睡眠阶段，可检查缺损处理。没有呼吸事件监督。 |
| [INSPEC 相机与 CGX 额贴的双时钟对照](../../../partially_compatible/DC-cbe5a9bc521e/README.md) | 同一个人两夜同步床旁相机和额头 EEG，有设备时钟漂移和三种自动分期，没有人工呼吸评分。 |
| [居家手表与额贴脑电的分期和采集故障日志](../../../partially_compatible/DC-44ee65720a42/README.md) | 额贴 EEG 与手表同夜分期，附真实脱落和数据丢失原因。只提供分期与采集日志。 |
| [癫痫样放电与呼吸事件的时序研究](../../../partially_compatible/SUPP_PMC12592808/README.md) | 完整个体数据需申请，未取得原始 PSG 和逐事件时序。 |
| [Onera 无线贴片 PSG 临床验证](../../../partially_compatible/SUPP_PMC12048320/README.md) | 可读取补充 PDF，未确认免申请获取逐夜原始配对。与其他 Onera 队列的独立性待查。 |
| [萨里大学老年睡眠非接触监测](../../../partially_compatible/PRIMARY278_SURREY_SOMNOFY/README.md) | 原始数据须向作者申请。可参考双气流采集条件。 |
| [活动计和呼吸感应带估计分期与严重度](../../../partially_compatible/SUPP_PMC8590674/README.md) | 未确认开放原始信号及逐次人工标记。 |
| [PSG 电子病历向 OMOP 标准转换](../../../partially_compatible/SUPP_PMC8007756/README.md) | 临床数据位于内部网络，工作簿不能重建原始信号。 |
| [不宁腿综合征运动刺激前后 PSG](../../../partially_compatible/SUPP_PMC13390924/README.md) | 个体记录需要联系作者，未取得双气流波形或呼吸事件。 |
| [MACS 家庭自装 PSG（美国多中心）](../../../partially_compatible/MACS_SELF_APPLIED_HOME_PSG/README.md) | 完整项目数据需申请，未获得可再利用的人工事件与四路波形。 |
| [吸烟人群睡眠呼吸暂停与通气控制](../../../partially_compatible/SUPP_PMC12320116/README.md) | 公开补充 PDF，原始数据需申请。 |
| [抑郁症睡眠感知与双气流 PSG](../../../partially_compatible/SUPP_PMC13396371/README.md) | 原始数据按申请提供，未确认可下载的逐事件配对。 |
| [下颌运动对照实验室 PSG](../../../partially_compatible/SUPP_PMC6991283/README.md) | 可下载补充 PDF，未确认公开连续波形或评分文件。 |
| [帕金森病脑深部刺激与同步视频 PSG](../../../partially_compatible/SUPP_PMC13771001/README.md) | 作者明确个体资料未公开，未下载视频或临床波形。 |
| [SERVE-HF 自适应伺服通气 PSG 子研究](../../../partially_compatible/SUPP_PMC9787165/README.md) | 研究访问须经审批，不把随访当独立受试者。 |
| [澳大利亚脊髓损伤与下颌前移器](../../../partially_compatible/FIGSHARE_35316904/README.md) | 19 名参与者的病例系列。材料含访视流程、问卷附表和旧版文档，未取得配对波形。 |
| [慢阻肺与睡眠呼吸暂停重叠综合征](../../../partially_compatible/FIGSHARE_5127184/README.md) | 公开附件为按 AHI 分组的表格，不能用于逐窗监督。 |
| [prefSLEEP-8 成人额带双通道脑电与伪迹标记](../../../partially_compatible/PREFSLEEP_8_ZMAX/README.md) | 有双人分期和合并的觉醒或伪迹标志，没有独立呼吸波形和逐次呼吸事件。 |

[检索、版本与全文摘要值](search.json) · [255 项 DOI 核查](sources.json) · [原件与附件校验](receipts.json) · [局部读取范围](ranges.json) · [后续 DOI 队列](datacite_queue.json) · [汇总](SUMMARY.json)

## 复核命令

在本目录运行下列命令，使用 Python 3、requests、numpy 和 openpyxl。全部文件按来源条款使用，运行时不导入发布包内的程序或权重。评分核查读取 PhysioNet 版本的 250 份标注，包含用于区分背景的 10 份自动文件。运行设备核查时保持原始时间，不修改已有模型输入。

    python verify_psgipa.py WORK
    python read_devices.py WORK
    python pref_sleep.py WORK

[设备读取与时间核查](read_devices.py) · [设备结果](devices.json) · [额带程序](pref_sleep.py) · [逐文件统计](pref_sleep.json) · [长期任务](../WORKLIST.md)
