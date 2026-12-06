<!-- two-tier-current -->
# 当前归档状态：部分符合

[新的来源 README](../../../partially_compatible/PSG_AUDIO/README.md)。本来源尚未获得全量完整训练终审，下面的质量准入与技术准入数字均为历史范围；专项外部评估按各自证据保留。
<!-- /two-tier-current -->

# PSG_AUDIO：当前准入状态

2026-12-02新标准：**19条训练质量准入（4条鼻压力、15条热敏）**；旧技术事件池278条，历史信号推理池283条。只以新registry计数。

[逐记录原始/有效时长、窗口数与排除原因](../../training_ready_v2/records/PSG_AUDIO.md) · [新标准与读取器](../../training_ready_v2/README.md)。

4条鼻压力记录选择域 `adult_PSG_Audio_nasal_pressure_original_RML_manual_reference`；15条热敏记录选择域 `adult_PSG_Audio_thermal_original_RML_manual_reference`。这15条是旧未入选夜晚的重新适配，人工掩码/原始文件不变，不增加历史原始采集数。详见[适配修订及参考名称说明](../../training_ready_v2/README.md#同一原始记录的适配修订)。原始通道、采集、事件定义及许可详见下方来源说明。



<details>
<summary>历史技术验收记录（未应用新4h/80%/80%门槛）</summary>

# PSG-Audio：原始人工 RML 呼吸事件

ScienceDB PSG-Audio 的原始分段 EDF 与原始人工 RML 参考。本页按唯一原始采集记录统计，分段、镜像、V3/旧版重复与自动清理版 RML 不增加记录数。

正式来源：[原始发布入口](https://doi.org/10.11922/sciencedb.00345)。本文按 2026-12-01 的[正式总索引](../../training_ready_v2/source_technical_index.json)及其 registry 汇总，未完成发布收尾的批次不计入。

## 准入数量与用途

**事件监督 278 条；信号推理 283 条。** 事件记录包含在信号推理数中，两者不能相加。计数单位为规范原始采集记录，不是窗口、评分版本或独立人数。

正式事件 278 = V3 270 + 旧版 8；正式推理 283 = V3 275 + 旧版 8。5 条 V3 记录已撤回事件监督资格，仅保留信号。已推送但尚未纳入正式总索引的 legacy_b008 / 1167 不在本页计数内。

| 已登记批次 | 事件记录 | 推理记录 | 正式清单 |
|---|---:|---:|---|
| [event2000_psgaudio_b000](../../event2000_psgaudio_b000/README.md) | 48 | 50 | [事件](../../event2000_psgaudio_b000/registry.jsonl) / [信号](../../event2000_psgaudio_b000/inference_registry.jsonl) |
| [event2000_psgaudio_b001](../../event2000_psgaudio_b001/README.md) | 50 | 50 | [事件](../../event2000_psgaudio_b001/registry.jsonl) / [信号](../../event2000_psgaudio_b001/inference_registry.jsonl) |
| [event2000_psgaudio_b002](../../event2000_psgaudio_b002/README.md) | 47 | 50 | [事件](../../event2000_psgaudio_b002/registry.jsonl) / [信号](../../event2000_psgaudio_b002/inference_registry.jsonl) |
| [event2000_psgaudio_b003](../../event2000_psgaudio_b003/README.md) | 50 | 50 | [事件](../../event2000_psgaudio_b003/registry.jsonl) / [信号](../../event2000_psgaudio_b003/inference_registry.jsonl) |
| [event2000_psgaudio_b004](../../event2000_psgaudio_b004/README.md) | 50 | 50 | [事件](../../event2000_psgaudio_b004/registry.jsonl) / [信号](../../event2000_psgaudio_b004/inference_registry.jsonl) |
| [event2000_psgaudio_b005](../../event2000_psgaudio_b005/README.md) | 15 | 15 | [事件](../../event2000_psgaudio_b005/registry.jsonl) / [信号](../../event2000_psgaudio_b005/inference_registry.jsonl) |
| [event2000_psgaudio_b006](../../event2000_psgaudio_b006/README.md) | 9 | 9 | [事件](../../event2000_psgaudio_b006/registry.jsonl) / [信号](../../event2000_psgaudio_b006/inference_registry.jsonl) |
| [event2000_psgaudio_b007](../../event2000_psgaudio_b007/README.md) | 1 | 1 | [事件](../../event2000_psgaudio_b007/registry.jsonl) / [信号](../../event2000_psgaudio_b007/inference_registry.jsonl) |
| [event2000_psgaudio_legacy_b000](../../event2000_psgaudio_legacy_b000/README.md) | 1 | 1 | [事件](../../event2000_psgaudio_legacy_b000/registry.jsonl) / [信号](../../event2000_psgaudio_legacy_b000/inference_registry.jsonl) |
| [event2000_psgaudio_legacy_b001](../../event2000_psgaudio_legacy_b001/README.md) | 1 | 1 | [事件](../../event2000_psgaudio_legacy_b001/registry.jsonl) / [信号](../../event2000_psgaudio_legacy_b001/inference_registry.jsonl) |
| [event2000_psgaudio_legacy_b002](../../event2000_psgaudio_legacy_b002/README.md) | 1 | 1 | [事件](../../event2000_psgaudio_legacy_b002/registry.jsonl) / [信号](../../event2000_psgaudio_legacy_b002/inference_registry.jsonl) |
| [event2000_psgaudio_legacy_b003](../../event2000_psgaudio_legacy_b003/README.md) | 1 | 1 | [事件](../../event2000_psgaudio_legacy_b003/registry.jsonl) / [信号](../../event2000_psgaudio_legacy_b003/inference_registry.jsonl) |
| [event2000_psgaudio_legacy_b004](../../event2000_psgaudio_legacy_b004/README.md) | 1 | 1 | [事件](../../event2000_psgaudio_legacy_b004/registry.jsonl) / [信号](../../event2000_psgaudio_legacy_b004/inference_registry.jsonl) |
| [event2000_psgaudio_legacy_b005](../../event2000_psgaudio_legacy_b005/README.md) | 1 | 1 | [事件](../../event2000_psgaudio_legacy_b005/registry.jsonl) / [信号](../../event2000_psgaudio_legacy_b005/inference_registry.jsonl) |
| [event2000_psgaudio_legacy_b006](../../event2000_psgaudio_legacy_b006/README.md) | 1 | 1 | [事件](../../event2000_psgaudio_legacy_b006/registry.jsonl) / [信号](../../event2000_psgaudio_legacy_b006/inference_registry.jsonl) |
| [event2000_psgaudio_legacy_b007](../../event2000_psgaudio_legacy_b007/README.md) | 1 | 1 | [事件](../../event2000_psgaudio_legacy_b007/registry.jsonl) / [信号](../../event2000_psgaudio_legacy_b007/inference_registry.jsonl) |

## 四通道与原生采样率

| 模型输入 | 已核实的原始名称/类型 | 原生 Hz |
|---|---|---:|
| Flow | Flow Patient；依据 transducer 区分 Pressure / Thermistor | 100 |
| SpO2 | SpO2 | 1 |
| Thor | Effort THO | 100 |
| Abdo | Effort ABD | 100 |

表中频率仅描述本页已准入记录的源文件存储率，不推断设备最初的硬件采样率或有效生理带宽。

所有入口的输入顺序为 Flow / SpO2 / Thor / Abdo，float32 `[4,2560]`，32 Hz、80 秒上下文、中心 `[40,50)` 秒、步长 10 秒、首尾各去 900 秒。呼吸使用冻结 CURRENT 的记录级 robust95 归一化，SpO2 按百分数处理并保留原生有效性。仅使用各批次已验证的有效窗口计划；四通道齐全不代表整夜无伪迹，也不等于完整 PSG。

## 时间轴和窗口标签

EDF 与原始 RML 起点逐段核对、按原生连续时间连接。机器呼吸标记、周期性呼吸、短于 5 秒事件、NotScored 和覆盖不明确区间保持 unknown。自动清理版 RML 不作为人工真值；设备 ChannelFail、原生饱和、无效血氧与完整 FIR 支持范围纳入质量掩码。人工分期只用于保守确定事件覆盖，不准入临床 AHI/TST。

当前二分类只在中心 320 点中出现连续 160 点原生阳性时标为 1；未知标签不当作阴性，也不进入监督损失。来源事件标准保持原义，未宣称临床 AHI3A 等价。

## 实验域

按 registry 中 required_domain 分别选择 adult_PSG_Audio_nasal_pressure_original_RML_manual_reference 或 adult_PSG_Audio_thermal_original_RML_manual_reference。同名 Flow Patient 不能证明传感器相同；两个域不自动混合。 不同来源/传感器/人群/标签标准不能自动混池；划分须按来源记录及已知人物组安排，不能随机拆相邻窗口。本适配没有训练新模型、修改现有权重或既有划分；CPU 前向检查只证明接口和数值可用，未证明预测准确率或跨域收益。

## 去重及限制

已按所属批次完成新来源内部、此前公开记录与当前登记的 5,542 条 MESA/MrOS 波形对照；公开比较对象随发布批次递增，实际覆盖以逐批证据为准。方法包含精确信号摘要、分散的 600 秒模板及原生时延复核，已解决候选不得重新计数。SHHS 的 8,020 条证据仅为原 EDF 容器哈希对照；不同容器格式不能直接用文件哈希判断波形等价，尚未完成 SHHS 全量波形筛查。该方法不能排除任意短裁剪、非线性时间变形或同人不同夜，也不证明独立人数。

## 许可与下载

数据适用 **CC-BY-4.0**；代码许可不能替代来源数据条款。使用时保留原作者署名、来源版本和对本项目去标识/重采样/标签映射的修改说明，原作者未对这些修改背书。已有原始批次的署名信息见[来源与许可](../../../ATTRIBUTION.md)；后续批次依本页官方来源和各批次说明。

波形和窗口计划按 Git LFS 发布；只有指针文件时不能读取。下面仅拉取本页示例所在批次，其他批次按各自清单选择。兼容数据目录位于仓库根或 `dataset/` 下：

```sh
git lfs install
git lfs pull --include="experiment_ready/event2000_psgaudio_b000/**,dataset/experiment_ready/event2000_psgaudio_b000/**"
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
batch = root / "experiment_ready" / "event2000_psgaudio_b000"
import importlib.util
spec = importlib.util.spec_from_file_location("batch_reader", batch / "reader.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
rows = [json.loads(line) for line in (batch / "registry.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
r = next(row for row in rows if row["dataset_id"] == "PSG_AUDIO")
ds = module.Event2000WindowDataset(
    batch / "registry.jsonl", dataset_id="PSG_AUDIO",
    person_ids=[r["person_group_id"]], mode="supervised",
    domain=r["required_domain"],
    reference=r["references"][0]["reference"],
    dataset_root=root,
)
x, y = ds[0]  # y 为标量 0/1，unknown 不返回
assert x.shape == (4, 2560)
ds.close()
```

完整批次使用说明见上方批次表。监督返回 `(x, y)`，信号推理只返回 `x`；后者不能直接传给要求监督标签的损失函数。读取器会检查计划、证据与载荷哈希，不通过时应停止并核对下载。

## 核验依据

- [admission.json](../../event2000_psgaudio_b000/admission.json)
- [native_source_validation.jsonl](../../event2000_psgaudio_b000/native_source_validation.jsonl)
- [duplicate_review.json](../../event2000_psgaudio_b000/duplicate_review.json)
- [final_reader_CPU_validation.json](../../event2000_psgaudio_b000/final_reader_CPU_validation.json)
- [publication_verification.json](../../event2000_psgaudio_b000/publication_verification.json)
- [publication_verification.json](../../event2000_psgaudio_legacy_b007/publication_verification.json)
- [撤回 5 条自动事件监督的修正证据](../../../catalog/event2000/evidence/round142_psgaudio_supervision_correction.json)

[返回数据集目录](../README.md) · [全部正式记录](../../ALL_READY_RECORDS.md)


</details>
