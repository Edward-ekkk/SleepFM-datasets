# PhysioNet 2018 · event2000_physionet_b010

本批次含 16 条原始采集记录，40,355 个信号有效窗口、37,611 个已知事件监督窗口。阴性/阳性窗口为 34,123/3,488。记录计数与窗口计数分开；没有训练或修改既有数据划分。

## 已完成的验证

原件通过发布者 SHA256、MAT/WFDB 结构及全部13路原生信号检查。导出的模型输入仅为 `[AIRFLOW, SaO2, CHEST, ABD]` 对应的 `[Flow, SpO2, Thor, Abdo]` 四通道，float32 `[4,2560]`、32 Hz、80秒上下文、中心40–50秒目标、10秒步长、两端各去900秒。呼吸信号采用与当前 TimeBase 一致的 robust95 归一化，血氧按百分比除100；无效样本和重采样滤波支持范围受掩码约束。

原始 WFDB 的呼吸暂停/低通气起止区间用于二分类；挑战赛的 arousal 向量不充当呼吸暂停真值。中心10秒内须有连续5秒事件方为阳性。原始标签不明确、分期导出边界冲突以及短于5秒的原生阳性事件所影响的窗口均保留 unknown，不进入损失。所有归一化样本、输入起点和监督目标已与冻结的实际 CURRENT 实现比较；最终读取器逐一核对全部窗口，并对每条记录运行84,082参数模型的CPU前向和有限损失检查。

去重覆盖5,542条既有 MESA/MrOS 原始四通道比较源、305条此前公开准入记录，以及本次冻结的 1258 条新增候选。文件指纹与每条查询三个600秒时段的波形搜索均未留下待解决候选；检测对时移、符号翻转、增益和偏移的正对照通过。详细阈值和范围见 `duplicate_review.json`。尚未进行SHHS完整波形比较；不能由本次筛查证明任意短裁剪、不规则时间变形或不同夜晚同一个人完全不存在。

## 使用范围

本批使用单独的unknown标签适配版本：原生resp_cheynestokesbreath、resp_partialobstructive和resp_hypoventilation标记不归入已验证的暂停/低通气二分类；其完整区间及相交的中心目标窗口均保留unknown，不能成为阴性。四类已确认阳性映射不变，事件时间不移动；原v1失败凭证保留。

这是MGH成人、诊断夜与CPAP混合的原生标签域。AIRFLOW的具体传感器类型、逐夜治疗时段及其与MESA/MrOS AHI3A的等价性尚未确认；读取时必须显式选择域和原生参考。组织者论文将CHEST/ABD列为呼吸信号，区别于颏肌EMG。没有把这些新记录自动合并进既有训练集，也没有准入临床AHI、全夜TST或人工睡眠覆盖真值。

若工作区只有Git LFS指针，先在仓库根目录运行：

```powershell
git lfs pull --include="dataset/experiment_ready/event2000_physionet_b010/**"
```

在仓库根目录运行以下Python示例，返回可直接交给TimeBase的NumPy窗口：

```python
import importlib.util, json
from pathlib import Path
root = Path("dataset").resolve()
batch = root / "experiment_ready/event2000_physionet_b010"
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

进行任何训练前，应自行确定并固定按来源人物分组的训练/验证/测试划分。`person_group_id`在本批次仅绑定原始记录，跨夜人物身份未独立核验。

## 来源与许可

[PhysioNet Challenge 2018 v1.0.0](https://physionet.org/content/challenge-2018/1.0.0/)，Ghassemi、Moody、Lehman、Mark、Clifford等，MGH/MIT提供。数据许可为[Open Data Commons Attribution License v1.0](https://physionet.org/content/challenge-2018/view-license/1.0.0/)。本目录的归一化信号、窗口计划和区间导出为适配产物；原始数据及其许可、署名权利保留。本项目不代表原作者认可。

请引用：Ghassemi MM et al. *You Snooze, You Win: the PhysioNet/Computing in Cardiology Challenge 2018*. Computing in Cardiology 45 (2018). [doi:10.22489/CinC.2018.049](https://doi.org/10.22489/CinC.2018.049)，以及来源页面列出的PhysioNet标准引用。

`distribution_manifest.json`绑定服务器验证后的全部有效负载和审查证据；`final_reader_CPU_validation.json`记录发布前的逐窗与CPU检查，不能单独作为已上传证明。正式发布及远端完整回读状态见同目录的 `publication_verification.json`。
