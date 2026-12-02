# PSG-Audio · event2000_psgaudio_b006

本批次含 **9条原始记录**，6,468个四通道有效窗口、5,297个已知事件监督窗口；阴性/阳性分别为4,200/1,097。只计原始夜间记录，分段EDF、热敏/压力通道、清理版标注和窗口不另计数。

## 信号与时间轴

每个分段EDF和原始RML均通过官方MD5及大小校验。EDF与RML的绝对开始时间逐段相符；按原生偏移保留时间轴，已核实的采集缺口标为无效与未知，任何跨缺口输入窗口均排除；公开证据只保留相对时间，不发布患者身份字段。独立pyedflib解码核对通过。

模型输入是 `[Flow, SpO2, Thor, Abdo]`。本批6条使用Pressure/CanFlow鼻压力，3条使用Thermistor/TFlow热敏气流。均通过EDF传感器字段与原始RML通道索引双重核对，分别指定nasal_pressure和thermal域。不同传感器不作同域处理。原始三路呼吸为100Hz、SpO2为1Hz，适配到float32 `[4,2560]`、32Hz、80秒上下文、中心40–50秒、10秒步长，两端各去900秒。呼吸采用当前TimeBase的robust95归一化；SpO2按百分比处理，保留原生采样与有效掩码，不填补缺失。

设备ChannelFail区间、原生ADC饱和、无效血氧和重采样滤波支持范围均参与信号筛选。各记录可用窗口数量差异很大；不能把可读原始记录数解释为完整整夜无缺失记录数。

## 标签与读取验收

监督来自原始APNEA_RML的人工参考呼吸事件。自动清理版RML不作为人工真值或额外评分者。中心10秒内连续5秒事件为阳性；机器标记的呼吸事件、周期性呼吸、短于5秒事件及覆盖不明确区间保留unknown，不送入损失。人工分期只用于保守确定参考覆盖，未准入人工睡眠/TST或临床AHI3A。

所有归一化样本、窗口起点、标签已与冻结的实际CURRENT代码比较。最终发布读取器检查全部输入及监督窗口，并逐记录运行84,082参数模型的CPU前向和有限损失检查；没有加载训练权重或启动训练。读取时必须逐条指定registry中的required_domain与原始RML参考，传感器域或参考不匹配会被读取器拒绝。

## 去重与来源人物组

已比较5,542条MESA/MrOS基线记录、305条此前公开记录和1267条新增PhysioNet/PSG-Audio候选，最终验收还检查此前已准入记录均在冻结比较清单中。所有待解决的文件/波形重复候选均已排除；本批9条记录均通过去重审查。三段600秒波形扫描及对时间偏移、符号、增益和基线偏移的正对照通过，详细覆盖与阈值见 `duplicate_review.json`。SHHS完整波形尚未纳入，筛查不能证明任意短裁剪、不规则时间变形或跨夜同人完全不存在。

287份原始RML的DatabaseGUID/PatientDBID与PatientID经服务器私有分组核查，得到287个来源身份组，没有发现同一来源身份的多夜记录或未解析身份。读取器使用匿名 `person_group_id`；来源身份组数不等于独立核实的人数，原始身份字段、私有指纹和密钥均不公开。训练划分须按来源人物组固定，未自动分配或合并训练集。

若工作区只有Git LFS指针，先在仓库根目录运行：

```powershell
git lfs pull --include="dataset/experiment_ready/event2000_psgaudio_b006/**"
```

在仓库根目录运行以下Python示例，返回可直接交给TimeBase的NumPy窗口：

```python
import importlib.util, json
from pathlib import Path
root = Path("dataset").resolve()
batch = root / "experiment_ready/event2000_psgaudio_b006"
spec = importlib.util.spec_from_file_location("new_event_reader", batch / "reader.py")
reader = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reader)
records = [json.loads(line) for line in (batch / "registry.jsonl").read_text().splitlines()]
record = records[0]
ds = reader.Event2000WindowDataset(
    batch / "registry.jsonl", dataset_id=record["dataset_id"],
    person_ids=[record["person_group_id"]], mode="supervised",
    domain=record["required_domain"], reference=record["references"][0]["reference"],
    dataset_root=root,
)
x, y = ds[0]  # x: float32[4,2560]; y: int64 0/1; unknown不返回
ds.close()
```


## 本批保守恢复规则

恢复版本保留原始候选凭证。所有显式ChannelFail在参考覆盖中的交集均为unknown，包括非输入通道的故障。仅接受已核实的缺失Machine字段质量标记，以及恰好超出记录结束1秒的设备故障端点；仅掩码相交部分，不移动事件起止。原生NotScored分期保持未知，不能作为阴性。

|原始记录|气流传感器|适配版本|
|---|---|---|
|00001026-100507|Pressure|psgaudio_quality_v2|
|00001131-100507|Thermistor|psgaudio_recovery_v5|
|00001355-100507|Thermistor|psgaudio_recovery_v5|
|00001392-100507|Thermistor|psgaudio_recovery_v5|
|00001394-100507|Pressure|psgaudio_gap_v4|
|00001590-100507|Pressure|psgaudio_quality_v2|
|00001611-100507|Pressure|psgaudio_quality_v2|
|00001626-100507|Pressure|psgaudio_quality_v2_extension|
|00001632-100507|Pressure|psgaudio_recovery_v5|

00001394-100507保留原始19075–19732秒的657秒采集缺口。缺口占位值为float32，但四通道有效掩码全部为false、参考为unknown；没有插值、压缩时间轴或移动事件。所有80秒输入窗口均避开此缺口。

恢复候选的独立掩码、通道和时间核验凭证与确切执行源码均有SHA256绑定。新增记录不代表整夜完全有效，参见逐条窗口数和有效掩码。

## 来源与许可

[PSG-Audio官方数据](https://doi.org/10.11922/sciencedb.00345)，Georgia Korompili及合作者提供，数据许可[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。本目录按各记录显式传感器域提供归一化信号、原生事件区间和窗口计划；署名及原始来源权利保留。287条为当前官方V3目录核查结果，不能直接当作原论文样本量或最终可用数量。

请引用原作者数据描述论文：[PSG-Audio, a scored polysomnography dataset with simultaneous audio recordings for sleep apnea studies](https://doi.org/10.1038/s41597-021-00977-w)，Scientific Data (2021)，以及数据DOI。

`distribution_manifest.json`绑定所有发布文件；`final_reader_CPU_validation.json`记录逐窗与模型接口验收。正式上传和全部对象独立网络回读状态见 `publication_verification.json`。
