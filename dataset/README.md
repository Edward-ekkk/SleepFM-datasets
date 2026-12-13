<!-- continuous-collection-current -->
# 当前入口：完全符合与部分符合

从[额外数据原件下载总入口](catalog/cloud_archive/downloads/README.md)选择数据源或查找 GitHub 镜像。

[完全符合](fully_compatible/README.md) · [部分符合及历史排除来源](partially_compatible/README.md) · [连续工作清单](catalog/two_tier/WORKLIST.md)

目前 68 个来源已有原件或适配材料，每源单独 README；允许公开的原件放在来源目录的 `data/`，大文件使用 Git LFS。[最新完成的核查批次](catalog/two_tier/round034/README.md)；队列继续下一批。

**2026-12-07 用途排查记录了 12 个已完成当前四通道模型推理的来源，其中 7 个完成过成人呼吸事件对照。** 各来源的可评子集和条件见[逐源可用性清单](catalog/two_tier/usability_audit_20261207/README.md)。

该次排查覆盖 67 个材料来源，包括当时已登记的原件、适配材料及一个公开的呼吸相位派生来源。



**完全符合类尚无最终准入，历史 1,108 条仍为质量候选。** 下方旧阶段结果保留作审计，不能当成本次训练或 AHI 验证已经通过。文件归档、短实验片段和多传感器版本不累计为新增独立睡眠夜。
<!-- /continuous-collection-current -->

# 历史训练质量清单与审计记录

**2026-12-05 AHI ACC 核查更新：** 已完成基准身份、参考定义、时间轴、覆盖与事件合并对照。相同预测更换参考可显著改变 ACC，不能直接把跨中心差值解释为模型泛化下降。[完整核查与 Excel 表](https://github.com/Edward-ekkk/SleepFM-datasets/tree/main/dataset/catalog/event2000/acquisition_robustness/overnight_20261205/ahi_by_night/attribution_20261205)。

> **第252轮更新：最终准入仍为 HOLD。** 1,108条是历史质量清单，当前最终数量及实际剩余数待完整补审。非 GitHub 原论文和机构附件已继续核查，本轮没有新增准入或修复成功。详见 [第252轮来源与路由核查](catalog/event2000/evidence/round252_source_discovery.json) 和 [运行证据](catalog/event2000/evidence/round252_reference_and_runtime.json)；4h/1,440/80%/80%标准及训练读取门禁不变。

> **2026-12-03 当前状态：最终准入暂停。** 1,108条是保留的历史质量清单，当前最终完整验证数量待跨队列补审确定，目标仍为2,000条。`training_ready_v2/admission.json` 为 `HOLD_FINAL_VALIDATION_PENDING`；现有V2读取器应返回 `V2_ADMISSION_NOT_FINAL`，下方历史读取示例不能当作当前训练授权。不要改状态或绕过门禁。

SHHS“仅8,020个原EDF容器哈希”的旧描述仅代表历史阶段；当前已开展8,080参考的波形补审，并保留额外参考及全部MESA/MrOS、公开参考范围，仍未完成全量。历史source-specific读取示例亦不能绕过顶层暂停。

详见公开目录 `catalog/event2000/evidence/round251_validation_hold.json` 与 `round251_reference_and_runtime.json`。

历史上对1,475条逐条复筛得到 **1,108条质量候选，367条未入选**；2,614,494个监督窗口，对应7,262.48小时不重复目标时间。这个差额是当时的质量筛选口径，当前最终准入数量及距2,000条的差额须待完整终审确定。其中15条为原未达标记录的实测热敏气流重新适配，每个原始夜晚仍只计一次。

新标准同时要求：至少4小时有效监督（1,440个10秒窗）、有效四通道窗口覆盖率≥80%、有效输入中的已知标签比例≥80%，且保留原始完整性、人工时轴、去重及读取验证。新生儿不计成人目标，各传感器/人群/治疗域显式分开。

当前入口：[逐记录结果及读取代码](experiment_ready/training_ready_v2/README.md) · [机器可读索引](experiment_ready/EXPERIMENT_INDEX.json) · [来源说明](experiment_ready/datasets/README.md) · [搜索进度](catalog/event2000/README.md)。以下折叠部分是旧技术验收历史，不再用于目标计数。

<details>
<summary>历史技术验收记录（未应用新4h/80%/80%门槛）</summary>

# 数据下载、去重与实验验收清单

公开独立仓库：[SleepFM-datasets](https://github.com/Edward-ekkk/SleepFM-datasets)。按来源查看 [12 个数据集的独立说明](experiment_ready/datasets/README.md)：每页列出准入数量、四通道、时间轴、标签、去重、读取方式与许可；事件监督和仅信号推理分别标明。数据扩展任务当前暂停，正式总索引保持 1,475 条事件记录。

核验日期：2026-11-30。面向本项目 Flow / SpO2 / Thor / Abdo、32 Hz、80秒上下文的数据适配；各库保留原生标签定义。

**本批并非全部为完整PSG，也不能直接合并进现有CURRENT训练。** 当前主线为呼吸窗口分类器，中心[40,50)秒内连续160个阳性采样点才标记阳性；部分已发布读取器提供的是逐秒事件/睡眠字典，两者需要明确转换。逐库通道、与MESA/MrOS/SHHS的差异、去重覆盖和真实模型接口实测见 [PSG与模型兼容性复核](PSG_COMPATIBILITY_AUDIT.md)。

**本轮可直接读取的TimeBase事件实验清单与代码已单独整理在 [experiment_ready/](experiment_ready/README.md)。** 该入口使用精确32Hz窗口目标、修正后的iSLEEPS事件类型与时间边界，并绑定逐记录时钟/信号重复审计。全部事件记录见 [总索引](experiment_ready/ALL_READY_RECORDS.md)，Respiration insomnia/PSG-IPA见 [逐条验收表](experiment_ready/additional_v1/READY_RECORDS.md)，剩余全部来源见 [第三批验收表](experiment_ready/remaining_v1/READY_RECORDS.md)；原生事件标准与人工睡眠/AHI的限制分别记录，不修改原CURRENT实验划分。

此前三个冻结批次已完成 **1,963 个源文件、38.555 GB** 下载；新增来源在服务器独立下载和验证，未通过记录不进入实验清单。检索索引含 **2552 个来源条目**，它们包含镜像、论文版本、代码仓库和非波形数据，不能称作2552个独立可用数据集。原始下载数量也不等于受试者数。

当前总索引含 **1475条事件记录、1613条信号推理记录**，合计3,335,761个推理窗和2,876,163个监督窗（每条记录选一份原生参考）。可再分发载荷已回读校验；APSAA通过官方源独立重建验证，使用私有缓存。详见 [正式总索引](experiment_ready/training_ready_v2/source_technical_index.json)。目标为2,000条事件监督原始记录，目前还差525条；论文及GitHub小数据集扩展搜索继续，核查进度见[工作清单](catalog/event2000/README.md)。各域和标签标准须显式选择。

## 逐库结论

| 数据源 | 本批实读规模 | 可用范围及限制 | 逐记录清单 |
|---|---|---|---|
| [APSAA](https://zenodo.org/records/14096541) | 32条原件全部核查并准入 | 鼻压力四导；人工事件、unknown掩码；无EEG分期/TST；75,443个输入窗、74,260个监督窗；官方源重建至私有缓存 | [25条严格时钟批次](experiment_ready/event2000_apsaa_b001/README.md) / [7条末端边界批次](experiment_ready/event2000_apsaa_b002/README.md) |
| [PSG-Audio](https://doi.org/10.11922/sciencedb.00345) | V3 287条已核查、270条事件准入（275条信号推理）；旧版18个候选中8条准入；合计278条事件、283条推理 | 鼻压力与热敏气流分域四导及原始人工RML事件；无效段和unknown排除；来源分组与波形去重 | [读取代码和批次索引](experiment_ready/training_ready_v2/source_technical_index.json) |
| [PhysioNet2018](https://physionet.org/content/challenge-2018/1.0.0/) | 994条训练原件已核查；993条准入、1条保留HOLD | 四通道和原生WFDB事件；诊断/CPAP混合域，未准入临床AHI/TST | [各批次索引](experiment_ready/training_ready_v2/source_technical_index.json) |
| [UCDDB](https://physionet.org/content/ucddb/1.0.0/) | 25人 / 25夜 | 当前TimeBase原生事件实验25条；分期起点未证实，人工TST/AHI保持HOLD | [最终清单](experiment_ready/READY_RECORDS.md) |
| [iSLEEPS](https://doi.org/10.6084/m9.figshare.29253068.v2) | 100发布记录 / 99不同完整波形 | 当前TimeBase准入88条；7缺腹带、1全零、1血氧单位待核、2信号质量HOLD、1重复别名 | [最终清单](experiment_ready/READY_RECORDS.md) |
| [Respiration insomnia](https://doi.org/10.17632/zt4rgyf5yf.2) | 82记录 | 热敏四导82条信号推理；无独立MAT时钟锚点，监督HOLD | [新验收表](experiment_ready/additional_v1/READY_RECORDS.md) |
| [PSG-IPA](https://doi.org/10.13026/esx0-nw71) | 20 PSG / 12专家 / 500评分集 | 10条事件实验、20条信号推理；压力域与评分参考须显式选取 | [新验收表](experiment_ready/additional_v1/READY_RECORDS.md) |
| [OSASUD](https://doi.org/10.6084/m9.figshare.19214289.v1) | 30人 / 961357秒 | 当前TimeBase事件及信号30条/76,685窗；原生1秒专家标签、鼻压力卒中域；无分期/TST | [完整最终结论](experiment_ready/remaining_v1/inventory_records.jsonl) |
| [MIT-BIH PSG](https://doi.org/10.13026/C23K5S) | 18记录 / 16来源人组 | 当前四导HOLD；17条原生通道/分期/30秒事件代码另读；slp02b源头部校验和不符HOLD | [完整最终结论](experiment_ready/remaining_v1/inventory_records.jsonl) |
| [Apnea-ECG](https://physionet.org/content/apnea-ecg/1.0.0/) | 70 ECG / 8配对呼吸记录 | 当前四导信号8条/17,597窗；事件HOLD；70条原生ECG/分钟标签另读，保留c05/c06同源组 | [完整最终结论](experiment_ready/remaining_v1/inventory_records.jsonl) |
| [APNIWAVE](https://zenodo.org/records/7703322) | 1011片段 / 1009唯一信号 | 当前四导HOLD；1,009唯一雷达片段可原生读取，排除2别名；缺受试者ID | [完整最终结论](experiment_ready/remaining_v1/inventory_records.jsonl) |
| [HuGCDN2014-OXI](https://doi.org/10.17632/cdxs63gdzc.1) | 83记录 / 249 MAT | 当前四导HOLD；83条RR/SpO2可原生读取；滚动cell重叠4分钟，分钟标签配对HOLD | [完整最终结论](experiment_ready/remaining_v1/inventory_records.jsonl) |
| [Robin neonatal](https://zenodo.org/records/7711137) | 19记录 / 作者报告19婴儿 | 当前TimeBase事件19条/19,429窗、信号33,473窗；作者时间轴；小于5秒事件相交中心unknown；无睡眠/TST | [完整最终结论](experiment_ready/remaining_v1/inventory_records.jsonl) |
| [Pediatric PSG](https://zenodo.org/records/23222498) | 9人 / EDF与XDF配对 | 当前四导信号9条/18,573窗；XDF到EDF时钟未证实，事件和睡眠监督HOLD | [完整最终结论](experiment_ready/remaining_v1/inventory_records.jsonl) |
| [RichSleep](https://data.mendeley.com/datasets/35dp3db8yj/1) | 24整夜EDF | 当前四导信号24条/78,795窗；气流类型未确认、无呼吸事件真值，分期长度/起点HOLD | [完整最终结论](experiment_ready/remaining_v1/inventory_records.jsonl) |
| [GitHub wearable PPG sleep](https://github.com/ngahoangvn02/wearable-ppg-sleep-dataset) | 2 PSG夜 + 2测试文件 | HOLD：缺Flow/Thor/Abdo，硬件同步和数据许可未证实；原件不发布 | [完整最终结论](experiment_ready/remaining_v1/inventory_records.jsonl) |
| [GitHub Megawiz HST](https://github.com/peempat/homework-time-series-tutorial) | 15记录 | HOLD：缺Abdo，许可/评分者来源未确认；8个嵌入/外部容器同信号 | [完整最终结论](experiment_ready/remaining_v1/inventory_records.jsonl) |

完整机器可读汇总见 [dataset_summary.json](catalog/dataset_summary.json)，来源筛查见 [2552条检索索引](catalog/discovery_source_index.jsonl)。未下载的候选及限制保留在 [优先清单](catalog/discovery/download_selection_priority.jsonl) 与 [核心队列](catalog/discovery/core_download_selection.jsonl)。已下载后的信号验收结果优先于早期筛查状态。

## GitHub中实际保存的内容

首次发布批次的 [LFS文件清单](catalog/payloads.jsonl) 列出 **919 个数据文件，逻辑体积 9.617 GB**，含SHA256；重名/镜像数据按内容哈希合并存储。`raw/`是已检查并允许保存的来源数据，`derived/`、`processed/`、`prepared/`是实验数据及去标识文件。新增TimeBase窗口计划与精确标签表，以及复用的波形，另列于 [专用数据清单](experiment_ready/payloads.jsonl)，不覆盖原批次校验记录。Respiration insomnia/PSG-IPA新增信号和计划另见 [第二批数据清单](experiment_ready/additional_v1/payloads.jsonl)。剩余来源本轮新增229份数值信号/计划/标签表，逻辑体积1.098 GB，见 [第三批数据清单](experiment_ready/remaining_v1/payloads.jsonl)。

完整原件在采集工作区保留。iSLEEPS原始EDF/XLSX、RichSleep，以及存在身份或许可问题的GitHub原件不在本仓库再分发；仓库中保留其安全验收结论、来源和可恢复下载清单。未经过身份清理的原件不要与`prepared/`中的净化文件混用。

APSAA按作者的学术非商业使用及禁止第三方再分发条款处理：完整官方原包和96个转换信号/计划/标签文件保存在私有缓存，GitHub保存32条清单、冻结读取和重建代码、去重及完整重建哈希证据。两批读取示例均在各自README中；这些数据不是Git LFS对象，使用前须准备对应的私有缓存。

## 读取和校验

本轮UCDDB/iSLEEPS事件实验使用 [新读取器与校验命令](experiment_ready/README.md)。下列逐秒读取示例保留用于历史派生版本复查；旧iSLEEPS映射漏掉的10个低通气子类型及时间数值误差已在新协议中修正，旧NPZ标签没有被静默覆写。

在仓库根目录运行（本批以Python3.13验证；这些依赖需要Python3.11或更高版本）：

```bash
git lfs install
git lfs pull
python -m pip install -r dataset/requirements.txt
python dataset/scripts/verify_release.py
```

`verify_release.py`逐个核对真实数据的大小和SHA256，只有LFS指针的checkout会明确报错。正式实验前先核对许可、原生标签定义和人组划分，再选择一个明确的实验协议。

UCDDB：

```python
import sys
sys.path.insert(0, 'dataset/scripts')
from load_ucddb_windows import load_window
item = load_window('ucddb002', 0, mode='supervised')
assert item['x'].shape == (4, 2560)
assert item['event'].shape == (10,)
```

iSLEEPS（显式选择已分配到同一角色的人组）：

```python
from load_isleeps_windows import ISleepsWindows
ds = ISleepsWindows('dataset/catalog/records_isleeps_combined.jsonl', person_ids=['SN3'])
item = ds[0]
```

Respiration insomnia：

```python
from respiration_insomnia_loader import load_context
item = load_context('normal_01', 0, profile='strict_inference')
assert item['signals'].shape == (4, 2560)
```

`project_supervised`允许显式缺失mask，不能作为原模型“全80秒有效”的输入覆盖率；`strict_inference`只按信号QC选窗。监督窗口数不能作为无偏的TST分母。所有unknown标签保留为-1或明确布尔mask，不补齐为正常/觉醒。

PSG-IPA的80秒入口是 [load_psg_ipa_windows.py](prepared/PSG_IPA/load_psg_ipa_windows.py)，5例共4026个严格窗口；整夜入口是 [load_respiration.py](prepared/PSG_IPA/load_respiration.py)，必须选择`setting`与`scorer_id`。12位评分者针对目标事件重评分，预填临床睡眠分期不代表12套独立分期。自动预填标签不能当作人工金标准。

其他可读取的原生协议数据：

- OSASUD：[事件辅助读取器](scripts/osasud_loader.py) 与 [格式说明](qc/OSASUD/ADAPTER_README.txt)。30人，76685个严格事件窗口；所有睡眠/联合监督mask均为false。发布文件仅含相对时间，来源导出SHA与发布SHA的关系见 [净化映射](catalog/OSASUD_publication_map.jsonl)。
- Robin：[19份数值包](catalog/prepared_neonatal_robin_author_native.jsonl) 与 [作者时间轴读取器](scripts/load_neonatal_robin.py)。全部原始样本保留；作者采样率使时间轴为原EDF头的10倍，不套成人10秒事件规则。
- Pediatric：[9份数值包](catalog/prepared_pediatric_psg9_native.jsonl) 与 [原生读取器](scripts/load_pediatric_psg9_native.py)。4例以常规分期为主、5例以婴儿分期为主，双层标签保留；已知缺失第二段的标签被mask。观察到的0.502秒SyncDelta不是已证明的总时钟误差上界，9例精确联合任务仍为HOLD。

## 已核实的重复和质量问题

- 剩余90条四导记录与当前MESA/MrOS 5,542条、此前227条信号完成筛查，未检出新重复/未决候选；SHHS仅完成52份新EDF与8,020个已有原EDF哈希比较，未作全量波形去重。见 [本轮去重证据](experiment_ready/remaining_v1/evidence/duplicate_report.json)。
- MIT-BIH slp02b四个源头部校验和不符再次重现；保持原文件，本轮原生辅助读取器默认排除。

- iSLEEPS SN15/SN28：全部规范波形及派生输入、标签逐值相同；只保留SN15输入。两个仓库合并补齐的100组资料只计一套来源。
- 本轮与当前登记MESA/MrOS的5,542条四导信号完成筛查，候选补查后未发现新源重叠，重复未决为0；有限模板不排除任意短片段或同人不同夜。MrOS内部发现1组同人跨访视的登记HDF四导完全相同，起因仍需原EDF/来源校验；旧划分未改。详见[完整去重审计](experiment_ready/evidence/mesa_mros_duplicate_screen.json)。
- iSLEEPS SN42/SN57存在未被既有mask排除的持续饱和/裁剪，保持质量HOLD；这与其重复候选已消歧分别记录。
- MIT-BIH slp01a/b、slp02a/b按同人处理；UCD的25 PSG和25 Holter是配对模态。
- Apnea-ECG c05/c06在80秒偏移下2,793,000个重叠样本完全相同；保持同一划分组。
- APNIWAVE 1011片段只有1009个唯一信号，且不提供人组ID。HuGCDN的连续5分钟窗共享4分钟信号，禁止随机窗级拆分。
- 所有已处理EDF/REC/WFDB信号均检查完整payload；恒值、缺导、异常血氧、未知标签、时钟与长度不一致分别记录。单纯存在通道名不能证明有效。
- 各库的完整波形非重复，仍不能证明受试者跨库独立；裁剪、重采样和匿名编号重置需要另行核对。未生成跨库随机混合划分。

## 恢复来源与复现

[download_plan_verified.jsonl](catalog/download_plan_verified.jsonl)固定已完成下载文件的官方URL、大小、SHA256/MD5；这些本地哈希与发布方校验码的来源区别见各QC文件。恢复到另一个有足够空间的工作目录，例如：

```bash
python dataset/scripts/download_public.py --plan dataset/catalog/download_plan_verified.jsonl --root /path/to/local_acquisition --workers 4
```

恢复原件不会自动使HOLD记录变为可用。EDF/XLSX、旧版WFDB、RAR与pickle各自使用明确的解析器；不执行下载的notebook。OSASUD采用静态opcode审计、构造函数白名单和流式数组导出。重采样不会增加原传感器的信息带宽。

所有数据权利归原作者。来源链接、许可和修改范围见 [ATTRIBUTION.md](ATTRIBUTION.md) 以及逐库源清单；APNIWAVE的非商业/相同方式共享条件继续适用。本项目的QC、去标识、重采样和标签适配不代表原作者认可新的实验结论。


</details>
