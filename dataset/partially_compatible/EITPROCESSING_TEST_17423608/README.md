# EITprocessing测试数据 — Dräger部分已核

<!-- task-usability-current -->
**用途排查（2026-12-07）：其他模态/监护时序：辅助研究或读取诊断。**

按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：Dräger六导出全帧独立读取；跨午夜两版本同记录去重；气流缺失、压力不配对，无睡眠事件

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

**部分符合：取得六份Dräger原始导出，逐帧独立解码通过。两份跨午夜文件是同一次记录的不同软件导出版本，计入同一组；六个文件只形成五个内容组，不能当六名受试者或六夜PSG。**

[官方发布](https://zenodo.org/records/17423608)，Peter Somhorst / Erasmus MC，2025年10月、v1.0、CC BY 4.0。健康志愿者数据为软件测试采集，部分从其他数据选择而来，来源说明已获受试者及数据所有者公开许可。受试者人数及跨来源人员身份没有完整列表，仍未确认。

原发布有12个文件，含Dräger、Sentec、Timpel三种设备。本轮先固定抽Dräger文件名首、中、末三份，独立解码通过后补齐六份Dräger文件，共105,985,360字节。Sentec的a/b是同一记录的分段，Timpel文件较大；它们本轮未下载，也不计入已核数量。官方描述把两种time_wrap导出重复写为v120文件名，实际文件清单及内容已分别核对。

| 导出文件（省略draeger_前缀） | 帧数 | 首末时间跨度/秒 | 时钟核查 |
|---|---:|---:|---|
| 20Hz_healthy_volunteer.bin | 6920 | 345.95 | ALREADY_MONOTONIC |
| 20Hz_healthy_volunteer_fixed_rr.bin | 7340 | 366.95 | ALREADY_MONOTONIC |
| 20Hz_healthy_volunteer_pressure_pod.bin | 1320 | 65.95 | ALREADY_MONOTONIC |
| 20Hz_healthy_volunteer_time_wrap_v120.bin | 2460 | 122.95 | MIDNIGHT_DIAGNOSTIC |
| 20Hz_healthy_volunteer_time_wrap_v130.bin | 2460 | 122.95 | MIDNIGHT_DIAGNOSTIC |
| 50Hz_healthy_volunteer_pressure_pod.bin | 3700 | 73.98 | ALREADY_MONOTONIC |

上述跨度不是人工睡眠时长或可监督时长。每帧是32×32重建阻抗图像，保留时间、未命名字段、设备极值标志、事件编号及原文、时序错误标志、52或58个Medibus字段。全体帧和字段均经NumPy与独立struct解码逐值一致；所有影像值有限，时序错误标志为0。

| 项目 | 结果及使用限制 |
|---|---|
| 采样及跨午夜 | 四份非跨午夜记录的实际时戳符合20或50Hz；两种跨午夜导出都在零基索引1496之后回零。另给加一天的诊断轴，步长约0.05秒，无额外间断；原始时轴始终保留，无日期可用于跨设备对齐 |
| 版本去重 | v120/v130的完整影像及原始时间数组完全相同，虽然文件SHA不同；按同一内容组计数，其余全影像哈希不同。尚未做裁剪/时移匹配、人员或训练集去重 |
| 标准气流等字段 | 气道压力、气流、容量、三种CO2字段全是来源读取器定义的缺失哨兵；不能因为列存在就声称有真实气流 |
| 数值有效性 | 多个其他Medibus参数恒为−1000，虽未触发来源的＜−1e30哨兵规则，也不能当成物理有效值。读取器明确区分“未命中哨兵”与“生理有效” |
| pressure pod | 两份文件的附加压力数据被作者明确注明与受试者呼吸无关。50Hz文件四个附加压力字段各有2个哨兵点；保留原值，不插补、不当成配对气流真值 |
| 条件及标签 | 来源包含混乱呼吸、讲话、运动、固定呼吸节律及床垫充气标志。设备极值、记录标记和约两分钟的操纵阶段均不是人工睡眠呼吸事件，不生成临床阳性标签 |

该源可用于设备格式、时钟回零和记录版本去重研究。没有目标四通道组合、人工睡眠呼吸事件或睡眠分期，不能直接推理当前TimeBase。临床监督窗口不适用；严格准入、旧1475条修复及新模型推理均为0。

```python
from dataset.scripts.draeger_eit_native_reader import read_draeger_eit, diagnose_midnight_wrap
r = read_draeger_eit('data/draeger_20Hz_healthy_volunteer_time_wrap_v130.bin')
original_time = r['raw_seconds_of_day']
diagnostic = diagnose_midnight_wrap(original_time)  # 单独返回，不覆盖原时轴
# r['medibus_present_by_upstream_sentinel'] 不是生理有效性判定。
```

原件按CC BY 4.0保留来源署名。[读取格式依据](https://github.com/EIT-ALIVE/eitprocessing/blob/main/eitprocessing/datahandling/loading/draeger.py)来自Apache-2.0项目，固定Git blob见证据，未执行上游代码。

[原件清单](PAYLOADS.json) · [全帧审计与去重](../../catalog/two_tier/round031/DRAEGER_EIT_full_native_audit.json) · [原始元数据](../../catalog/two_tier/round031/ZENODO_17423608_primary.json) · [字段定义](../../catalog/two_tier/round031/DRAEGER_FRAME_SCHEMA.json) · [读取器](../../scripts/draeger_eit_native_reader.py) · [来源身份](metadata.json)
