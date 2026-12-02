# Respiration insomnia / PSG-IPA：当前 TimeBase 读取入口

这里保存第二批独立验收结果，协议为 `additional_native_window_v1`。正式数量和逐记录结论见 [READY_RECORDS.md](READY_RECORDS.md) 与 [admission.json](admission.json)。事件监督只读取 [registry.jsonl](registry.jsonl)，信号推理只读取 [inference_registry.jsonl](inference_registry.jsonl)。[source_records.jsonl](source_records.jsonl) 是源数据检查过程记录，不能作为已准入清单。

## 四通道和时间轴

| 来源 | Flow / SpO2 / Thor / Abdo | 原始采样率 Hz | 时间轴和标签结论 |
|---|---|---|---|
| Respiration insomnia | FlowTh / SpO2 / Thorax / Abdom | 32 / 4 / 32 / 32 | 同一编号四组 MAT 向量等长，采用共同 sample0 导出约定；缺少独立绝对起点，事件和人工睡眠监督全部 HOLD |
| PSG-IPA | Resp nasal / SaO2 / Resp chest / Resp abdomen | 256 / 4 / 32 / 32 | 连续信号 EDF 与注释 EDF 起始头一致；从原始 TAL 的十进制时间计算精确 32Hz 边界 |

本次失眠库使用下载原件中的 **热敏 FlowTh**，旧版 `processed/respiration_insomnia_32hz` 使用的 PressureFlow 不会混入本入口。82 条记录的四个源 RAR 均重新核验官方登记的大小和 SHA，并逐条解码。失眠库按共同导出起点读取信号；这不能独立证明各传感器的绝对采集时钟。先前由 SpO2 拟合出的偏移和 0.25–0.75 秒不确定性不是经过认证的误差界，不能据此产生精确监督标签。

PSG-IPA 的 Flow 为**鼻压力**，须显式设置 `allow_pressure_flow=True`。与热敏输入形状相容不代表传感器、生理带宽和标签定义一致。全部20个原始信号 EDF、500个注释 EDF 及其500个 TXT 的官方 SHA 已重新核验，所有 TAL 重新解析；没有发布包含身份字段的原始 EDF 头。

多数据块注释的后续时间标记仍是整夜起点的相对时间，代码不重复叠加块偏移。SN5_LimbMovements 的 manual:7 存在两个完全重复的低通气 TAL 行；源审计保留重复行计数，窗口目标按区间并集计算，不能用重复行直接计 AHI。[逐评分审计](evidence/psg_scoring_audit.jsonl) 和 [精确区间](evidence/psg_exact_intervals.jsonl) 可追溯这些处理。

## 窗口和可选评分

输入为 float32 `[4,2560]`，顺序 Flow、SpO2、Thor、Abdo，32Hz，80秒，步长10秒，两端各舍弃900秒。中央 `[40,50)` 秒内连续160个阳性采样点才产生标量1。只有整段80秒四路信号都有效才保留；不以80%的有效率代替完整上下文。

呼吸信号使用当前项目的 robust95 归一化：在裁边后的四路共同有效样本中，选取距离均值最近的95%，使用样本标准差。SpO2 在原采样点保持并转换为0–1。PSG 鼻压力降采样会把 ADC 饱和样本所影响的完整 FIR 支持区间一并排除。失眠库排除非有限值、无效血氧及导出值绝对值达到999.99的呼吸样本。此检查不能覆盖所有设备伪迹。

PSG-IPA 的来源说明给出了四种评分任务及其预填临床上下文；本入口区分以下用途：[PhysioNet 原始说明](https://physionet.org/content/psg-ipa/1.0.0/)。

- `Resp_events` 的5条记录：12份 `manual:1` 到 `manual:12`、12份 `semiauto:1` 到 `semiauto:12`，必须明确指定一份。`auto:0` 仅保存用于对照，读取器拒绝用作人工真值。
- `Limb_movements` 的5条记录：`clinical_context` 是固定临床呼吸事件参考。24份专家视图的去重后临床事件、分期和开关灯区间已经比较一致，不能当成24份独立呼吸评分。
- 其余10条 EEG/分期任务记录：缺少该任务对应的呼吸真值，不能进入事件监督。

事件监督仅覆盖床上时间内、中央10秒全部有已知睡眠分期的窗口。觉醒或未知中心保持 `-1` 并从监督读取中排除，不补为阴性。自动评分、人工和半自动评分不自动投票，也不自动混合。不同评分视图不是新增受试者；SN编号跨任务重置，不能仅凭同号认定同人。规范记录数也不能直接写成已独立核实的人数。

## 下载与检查

在仓库根目录执行；运行读取器只需 NumPy。重建源数据需要 `dataset/requirements.txt` 中的科学计算依赖及可读取 RAR 的 libarchive/bsdtar。

```bash
git lfs install
git lfs pull --include="dataset/experiment_ready/additional_v1/**"
python dataset/experiment_ready/additional_v1/verify.py
```

校验绑定清单、源审计、去重结论、精确窗口数学证明和实际 LFS 数据 SHA。只下载了指针时会直接报错。这个入口不修改上一批113条记录的冻结清单。

## 直接读取

```python
from pathlib import Path
import sys
sys.path.insert(0, str(Path("dataset").resolve()))
from experiment_ready.additional_v1.reader import AdditionalWindowDataset

base = Path("dataset/experiment_ready/additional_v1")
ds = AdditionalWindowDataset(
    base / "registry.jsonl",
    dataset_id="PSG_IPA",
    person_ids=["PSG_IPA:SN2_Respiration"],
    mode="supervised",
    reference="manual:1",
    allow_pressure_flow=True,
)
x, y = ds[0]   # float32 [4,2560]；np.int64 标量 0/1
meta = ds.metadata(0)
```

返回值可供现有 `timebase_window_current_v1.train.loader`、`predict_dataset` 和 `focal` 使用。`Limb_movements` 记录需指定 `reference="clinical_context"`。示例是明确选取一个记录，不能据此生成训练/验证划分。

失眠库只能读取信号：

```python
signal_ds = AdditionalWindowDataset(
    base / "inference_registry.jsonl",
    dataset_id="respiration_insomnia",
    person_ids=["respiration_insomnia:normal_01"],
    mode="inference",
)
x = signal_ds[0]
```

推理路径只解码信号及输入起点，不加载事件/分期标签数组。PSG的推理同样要选择鼻压力域，但不指定评分参考。读取器限制记录缓存大小，不一次载入全部整夜波形。

## 去重和实验边界

[去重报告](evidence/duplicate_report.json) 给出逐记录结论、实际覆盖数、控制试验与证据哈希。比较范围包括新增记录内部、此前25条UCDDB及100条iSLEEPS原始记录、当前登记的1,874条MESA和3,668条MrOS。源文件和共同物理信号哈希用于检查完全相同的数据，分散600秒片段的全偏移检索用于发现裁剪、改头、缩放或反极性后的波形复用。

实际执行的信号特征、全部粗筛峰及完整32Hz FFT相关计算见 [dedup_algorithm.py](dedup_algorithm.py)；[源码提取绑定](evidence/published_dedup_algorithm_binding.json) 记录与审计代码的对应关系。服务器调度路径和已有队列逐人的明细保留在本地审计目录。

粗筛保留所有达阈值局部峰，不设数量上限，再比较32Hz的每个细偏移；任一呼吸导联相关系数达到0.95仍作为待核候选，两个呼吸导联在相同偏移超过0.995为强候选。三个时段均有可检索模板；normal_13 第一时段血氧不合格，仍有三时段胸带及另两时段血氧模板。

这是指定时长、阈值和已读波形范围内的重复筛查，不能排除更短片段、复杂变换或同人不同夜。SHHS仅复核已有8,020条原始EDF哈希覆盖与PSG原始EDF的完全一致性；MAT不与EDF容器哈希作可比性断言，没有声称完成SHHS波形去重。既有MESA/MrOS内部已知重复、MrOS跨访视人组关系继续沿用旧审计，不据此重新分配样本。

人工睡眠接口 `manual_sleep_coverage(record_id, reference=...)` 返回所有信号有效目标时间的已知/未知覆盖，不从监督窗口数估算 TST；存在未知秒时完整 TST 返回 `None`。这里的目标时间覆盖不是整夜临床TST。没有验证临床AHI、AHI3A定义等价、人群独立性或跨域性能。

[实际CURRENT数学验证](evidence/actual_current_math_validation.json) 覆盖所有候选窗口和评分视图；[实际CPU验证](evidence/actual_current_cpu_validation.json) 使用当前84,082参数模型与正式读取器，验证张量、预测接口和标量损失。模型为新初始化CPU实例；未训练、未加载检查点、未更改既有模型或划分。

失眠数据原始来源与引用：[Mendeley Data v2](https://data.mendeley.com/datasets/zt4rgyf5yf/2)，Rezaei与Khazaie，CC BY 4.0。PSG-IPA：[PhysioNet v1.0.0](https://physionet.org/content/psg-ipa/1.0.0/)，Alvarez-Estevez，CC BY 4.0。引用研究时同时遵循各来源要求。
