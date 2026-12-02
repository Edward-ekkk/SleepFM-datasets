# PSG-Audio 原始 V1 记录 · event2000_psgaudio_legacy_b003

本批只有 **1 条原始采集记录：00001053-100507**。5 个分段 EDF 和 1 份原始 RML 合并核验为同一夜，V1/V2 相同 MD5 副本不另计数。共 38 个四通道有效输入窗口，其中 32 个可用于事件监督（32 阴性、0 阳性），6 个 unknown 窗口不进入损失。原件人工事件共 141 条，绝大部分时段未通过当前窗口质量或参考覆盖条件；本批只能使用保留下来的窗口。这些窗口数不是独立样本数。保留监督窗口全部为已知阴性，只适合提供阴性训练/评估样本，不能单独衡量阳性事件检出性能。

## 原件、四通道和时间轴

官方 [ScienceDB 数据集](https://doi.org/10.11922/sciencedb.00345) 可无需个别申请下载，许可为 CC BY 4.0。原件共 2,902,739,084 字节，每个文件均核对官方 MD5、长度及下载后 SHA256。V1 分段 EDF 的开始时间与原始 RML 对齐，连续总时长 14,700 秒；独立 pyedflib 解码探针通过。公开证据只保留相对时间和来源路径，不发布 RML 身份字段。

模型输入为 `[Flow, SpO2, Thor, Abdo]`。Flow 是由 EDF 传感器字段及 RML CanFlow 索引共同确认的鼻压力；呼吸原生 100 Hz、SpO2 原生 1 Hz。适配到 32 Hz、float32 `[4,2560]`，80 秒上下文、中心 40–50 秒标签、10 秒步长、两端各去 900 秒。三路呼吸采用实际 CURRENT 的 record_robust95_v1 归一化；SpO2 保持原生采样零阶保持后除以 100。设备 ChannelFail、原生 ADC 饱和、无效血氧及 FIR 支持范围均参与掩码，未填补失效区间。

四通道齐全不代表整夜所有时间都有效；本记录只有通过质量和覆盖条件的窗口可读取用于实验。

## 人工事件、读取器和模型验证

标签来自原始 APNEA_RML 人工呼吸事件，不采用自动清理版 RML。仅人工分期覆盖时间有资格作为已知参考；机器标记的呼吸事件、周期性呼吸、短于 5 秒事件及覆盖不明时间保持 unknown。中心 10 秒标签严格采用冻结 CURRENT 的计算规则。未准入临床 AHI、睡眠/TST 标签或睡眠分期任务。

全部归一化样本、窗口起点与标签已与实际 CURRENT 对比。最终发布读取器逐一检查全部 38 个输入和 32 个监督窗口，并运行 84,082 参数模型 CPU 前向及有限损失检查。未启动训练、加载检查点或修改既有训练划分。

## 去重覆盖

与全部 5,542 条当前注册 MESA/MrOS 基线波形及此前 1,608 条已准入公开记录进行比较；本次公开目标清单另含本候选，共 1,609 条。三段 600 秒模板覆盖、全部合格粗筛峰及原生 32 Hz 偏移复核均完成，无待解决重复候选。时间偏移、增益、符号和基线偏移的阳性对照通过，氧饱和相似或常量不能独自判为重复，详见 duplicate_review.json。

另与 8,020 条既有 SHHS 原始 EDF 哈希比对，本夜 5 个 EDF 无精确容器匹配。**SHHS 全量波形未完成比较**；这些检查不能排除任意短裁剪、非线性时间变形或同人不同夜。

18 份旧版原始 RML 的来源身份与既有 V3 的 287 份分组凭证比较，本记录无分组重叠或人口属性冲突。匿名来源人物组用于读取和后续划分；来源组不等同于独立核实的人数。私有身份指纹、密钥及受限基线标识均不公开。

## 使用

先在仓库根目录取得经过校验的适配信号与窗口计划：

```powershell
git lfs pull --include="dataset/experiment_ready/event2000_psgaudio_legacy_b003/**"
```

在仓库根目录运行：

```python
import importlib.util, json
from pathlib import Path
root = Path("dataset").resolve()
batch = root / "experiment_ready/event2000_psgaudio_legacy_b003"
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
x, y = ds[0]  # float32[4,2560], int64 0/1；unknown 不返回
ds.close()
```

必须显式指定注册表中的传感器域和人工参考；不可直接与 MESA/MrOS 混合作为同域临床标签。该适配遵守当前 TimeBase 输入数学，不自动写入训练划分。

引用：[PSG-Audio 数据论文](https://doi.org/10.1038/s41597-021-00977-w)。来源、执行代码、原件和适配文件的摘要及许可见本批 JSON/JSONL 凭证。
