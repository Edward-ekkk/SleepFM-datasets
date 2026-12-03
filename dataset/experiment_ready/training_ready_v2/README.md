# 按训练质量重新筛选的记录

> **第252轮更新：最终准入仍为 HOLD。** 1,108条是历史质量清单，当前最终数量及实际剩余数待完整补审。非 GitHub 原论文和机构附件已继续核查，本轮没有新增准入或修复成功。详见 [第252轮来源与路由核查](../../catalog/event2000/evidence/round252_source_discovery.json) 和 [运行证据](../../catalog/event2000/evidence/round252_reference_and_runtime.json)；4h/1,440/80%/80%标准及训练读取门禁不变。

> **2026-12-03 当前状态：最终准入暂停。** 1,108条是保留的历史质量清单，当前最终完整验证数量待跨队列补审确定，目标仍为2,000条。`training_ready_v2/admission.json` 为 `HOLD_FINAL_VALIDATION_PENDING`；现有V2读取器应返回 `V2_ADMISSION_NOT_FINAL`，下方历史读取示例不能当作当前训练授权。不要改状态或绕过门禁。

SHHS“仅8,020个原EDF容器哈希”的旧描述仅代表历史阶段；当前已开展8,080参考的波形补审，并保留额外参考及全部MESA/MrOS、公开参考范围，仍未完成全量。历史source-specific读取示例亦不能绕过顶层暂停。

详见公开目录 `catalog/event2000/evidence/round251_validation_hold.json` 与 `round251_reference_and_runtime.json`。

## 当前去重补审状态（2026-12-03）

本目录的 **1,108 条是已有训练质量准入清单，尚不能表述为完成了本轮全部最终验证**。SHHS 扩展比对的真实对照暴露了旧粗筛固定 10 秒起点的漏检：一份时间移动 12 秒的相同信号未进入精比。修正版本已通过全部 18 批对照，正式波形比对正在进行；33 条保留参考的 65 个候选表示已完成转换核查，但尚未加入正在运行的参考计划。既有 MESA/MrOS 及逐批公开队列的粗筛范围仍需复核，不能据局部结果宣称全量完成。

上述发现尚未确认清单中出现新的重复记录。原始记录、标签、质量统计和读取代码保持不变；最终跨队列去重结论以补审证据为准。现阶段不得据此宣称跨队列完全独立或已经达到 2,000 条目标。[当前执行证据](../../catalog/event2000/evidence/round250_reference_and_runtime.json)和[持续工作清单](../../catalog/event2000/README.md)记录通过、保留及未完成的范围。

2026-12-02：原1,475条技术可读记录逐条复查后，结合15条同一原始记录的实测热敏气流适配修订，当前 **1,108条通过、367条未入选**。目标2,000条，仍缺892条。计数单位为规范原始采集记录，不是独立人数、滑窗或评分版本。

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
|[PSG_AUDIO](records/PSG_AUDIO.md)|278|19|259|33,651|93.48|
|[PSG_IPA](records/PSG_IPA.md)|10|0|10|0|0.00|
|[UCDDB](records/UCDDB.md)|25|25|0|57,093|158.59|
|[isleeps_combined](records/isleeps_combined.md)|88|31|57|72,272|200.76|
|[neonatal_robin](records/neonatal_robin.md)|19|0|19|0|0.00|

通过记录共 **2,614,494个监督窗口、7,262.48小时不重复目标时间**；阴性2,346,750，阳性267,744。完整逐记录结果按上表链接查看。未入选原因有重叠，不能把各原因次数相加当成独立记录数。

**1,108条不是可无条件混合训练的同质队列。** 其中978条PhysioNet2018属于气流类型未明确、诊断/CPAP混合域，应单独做域实验；其余130条也分热敏、鼻压力、卒中及呼吸多导域。准入只保证本项目已核实的原生事件窗口接口及质量门槛，未证明与MESA/MrOS的AHI3A、设备或人群等价。APSAA的31条需先按官方条款重建私有缓存，不能直接从GitHub取得波形。

## 同一原始记录的适配修订

初次审核为1,093条通过、382条未入选，保存在[初审历史](history/initial_1475/SUMMARY.json)。15条PSG-Audio记录改用同次采集的真实Thermistor通道后通过同一质量门槛，新增27,185个监督窗、75.5138889小时目标时间。原EDF/RML、人工事件掩码、事件区间和原始人组保持一致。旧鼻压力适配不作为另一条夜晚计数。

[ADAPTATION_REVISIONS.json](ADAPTATION_REVISIONS.json)绑定旧未入选记录、原生证据、新计划统计、完整去重、全部源读取窗口及匿名发布验证；[源批次](../event2000_psgaudio_thermal_v2_b000/README.md)保存真实文件。所有15条的旧、新人工掩码文件SHA256相同。记录`00001626-100507`旧参考名为`original_RML_manual_events_all_ChannelFail_unknown_v2`，通用热敏读取器使用`original_RML_manual_events_v1`标识；修订明确记录这个名称映射，其实际掩码仍按全部ChannelFail区间置未知，未放宽标签规则。

新增15条使用域`adult_PSG_Audio_thermal_original_RML_manual_reference`。当前PSG-Audio共19条：4条鼻压力、15条热敏，分别指定域。准入核验器会重新计算15个计划，并拒绝未知原始ID、重复适配、未完成发布或改变原始标签的修订。

## 清单与读取

- [registry.jsonl](registry.jsonl)：仅1,108条入选记录，含窗口/时长/类别/来源哈希及必选域。
- [ALL_RECORD_METRICS.jsonl](ALL_RECORD_METRICS.jsonl)：初次1,475条精确统计，保持字节不变；当前15条替代结果由修订清单绑定。
- [held_records.jsonl](held_records.jsonl)：367条未入选及原因。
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
