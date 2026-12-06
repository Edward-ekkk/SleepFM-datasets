<!-- two-tier-current -->
# 历史实验包与当前分类

当前按[完全符合](../fully_compatible/README.md)和[部分符合](../partially_compatible/README.md)阅读。此目录保留已有读取器、逐夜清单和实验材料，未因归档而改变准入。历史质量候选的最终审查仍为 HOLD；具体已经验证的专项评估继续有效。
<!-- /two-tier-current -->

# 当前TimeBase训练质量清单

> **第252轮更新：最终准入仍为 HOLD。** 1,108条是历史质量清单，当前最终数量及实际剩余数待完整补审。非 GitHub 原论文和机构附件已继续核查，本轮没有新增准入或修复成功。详见 [第252轮来源与路由核查](../catalog/event2000/evidence/round252_source_discovery.json) 和 [运行证据](../catalog/event2000/evidence/round252_reference_and_runtime.json)；4h/1,440/80%/80%标准及训练读取门禁不变。

> **2026-12-03 当前状态：最终准入暂停。** 1,108条是保留的历史质量清单，当前最终完整验证数量待跨队列补审确定，目标仍为2,000条。`training_ready_v2/admission.json` 为 `HOLD_FINAL_VALIDATION_PENDING`；现有V2读取器应返回 `V2_ADMISSION_NOT_FINAL`，下方历史读取示例不能当作当前训练授权。不要改状态或绕过门禁。

SHHS“仅8,020个原EDF容器哈希”的旧描述仅代表历史阶段；当前已开展8,080参考的波形补审，并保留额外参考及全部MESA/MrOS、公开参考范围，仍未完成全量。历史source-specific读取示例亦不能绕过顶层暂停。

详见公开目录 `catalog/event2000/evidence/round251_validation_hold.json` 与 `round251_reference_and_runtime.json`。

原1,475条逐条复筛后，当前 **1,108条通过，367条未入选**；2,614,494个监督窗口，对应7,262.48小时不重复目标时间。目标2,000条，仍缺892条。其中15条为原未达标记录的实测热敏气流重新适配，每个原始夜晚仍只计一次。

新标准同时要求：至少4小时有效监督（1,440个10秒窗）、有效四通道窗口覆盖率≥80%、有效输入中的已知标签比例≥80%，且保留原始完整性、人工时轴、去重及读取验证。新生儿不计成人目标，各传感器/人群/治疗域显式分开。

从 [training_ready_v2](training_ready_v2/README.md) 查看清单、逐记录有效时长/窗口数、排除原因和读取入口；[机器索引](EXPERIMENT_INDEX.json)只绑定新清单。[逐数据集说明](datasets/README.md)区分当前准入和历史技术结果。以下原113条示例与各旧批次保留用于审计，不能绕过新准入门槛。

<details>
<summary>历史技术验收记录（未应用新4h/80%/80%门槛）</summary>

# 可直接读取的TimeBase实验数据

**按数据集浏览：[12 个来源的独立 README](datasets/README.md)**。公开访问入口为 [SleepFM-datasets](https://github.com/Edward-ekkk/SleepFM-datasets/tree/main/dataset/experiment_ready)。每个来源分别说明事件/推理准入数量、通道与时钟、原生标签、重复筛查、读取样例及许可。读取器可以独立使用；本页下方的原项目模型集成示例需另备相应训练代码。

全部已准入事件记录现为 **1475 条**，信号推理 **1613 条**，见 [总索引](ALL_READY_RECORDS.md) 和 [机器可读批次索引](training_ready_v2/source_technical_index.json)。可再分发批次采用已回读校验的 LFS；APSAA 采用官方源重建至私有缓存，清单、读取器与重建证据公开。新增 [旧版 PSG-Audio 1 条](event2000_psgaudio_legacy_b007/README.md)，仅使用通过质量掩码的窗口。下面的 113 条统计及 `registry.jsonl` 专指原冻结版本。

2026-12-01 复核后，5 条 PSG-Audio 记录因人工呼吸评分覆盖证据不足撤回事件监督资格，保留信号推理资格。详见[原始标签复核及修正](../catalog/event2000/evidence/round142_psgaudio_supervision_correction.json)。

本页以下示例对应根目录原冻结的113条记录，使用独立协议 `native_current_window_v1`，提供当前TimeBase窗口分类器所需的四导输入和标量呼吸事件标签。该批正式记录见 [registry.jsonl](registry.jsonl) 和 [READY_RECORDS.md](READY_RECORDS.md)；全部1,475条事件记录及各批次读取入口以 [training_ready_v2/source_technical_index.json](training_ready_v2/source_technical_index.json) 为准。`provisional_registry.jsonl` 是生成过程记录，读取器拒绝将其当作已准入数据。

来源评分标准保持原义，没有把新数据称为AHI3A同标准队列。既有SHHS/MESA/MrOS训练划分、模型代码和权重均未修改，也没有自动分配这些记录的训练/验证角色。

这里的“四导齐全”指当前呼吸模型所需输入，不能代替完整PSG模态验收。入选来源的逐文件通道和原始采样率已核对：

| 来源 | 气流 | 血氧 | 胸带 / 腹带 | 原始采样率，按四导顺序 |
|---|---|---|---|---|
| UCDDB | `Flow`，口鼻热敏 | `SpO2` | `ribcage` / `abdo` | 8 / 8 / 8 / 8 Hz |
| iSLEEPS | `Flow Th`，热敏 | `SPO2` | `Thorax`或`RIP Thorax` / `Abdomen`或`RIP Abdomen` | 32 / 4 / 32 / 32 Hz |

现有冻结清单的HDF来源元数据也逐条汇总过：

| 当前队列 | 登记记录数 | 气流 / 血氧 / 胸带 / 腹带来源采样率 |
|---|---:|---|
| MESA | 1,874 | 32 / 1 / 32 / 32 Hz |
| MrOS第一访视 | 2,738 | 16 / 1 / 16 / 16 Hz |
| MrOS第二访视 | 930 | 929条为32 / 1 / 32 / 32 Hz；1条为16 / 1 / 16 / 16 Hz |

统一存储为32Hz并不增加原始生理带宽；尤其UCDDB的8Hz呼吸信号和不同来源的传感器、评分标准仍有域差异。与MESA、MrOS相比，目前保证的是输入形状和窗口标签计算规则相容，未证明人群、设备或临床AHI定义等价。完整模态对比另见[PSG审计](../PSG_COMPATIBILITY_AUDIT.md)。

## 清单与用途

本版正式准入 **113条记录、210,473个监督窗口**：UCDDB 25条/57,093窗，iSLEEPS 88条/153,380窗。信号有效推理窗共253,319个，其中42,846个中心标签不完整，保留用于信号推理但不进入监督损失。全部125条来源记录中，11条HOLD、1条重复别名被排除。

| 文件 | 内容 |
|---|---|
| [READY_RECORDS.md](READY_RECORDS.md) | 通过最终验收的逐记录清单、阴阳性窗口数和人工睡眠限制 |
| [registry.jsonl](registry.jsonl) | 仅含可直接用于原生标签呼吸事件实验的规范记录 |
| [inference_registry.jsonl](inference_registry.jsonl) | 信号有效推理记录；选窗不读取事件或睡眠标签 |
| [all_records.jsonl](all_records.jsonl) | 全部125个来源记录的状态，包括重复别名和缺导记录 |
| [excluded_records.jsonl](excluded_records.jsonl) | 未准入记录及明确原因 |
| [admission.json](admission.json) | 清单SHA256、准入证据与汇总计数 |
| [payloads.jsonl](payloads.jsonl) | 所需波形、精确标签表和小型窗口计划的实际文件校验码 |

UCDDB的原生呼吸事件时间轴可以用于事件实验，但其标量分期文件第一行对应EDF起点的约定没有直接证据，因此人工睡眠/TST/AHI保持HOLD。iSLEEPS的人工分期有明确时间戳，只在已知、信号有效且与事件分子匹配的范围使用；未知睡眠秒不补成觉醒，也不能从监督窗口数量估算TST。

## 下载与验证

在仓库根目录执行，使用已有Python环境即可，读取器本身只依赖NumPy。实际TimeBase验证使用的PyTorch/NumPy版本与源代码哈希记录在本目录的验证证据中。

```bash
git lfs install
git lfs pull --include="dataset/experiment_ready/**,dataset/derived/UCDDB_32Hz/**,dataset/derived/isleeps_combined/**"
python dataset/experiment_ready/verify.py
```

波形沿用原已发布NPZ，未复制进本目录；`plans/`只保存小型窗口索引、精确标量目标和参考覆盖mask。读取器会检查真实数据、计划和证据SHA；若只下载了LFS指针，会提示补拉取数据。

## 直接读取监督窗口

```python
from pathlib import Path
import sys
import torch
from torch.utils.data import DataLoader

sys.path.insert(0, str(Path("dataset").resolve()))
from experiment_ready.reader import WindowDataset

ds = WindowDataset(
    "dataset/experiment_ready/registry.jsonl",
    dataset_id="UCDDB",
    person_ids=["UCDDB:ucddb002"],  # 读取示例；不是预设训练/验证划分
    mode="supervised",
)
x, y = next(iter(DataLoader(ds, batch_size=32, num_workers=0)))
assert x.dtype == torch.float32 and x.shape[1:] == (4, 2560)
assert y.dtype == torch.int64 and torch.all((y == 0) | (y == 1))
```

iSLEEPS使用 `dataset_id="isleeps_combined"`、`person_ids=["iSLEEPS:SN3"]`。SN28是SN15的重复别名，不出现在可用清单；选择SN15可以正常读取，选择SN28会被拒绝。缺导、错误血氧单位和全零记录也不会静默混入。

人组ID沿用来源记录标识并合并已证实别名。iSLEEPS的匿名发布信息不足以独立核实所有编号的受试者身份，因此规范记录数不能直接写成独立人数。实验须按明确的记录/已知人组划分，不能随机拆分相邻窗口；跨人结论还需要相应身份依据。

返回值可直接交给当前 `timebase_window_current_v1.train.loader`、`predict_dataset` 及 `focal`，无需再转换逐秒标签字典。例如，在现有项目已加载当前模型、明确设备和选定人组后：

```python
from timebase_window_current_v1.train import predict_dataset

labels, probabilities = predict_dataset(
    model, ds, {"batch_size": 64, "workers": 0}, device
)
```

这里复用现有项目的模型对象与函数；GitHub仓库里的历史128Hz多模态配置不能替代当前32Hz四导模型。原冻结运行目录的注册表/调度包装器不会自动接收新队列，新的独立实验使用本读取器。训练类别权重只能由明确的训练人组计算，不能使用验证或外测标签。

## 推理与人工睡眠覆盖

```python
infer = WindowDataset(
    "dataset/experiment_ready/inference_registry.jsonl",
    dataset_id="isleeps_combined",
    person_ids=["iSLEEPS:SN3"],
    mode="inference",
)
x = infer[0]                         # 只有x，无y；直接交模型forward
where = infer.metadata(0)             # 相对时间、record/person，不读取标签
coverage = infer.manual_sleep_coverage("SN3")  # 显式请求人工参考
```

`inference`返回单独的`x`，不能交给要求`(x,y)`的`predict_dataset`。`manual_sleep_coverage`读取所有信号有效中心区间，返回已知/未知mask及睡眠秒数；只要存在未知参考秒，`TST_on_all_observed_targets_if_fully_known`就是`None`。对UCD请求人工睡眠参考会明确拒绝。此接口不自动输出AHI，不把裁剪后的观察范围说成完整整夜，也不替代尚未验证的官方临床AHI。

## 已落实的输入与标签规则

- 输入顺序严格为`Flow, SpO2, Thor, Abdo`，选择热敏气流；32Hz、80秒上下文、中央`[40,50)`秒目标、10秒步长、两端各裁900秒。整段80秒四导都要有效。
- 复用按记录有效保留区间计算的robust95归一化；SpO2按百分数除100并裁到`[0,1]`。不改为逐窗归一化，不新增插值填补缺导。
- 按原始事件区间的明确整数采样边界构造32Hz半开栅格；中央320点中连续160点阳性才给窗口标签1。未知中心不进入监督损失，推理窗仍仅由信号QC决定。
- iSLEEPS纳入旧映射漏掉的10个Central/Obstructive Hypopnea；RERA不改为呼吸暂停/低通气，Body及未知标签继续mask。保守的iSLEEPS事件监督限于原始已知睡眠范围，不能将此解释为与旧训练HDF的全时间段标签分布完全相同。
- 原Excel日期仅用于本地解析，不随包发布。相对时间用Decimal核算，只对距32Hz网格不超过2µs的编码误差取整，取消旧2ms整数秒取整。读取器直接使用审计后的整数边界，避免再次用浮点`ceil`产生伪差。

iSLEEPS既有信号mask排除了非有限值、无效血氧和持续至少10秒的四导共同恒值段，尚未实现完整的逐导伪迹评分。此次候选复核发现SN42和SN57仍有持续饱和/裁剪片段可进入窗口，因此本版将这两条记录HOLD，保留原数据等待额外信号QC修订；这与是否重复是两个独立结论。两条候选做过额外全夜逐导复核，其他记录的“严格窗口”表示通过已声明的基础检查，不能解释为完全无噪声或伪迹。

具体原生采样边界和受影响窗口见[来源信号质量复核](evidence/new_candidate_signal_review.json)。该来源侧快照保留了配对复核前的阶段状态；最终重复结论以[完整去重审计](evidence/mesa_mros_duplicate_screen.json)为准，最终准入以`admission.json`为准。

[数学验证](evidence/window_contract_validation.json)逐一比较了115条候选的258,433个窗口位置及目标，使用当前项目真实`input_plan`和`original_binary_targets`函数。最终113条准入记录均通过[生产读取器与CPU模型验证](evidence/model_cpu_validation.json)，实测451个监督窗、226个推理窗；[完整文件与清单验证](evidence/payload_and_registry_validation.json)核对了241份文件及全部最终窗口计划。CPU检查使用新初始化模型验证接口与数值，不代表已训练模型的准确率。有限模板去重不能证明跨库受试者身份绝对独立或排除任意短裁剪。

本轮去重覆盖现有冻结登记的MESA 1,874条、MrOS第一访视2,738条、第二访视930条；所有候选补查后，新源与这5,542条记录未发现重叠，重复未决为0。MrOS内部有1组同人跨访视的登记HDF四导完全相同，当前两条均为external；尚未确认是官方原始发布重复还是本地raw/cache映射问题。两访视共900名登记受试者相同，不能相加为独立人数。既有数据只读检查、未改原划分；SHHS仍仅沿用先前文件级精确去重证据，没有冒充完成SHHS全波形筛查。

## 重建与证据

`prepare.py`只生成PROVISIONAL计划，不能自行变成可用清单；`finalize.py`必须同时取得来源时钟和重复筛查的明确准入结论，并绑定所有数据/证据哈希，才生成最终清单。

```bash
python dataset/experiment_ready/prepare.py
python dataset/experiment_ready/finalize.py
python dataset/experiment_ready/verify.py
python -m unittest dataset.experiment_ready.test_contract -v
```

来源证据：[逐记录源审计](evidence/source_records.jsonl)、[总审计](evidence/source_audit.json)、[标签类型更正](evidence/source_mapping_corrections.jsonl)、[时间精度更正](evidence/source_timestamp_corrections.jsonl)。来源作者与许可继续适用，见[数据归属说明](../ATTRIBUTION.md)。


</details>
