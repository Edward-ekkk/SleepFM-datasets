# 按训练质量重新筛选的记录

2026-12-02：原1,475条技术可读记录逐条复查，**1,093条通过新训练质量门槛，382条未入选**。目标2,000条，仍缺907条。计数单位为规范原始采集记录，不是独立人数、滑窗或评分版本。

## 固定准入标准

沿用公开免申请、真实四通道、原始完整性、人工事件来源及原生时轴、信号QC、未知标签掩码、去重、CPU接口验证和可复现发布要求，再同时要求：

1. 至少 **4小时不重复的有效监督时间**，即至少 **1,440个10秒监督窗口**。
2. **有效四通道输入窗 / 裁掉首尾各15分钟后所有可能的80秒窗 ≥80%**。
3. **已知标签监督窗 / 有效四通道输入窗 ≥80%**。
4. 新生儿单独保留，不计入本轮成人目标；所有保留来源必须显式选择实验域。

这些是新增的项目数据质量要求。模型代码只规定窗口输入和损失，并没有每夜4小时或80%的硬要求；不能把这套阈值说成已经验证的最佳值或临床指南标准。[冻结策略](POLICY.json)记录理由和边界，[实际模型需求](MODEL_REQUIREMENTS.json)记录源码哈希，[阈值敏感性](THRESHOLD_SENSITIVITY.json)只报告其他阈值的计数，不改变本次规则。

有效监督时间按已知目标区间[起点+40,起点+50)的并集计算；**不能用80秒乘窗口数**，也不等于睡眠时长TST。没有阳性事件的可靠阴性记录仍可入选；训练池必须同时有两类，不对每条记录强求人为类别平衡。

## 结果

|数据源|旧技术池|新准入|未入选|监督窗口|有效监督h|
|---|---:|---:|---:|---:|---:|
|[APSAA](records/APSAA.md)|32|31|1|73,296|203.60|
|[OSASUD](records/OSASUD.md)|30|24|6|67,932|188.70|
|[PHYSIONET_2018](records/PHYSIONET_2018.md)|993|978|15|2,310,250|6417.36|
|[PSG_AUDIO](records/PSG_AUDIO.md)|278|4|274|6,466|17.96|
|[PSG_IPA](records/PSG_IPA.md)|10|0|10|0|0.00|
|[UCDDB](records/UCDDB.md)|25|25|0|57,093|158.59|
|[isleeps_combined](records/isleeps_combined.md)|88|31|57|72,272|200.76|
|[neonatal_robin](records/neonatal_robin.md)|19|0|19|0|0.00|

通过记录共 **2,587,309个监督窗口、7,186.97小时不重复目标时间**；阴性2,323,807，阳性263,502。完整逐记录结果按上表链接查看。未入选原因有重叠，不能把各原因次数相加当成独立记录数。

**1,093条不是可无条件混合训练的同质队列。** 其中978条PhysioNet2018属于气流类型未明确、诊断/CPAP混合域，应单独做域实验；其余115条也分热敏、鼻压力、卒中及呼吸多导域。准入只保证本项目已核实的原生事件窗口接口及质量门槛，未证明与MESA/MrOS的AHI3A、设备或人群等价。APSAA的31条需先按官方条款重建私有缓存，不能直接从GitHub取得波形。

## 清单与读取

- [registry.jsonl](registry.jsonl)：仅1,093条入选记录，含窗口/时长/类别/来源哈希及必选域。
- [ALL_RECORD_METRICS.jsonl](ALL_RECORD_METRICS.jsonl)：全部1,475条精确统计。
- [held_records.jsonl](held_records.jsonl)：382条未入选及原因。
- [SUMMARY.json](SUMMARY.json)：逐来源、逐域、类别和去重范围。
- [METRICS_VERIFICATION.json](METRICS_VERIFICATION.json)：全部窗口计划逐件SHA256复核及统计验证。
- [READER_VERIFICATION.json](READER_VERIFICATION.json)：本轮读取测试范围和结果。
- [source_technical_index.json](source_technical_index.json)：原1,475条历史技术池的冻结索引，不是当前准入入口。

先按来源README下载需要的波形与计划。使用新读取器显式选择原始记录及域；被排除记录将被拒绝：

```python
from pathlib import Path
import sys
sys.path.insert(0, str(Path('dataset').resolve()))
from experiment_ready.training_ready_v2.reader import TrainingWindowDataset

ds = TrainingWindowDataset(
    dataset_id='UCDDB', record_ids=['ucddb002'],
    domain='adult_thermal_legacy_native_manual',
    dataset_root=Path('dataset'),
)
x, y = ds[0]  # numpy float32 [4,2560], int64 scalar
print(len(ds), ds.class_counts, ds.metadata(0))
ds.close()
```

输出通道顺序Flow/SpO2/Thor/Abdo，32Hz、80秒上下文、10秒步长。参考选择遵循原冻结registry的第一份已准入人工参考，未为扩大数量挑选覆盖最好的评分者。读取器按原始记录ID二次限制，避免仅按人组选择时意外带入未通过的其他夜晚。

## 验证边界

继承已有来源QC，不等于本轮逐样本重新人工判读伪迹。原1,475条规范键和归一化波形SHA256均唯一；去重继承已登记5,542条MESA/MrOS波形及逐批公开比较对象。SHHS仅8,020条原EDF容器哈希对照，未完成全量波形比较，跨来源同一人的身份也未全部证实。没有新训练结果、模型性能增益或自动训练/验证/测试划分。

旧目录保留审计原件和读取代码；其中的历史“FINAL”只表示旧技术协议通过，不能绕过当前v2清单计入目标。只有新registry列出的记录才算本轮训练质量准入。
