<!-- two-tier-current -->
# 当前归档状态：部分符合

[新的来源 README](../../../partially_compatible/PSG_IPA/README.md)。本来源尚未获得全量完整训练终审，下面的质量准入与技术准入数字均为历史范围；专项外部评估按各自证据保留。
<!-- /two-tier-current -->

# PSG_IPA：当前准入状态

荷兰五夜的 12 位技师先手工评分，再复核软件预标。同一组冻结预测的可评分窗召回率分别为 87.50% 和 69.23%。[逐人、逐夜结果与整夜覆盖](../../../catalog/event2000/acquisition_robustness/overnight_20261205/ipa_workflow/README.md)

2026-12-02新标准：**0条训练质量准入**；旧技术事件池10条，历史信号推理池20条。只以新registry计数。

[逐记录原始/有效时长、窗口数与排除原因](../../training_ready_v2/records/PSG_IPA.md) · [新标准与读取器](../../training_ready_v2/README.md)。

该来源目前没有记录进入新成人训练质量清单；不能用下方历史读取样例绕过准入。



<details>
<summary>历史技术验收记录（未应用新4h/80%/80%门槛）</summary>

# PSG-IPA：多评分者 PSG

用于评估 PSG 评分者一致性的公开数据，包含 20 个原始 PSG 与多份评分参考。多个评分版本、标注文件和评分者不能当作额外原始记录。

正式来源：[原始发布入口](https://physionet.org/content/psg-ipa/1.0.0/)。本文按 2026-12-01 的[正式总索引](../../training_ready_v2/source_technical_index.json)及其 registry 汇总，未完成发布收尾的批次不计入。

## 准入数量与用途

**事件监督 10 条；信号推理 20 条。** 事件记录包含在信号推理数中，两者不能相加。计数单位为规范原始采集记录，不是窗口、评分版本或独立人数。

20 条信号记录中只有 10 条进入事件 registry；其余信号记录不能绕过事件准入门槛。500 份评分集不增加记录数。

| 已登记批次 | 事件记录 | 推理记录 | 正式清单 |
|---|---:|---:|---|
| [additional_v1](../../additional_v1/README.md) | 10 | 20 | [事件](../../additional_v1/registry.jsonl) / [信号](../../additional_v1/inference_registry.jsonl) |

## 四通道与原生采样率

| 模型输入 | 已核实的原始名称/类型 | 原生 Hz |
|---|---|---:|
| Flow | Resp nasal（鼻压力） | 256 |
| SpO2 | SaO2 | 4 |
| Thor | Resp chest | 32 |
| Abdo | Resp abdomen | 32 |

表中频率仅描述本页已准入记录的源文件存储率，不推断设备最初的硬件采样率或有效生理带宽。

所有入口的输入顺序为 Flow / SpO2 / Thor / Abdo，float32 `[4,2560]`，32 Hz、80 秒上下文、中心 `[40,50)` 秒、步长 10 秒、首尾各去 900 秒。呼吸使用冻结 CURRENT 的记录级 robust95 归一化，SpO2 按百分数处理并保留原生有效性。仅使用各批次已验证的有效窗口计划；四通道齐全不代表整夜无伪迹，也不等于完整 PSG。

## 时间轴和窗口标签

信号 EDF 与标注 EDF 起始头一致，原始 TAL 十进制时间投影到 32 Hz；多数据块标注不重复叠加块偏移。重复 TAL 区间取并集，不能按重复行累计临床事件数。呼吸任务显式选择 manual 参考，Limb_movements 使用固定 clinical_context；自动评分不充当人工金标准。

当前二分类只在中心 320 点中出现连续 160 点原生阳性时标为 1；未知标签不当作阴性，也不进入监督损失。来源事件标准保持原义，未宣称临床 AHI3A 等价。

## 实验域

鼻压力域，读取时必须明确 allow_pressure_flow=True，并选择原生评分参考。没有证明与 MESA/MrOS 的 AHI3A 定义等价。 不同来源/传感器/人群/标签标准不能自动混池；划分须按来源记录及已知人物组安排，不能随机拆相邻窗口。本适配没有训练新模型、修改现有权重或既有划分；CPU 前向检查只证明接口和数值可用，未证明预测准确率或跨域收益。

## 去重及限制

已按所属批次完成新来源内部、此前公开记录与当前登记的 5,542 条 MESA/MrOS 波形对照；公开比较对象随发布批次递增，实际覆盖以逐批证据为准。方法包含精确信号摘要、分散的 600 秒模板及原生时延复核，已解决候选不得重新计数。SHHS 的 8,020 条证据仅为原 EDF 容器哈希对照；不同容器格式不能直接用文件哈希判断波形等价，尚未完成 SHHS 全量波形筛查。该方法不能排除任意短裁剪、非线性时间变形或同人不同夜，也不证明独立人数。

## 许可与下载

数据适用 **CC-BY-4.0**；代码许可不能替代来源数据条款。使用时保留原作者署名、来源版本和对本项目去标识/重采样/标签映射的修改说明，原作者未对这些修改背书。已有原始批次的署名信息见[来源与许可](../../../ATTRIBUTION.md)；后续批次依本页官方来源和各批次说明。

波形和窗口计划按 Git LFS 发布；只有指针文件时不能读取。下面仅拉取本页示例所在批次，其他批次按各自清单选择。兼容数据目录位于仓库根或 `dataset/` 下：

```sh
git lfs install
git lfs pull --include="experiment_ready/additional_v1/**,dataset/experiment_ready/additional_v1/**"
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
batch = root / "experiment_ready" / "additional_v1"
from experiment_ready.additional_v1.reader import AdditionalWindowDataset
rows = [json.loads(line) for line in (batch / "registry.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
r = next(row for row in rows if row["dataset_id"] == "PSG_IPA")
ds = AdditionalWindowDataset(
    batch / "registry.jsonl", dataset_id="PSG_IPA",
    person_ids=[r["person_group_id"]], mode="supervised",
    allow_pressure_flow=True,
    reference=r["references"][0]["reference"],
    dataset_root=root,
)
x, y = ds[0]  # y 为标量 0/1，unknown 不返回
assert x.shape == (4, 2560)
ds.close()
```

完整批次使用说明见上方批次表。监督返回 `(x, y)`，信号推理只返回 `x`；后者不能直接传给要求监督标签的损失函数。读取器会检查计划、证据与载荷哈希，不通过时应停止并核对下载。

## 核验依据

- [admission.json](../../additional_v1/admission.json)
- [READY_RECORDS.md](../../additional_v1/READY_RECORDS.md)
- [psg_scoring_audit.jsonl](../../additional_v1/evidence/psg_scoring_audit.jsonl)
- [psg_exact_intervals.jsonl](../../additional_v1/evidence/psg_exact_intervals.jsonl)
- [duplicate_report.json](../../additional_v1/evidence/duplicate_report.json)
- [actual_current_cpu_validation.json](../../additional_v1/evidence/actual_current_cpu_validation.json)

[返回数据集目录](../README.md) · [全部正式记录](../../ALL_READY_RECORDS.md)


</details>
