<!-- two-tier-current -->
# 当前归档状态：部分符合

[新的来源 README](../../../partially_compatible/UCDDB/README.md)。本来源尚未获得全量完整训练终审，下面的质量准入与技术准入数字均为历史范围；专项外部评估按各自证据保留。
<!-- /two-tier-current -->

# UCDDB：当前准入状态

[冻结模型在都柏林热敏记录上的整夜验证](../../../catalog/event2000/acquisition_robustness/overnight_20261205/ucddb/README.md)。25 夜均已与完整训练集及相关访视复核。6,196 个已知阳性窗均可出分，模型检出 4,631 个（74.74%）。

2026-12-02新标准：**25条训练质量准入**；旧技术事件池25条，历史信号推理池25条。只以新registry计数。

[逐记录原始/有效时长、窗口数与排除原因](../../training_ready_v2/records/UCDDB.md) · [新标准与读取器](../../training_ready_v2/README.md)。

本来源必须选择域 `adult_thermal_legacy_native_manual`。原始通道、采集、事件定义及许可详见下方来源说明。



<details>
<summary>历史技术验收记录（未应用新4h/80%/80%门槛）</summary>

# UCDDB：都柏林睡眠呼吸暂停数据

St. Vincent’s University Hospital / University College Dublin 的睡眠呼吸暂停 PSG。当前适配选择口鼻热敏气流，保留原生人工呼吸事件定义。

正式来源：[原始发布入口](https://physionet.org/content/ucddb/1.0.0/)。本文按 2026-12-01 的[正式总索引](../../training_ready_v2/source_technical_index.json)及其 registry 汇总，未完成发布收尾的批次不计入。

## 准入数量与用途

**事件监督 25 条；信号推理 25 条。** 事件记录包含在信号推理数中，两者不能相加。计数单位为规范原始采集记录，不是窗口、评分版本或独立人数。

25 条均通过正式事件和信号准入。

| 已登记批次 | 事件记录 | 推理记录 | 正式清单 |
|---|---:|---:|---|
| [初始冻结批次](../../README.md) | 25 | 25 | [事件](../../registry.jsonl) / [信号](../../inference_registry.jsonl) |

## 四通道与原生采样率

| 模型输入 | 已核实的原始名称/类型 | 原生 Hz |
|---|---|---:|
| Flow | Flow（口鼻热敏） | 8 |
| SpO2 | SpO2 | 8 |
| Thor | ribcage | 8 |
| Abdo | abdo | 8 |

表中频率仅描述本页已准入记录的源文件存储率，不推断设备最初的硬件采样率或有效生理带宽。

所有入口的输入顺序为 Flow / SpO2 / Thor / Abdo，float32 `[4,2560]`，32 Hz、80 秒上下文、中心 `[40,50)` 秒、步长 10 秒、首尾各去 900 秒。呼吸使用冻结 CURRENT 的记录级 robust95 归一化，SpO2 按百分数处理并保留原生有效性。仅使用各批次已验证的有效窗口计划；四通道齐全不代表整夜无伪迹，也不等于完整 PSG。

## 时间轴和窗口标签

原生呼吸事件按已经审计的 PSG 相对时间使用，不增加拟合偏移。POSSIBLE、周期性呼吸和不明确区间保持 unknown。标量分期文件首行是否对应 EDF 起点缺少独立证据，人工睡眠/TST/AHI 不准入。

当前二分类只在中心 320 点中出现连续 160 点原生阳性时标为 1；未知标签不当作阴性，也不进入监督损失。来源事件标准保持原义，未宣称临床 AHI3A 等价。

## 实验域

成人热敏气流、旧版原生呼吸事件域。8 Hz 原始信号上采样到 32 Hz 不会增加生理带宽，不能直接宣称与 MESA/MrOS 的 AHI3A 定义等价。 不同来源/传感器/人群/标签标准不能自动混池；划分须按来源记录及已知人物组安排，不能随机拆相邻窗口。本适配没有训练新模型、修改现有权重或既有划分；CPU 前向检查只证明接口和数值可用，未证明预测准确率或跨域收益。

## 去重及限制

已按所属批次完成新来源内部、此前公开记录与当前登记的 5,542 条 MESA/MrOS 波形对照；公开比较对象随发布批次递增，实际覆盖以逐批证据为准。方法包含精确信号摘要、分散的 600 秒模板及原生时延复核，已解决候选不得重新计数。SHHS 的 8,020 条证据仅为原 EDF 容器哈希对照；不同容器格式不能直接用文件哈希判断波形等价，尚未完成 SHHS 全量波形筛查。该方法不能排除任意短裁剪、非线性时间变形或同人不同夜，也不证明独立人数。

## 许可与下载

数据适用 **ODC-By-1.0**；代码许可不能替代来源数据条款。使用时保留原作者署名、来源版本和对本项目去标识/重采样/标签映射的修改说明，原作者未对这些修改背书。已有原始批次的署名信息见[来源与许可](../../../ATTRIBUTION.md)；后续批次依本页官方来源和各批次说明。

波形和窗口计划按 Git LFS 发布；只有指针文件时不能读取。下面仅拉取本页示例所在批次，其他批次按各自清单选择。兼容数据目录位于仓库根或 `dataset/` 下：

```sh
git lfs install
git lfs pull --include="experiment_ready/plans/**,derived/UCDDB_32Hz/**,dataset/experiment_ready/plans/**,dataset/derived/UCDDB_32Hz/**"
```

## 当前 TimeBase 读取

从独立数据仓库根目录或包含 `dataset/` 的旧仓库根目录执行。准备 Python、NumPy 及[依赖文件](../../../requirements.txt)中的适用依赖；已验证环境以所属批次证据为准。示例仅选一个已经准入的人物组，未替你创建训练/验证划分。先确认该记录的实验域与参考符合实验设计，再运行：

```python
from pathlib import Path
import sys, json
root = Path.cwd()
if not (root / "experiment_ready" / "training_ready_v2/source_technical_index.json").is_file():
    root = root / "dataset"
root = root.resolve()
assert (root / "experiment_ready" / "training_ready_v2/source_technical_index.json").is_file()
sys.path.insert(0, str(root))
batch = root / "experiment_ready" / "."
from experiment_ready.reader import WindowDataset
rows = [json.loads(line) for line in (batch / "registry.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
r = next(row for row in rows if row["dataset_id"] == "UCDDB")
ds = WindowDataset(
    batch / "registry.jsonl", dataset_id="UCDDB",
    person_ids=[r["person_group_id"]], mode="supervised",
    dataset_root=root,
)
x, y = ds[0]  # y 为标量 0/1，unknown 不返回
assert x.shape == (4, 2560)
ds.close()
```

完整批次使用说明见上方批次表。监督返回 `(x, y)`，信号推理只返回 `x`；后者不能直接传给要求监督标签的损失函数。读取器会检查计划、证据与载荷哈希，不通过时应停止并核对下载。

## 核验依据

- [source_records.jsonl](../../evidence/source_records.jsonl)
- [mesa_mros_duplicate_screen.json](../../evidence/mesa_mros_duplicate_screen.json)
- [window_contract_validation.json](../../evidence/window_contract_validation.json)
- [model_cpu_validation.json](../../evidence/model_cpu_validation.json)
- [payload_and_registry_validation.json](../../evidence/payload_and_registry_validation.json)

[返回数据集目录](../README.md) · [全部正式记录](../../ALL_READY_RECORDS.md)


</details>
