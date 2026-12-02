# PSG-Audio V1 · event2000_psgaudio_legacy_b005

本批 **1 条原始记录：00001049-100507**。5 个分段 EDF 与原始 RML 共 3,426,093,489 字节，完整 MD5、大小和 SHA256 均已核对；分段和镜像不另计数。184 个有效输入窗口中，154 个可用于事件监督（151 阴性、3 阳性），30 个 unknown 窗口不进入损失。

官方 [ScienceDB 原始数据](https://doi.org/10.11922/sciencedb.00345) 无需个别申请下载，CC BY 4.0。五段信号连续共 17,351 秒，EDF 与原始 RML 起点逐段对齐，独立 pyedflib 解码通过。Flow 为鼻压力，SpO2、Thor、Abdo 为原生独立通道；呼吸原生 100 Hz，SpO2 原生 1 Hz。公开文件只保留相对时间，不含原始 RML 身份字段。

适配遵守冻结 CURRENT：float32 `[4,2560]`，32 Hz，80 秒上下文、中心 40–50 秒标签，10 秒步长，两端各去 900 秒；呼吸采用 record_robust95_v1，SpO2 零阶保持后除以 100。设备失效、饱和、无效血氧及 FIR 支持范围纳入掩码。四通道齐全不表示整夜全部可用，只读取通过质量检查的窗口。本记录胸带有较多设备失效标记：原生 Thor 有 780,026/1,735,100 个采样点被判无效（44.96%）。质量掩码严格保留，仅 184 个输入窗口通过；154 个可监督窗口仅有 3 个阳性。其余时间不用于训练，也不用于整夜 AHI 推算。

原始 RML 含 105 条人工呼吸事件。人工事件来源检查与人工分期覆盖检查分别执行；机器事件、周期性呼吸、短于 5 秒事件及覆盖不明区间保持 unknown。自动清理版 RML 未用作真值。仅准入原生呼吸事件任务，不提供临床 AHI、TST 或睡眠分期监督。

最终读取器逐一检查全部 184 个输入和 154 个监督窗口，与实际 CURRENT 样本及标签完全一致；84,082 参数模型 CPU 前向和有限损失检查通过。未训练或修改既有划分。

去重完整覆盖 5,542 条当前登记的 MESA/MrOS 基线波形和 1,612 条公开目标（包括此前全部 1,610 条已准入信号记录、本候选和另一未准入候选）。三段 600 秒模板、全部合格粗筛峰和原生 32 Hz 偏移复核通过，无未解决重复候选。原始容器、物理信号摘要及偏移/增益/符号对照均检查。另与 8,020 条 SHHS 原始 EDF 哈希比较无命中；**SHHS 全量波形尚未比较**。不能据此排除任意短裁剪、非线性时间变形或同人不同夜。

18 份旧版来源分组与既有 V3 的 287 份分组比较，本记录无分组重叠或属性冲突；来源人物组不等于独立核实的人数。完整依据见本批 admission、duplicate_review、native_source_validation、final_reader_CPU_validation 和 publication_verification 文件。

取得适配载荷后，在仓库根目录读取：

```powershell
git lfs pull --include="dataset/experiment_ready/event2000_psgaudio_legacy_b005/**"
```

```python
import importlib.util, json
from pathlib import Path
root = Path("dataset").resolve()
batch = root / "experiment_ready/event2000_psgaudio_legacy_b005"
spec = importlib.util.spec_from_file_location("legacy_reader", batch / "reader.py")
reader = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reader)
r = json.loads((batch / "registry.jsonl").read_text().splitlines()[0])
ds = reader.Event2000WindowDataset(
    batch / "registry.jsonl", dataset_id=r["dataset_id"],
    person_ids=[r["person_group_id"]], mode="supervised",
    domain=r["required_domain"], reference=r["references"][0]["reference"],
    dataset_root=root,
)
x, y = ds[0]  # float32[4,2560], 0/1；unknown 不返回
ds.close()
```

明确选择鼻压力域及原生参考；不能将不同队列的事件标准直接视为同一临床标签。引用：[PSG-Audio 数据论文](https://doi.org/10.1038/s41597-021-00977-w)。
