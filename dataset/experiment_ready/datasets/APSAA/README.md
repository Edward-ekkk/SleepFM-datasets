<!-- two-tier-current -->
# 当前归档状态：部分符合

[新的来源 README](../../../partially_compatible/APSAA/README.md)。本来源尚未获得全量完整训练终审，下面的质量准入与技术准入数字均为历史范围；专项外部评估按各自证据保留。
<!-- /two-tier-current -->

# APSAA：当前准入状态

2026-12-02新标准：**31条训练质量准入**；旧技术事件池32条，历史信号推理池32条。只以新registry计数。

[逐记录原始/有效时长、窗口数与排除原因](../../training_ready_v2/records/APSAA.md) · [新标准与读取器](../../training_ready_v2/README.md)。

本来源必须选择域 `adult_APSAA_nasal_pressure_polygraph_manual_reference`。需先从官方源重建私有缓存，并传入`payload_root`。原始通道、采集、事件定义及许可详见下方来源说明。



<details>
<summary>历史技术验收记录（未应用新4h/80%/80%门槛）</summary>

# APSAA：音频与呼吸多导同步数据

Audio-Polygraphy Dataset for Sleep Apnea Analysis，32 份作者同步的整夜音频/呼吸多导记录。本入口只使用四通道呼吸信号和人工事件，不运行音频对齐模型。

正式来源：[原始发布入口](https://zenodo.org/records/14096541)。本文按 2026-12-01 的[正式总索引](../../training_ready_v2/source_technical_index.json)及其 registry 汇总，未完成发布收尾的批次不计入。

## 准入数量与用途

**事件监督 32 条；信号推理 32 条。** 事件记录包含在信号推理数中，两者不能相加。计数单位为规范原始采集记录，不是窗口、评分版本或独立人数。

32 条事件和信号记录分为 b001 的 25 条与末端边界另审的 b002 的 7 条。

| 已登记批次 | 事件记录 | 推理记录 | 正式清单 |
|---|---:|---:|---|
| [event2000_apsaa_b001](../../event2000_apsaa_b001/README.md) | 25 | 25 | [事件](../../event2000_apsaa_b001/registry.jsonl) / [信号](../../event2000_apsaa_b001/inference_registry.jsonl) |
| [event2000_apsaa_b002](../../event2000_apsaa_b002/README.md) | 7 | 7 | [事件](../../event2000_apsaa_b002/registry.jsonl) / [信号](../../event2000_apsaa_b002/inference_registry.jsonl) |

## 四通道与原生采样率

| 模型输入 | 已核实的原始名称/类型 | 原生 Hz |
|---|---|---:|
| Flow | Flow_EG（鼻压力） | 50 |
| SpO2 | SpO2_EG | 3 |
| Thor | Thorax_EG | 50 |
| Abdo | Abdomen_EG | 50 |

表中频率仅描述本页已准入记录的源文件存储率，不推断设备最初的硬件采样率或有效生理带宽。

所有入口的输入顺序为 Flow / SpO2 / Thor / Abdo，float32 `[4,2560]`，32 Hz、80 秒上下文、中心 `[40,50)` 秒、步长 10 秒、首尾各去 900 秒。呼吸使用冻结 CURRENT 的记录级 robust95 归一化，SpO2 按百分数处理并保留原生有效性。仅使用各批次已验证的有效窗口计划；四通道齐全不代表整夜无伪迹，也不等于完整 PSG。

## 时间轴和窗口标签

使用作者已同步 CSV 的 sample0 与人工 Start_Time，不重新寻找时移。起点只有 1 秒精度，持续时间保留原生小数，不虚构亚秒起点。No Effort、短于 5 秒呼吸事件和不明确参考区间保持 unknown。同步前绝对时钟、ADC 饱和界限和设备故障标签未提供，因此不能声称验证了这些未提供的信息。

当前二分类只在中心 320 点中出现连续 160 点原生阳性时标为 1；未知标签不当作阴性，也不进入监督损失。来源事件标准保持原义，未宣称临床 AHI3A 等价。

## 实验域

必须显式选择 adult_APSAA_nasal_pressure_polygraph_manual_reference。Embletta Gold 呼吸多导不包含完整 PSG 的 EEG 分期参考；无已准入人工睡眠/TST 或临床 AHI。 不同来源/传感器/人群/标签标准不能自动混池；划分须按来源记录及已知人物组安排，不能随机拆相邻窗口。本适配没有训练新模型、修改现有权重或既有划分；CPU 前向检查只证明接口和数值可用，未证明预测准确率或跨域收益。

## 去重及限制

已按所属批次完成新来源内部、此前公开记录与当前登记的 5,542 条 MESA/MrOS 波形对照；公开比较对象随发布批次递增，实际覆盖以逐批证据为准。方法包含精确信号摘要、分散的 600 秒模板及原生时延复核，已解决候选不得重新计数。SHHS 的 8,020 条证据仅为原 EDF 容器哈希对照；不同容器格式不能直接用文件哈希判断波形等价，尚未完成 SHHS 全量波形筛查。该方法不能排除任意短裁剪、非线性时间变形或同人不同夜，也不证明独立人数。

## 许可与下载

数据适用 **作者限定学术、非商业研究；未经明确书面同意不得再分发数据库**；代码许可不能替代来源数据条款。使用时保留原作者署名、来源版本和对本项目去标识/重采样/标签映射的修改说明，原作者未对这些修改背书。已有原始批次的署名信息见[来源与许可](../../../ATTRIBUTION.md)；后续批次依本页官方来源和各批次说明。

原始和转换后的波形不得上传到公开仓库。请从官方入口取得 `APSAA.zip`，按[已验证的私有缓存重建流程](../../event2000_apsaa_b001/README.md#缓存重建与读取)运行 `rebuild.py`。本页示例须先建好 b001 私有缓存，并替换 `/private/event2000_apsaa_b001_cache`；b002 独立重建。GitHub 公开的是清单、读取代码和重建/验收证据。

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
batch = root / "experiment_ready" / "event2000_apsaa_b001"
import importlib.util
spec = importlib.util.spec_from_file_location("batch_reader", batch / "reader.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
rows = [json.loads(line) for line in (batch / "registry.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
r = next(row for row in rows if row["dataset_id"] == "APSAA")
ds = module.Event2000WindowDataset(
    batch / "registry.jsonl", dataset_id="APSAA",
    person_ids=[r["person_group_id"]], mode="supervised",
    domain=r["required_domain"],
    reference=r["references"][0]["reference"],
    payload_root=Path("/private/event2000_apsaa_b001_cache"),
    dataset_root=root,
)
x, y = ds[0]  # y 为标量 0/1，unknown 不返回
assert x.shape == (4, 2560)
ds.close()
```

完整批次使用说明见上方批次表。监督返回 `(x, y)`，信号推理只返回 `x`；后者不能直接传给要求监督标签的损失函数。读取器会检查计划、证据与载荷哈希，不通过时应停止并核对下载。

## 核验依据

- [admission.json](../../event2000_apsaa_b001/admission.json)
- [official_archive_validation.json](../../event2000_apsaa_b001/official_archive_validation.json)
- [independent_source_validation.json](../../event2000_apsaa_b001/independent_source_validation.json)
- [duplicate_review.json](../../event2000_apsaa_b001/duplicate_review.json)
- [final_reader_CPU_validation.json](../../event2000_apsaa_b001/final_reader_CPU_validation.json)
- [publication_verification.json](../../event2000_apsaa_b001/publication_verification.json)
- [publication_verification.json](../../event2000_apsaa_b002/publication_verification.json)

[返回数据集目录](../README.md) · [全部正式记录](../../ALL_READY_RECORDS.md)


</details>
