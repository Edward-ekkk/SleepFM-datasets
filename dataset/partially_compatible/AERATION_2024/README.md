# AERATION 2024 — pressure, airflow and independently clocked devices

## 原件下载

[原始压力与气流 CSV（Subject1_FEM_raw）](<https://physionet.org/files/respiratory-heartrate-dataset/1.0.0/PQ_rawData/Subject1_FEM_raw.csv>)

发布呼吸操作实验的原始及处理后导出。项目核过 3 人各一项试验。该实验未提供整夜四通道与人工睡眠呼吸事件。

[发布方说明](<https://physionet.org/content/respiratory-heartrate-dataset/1.0.0/>) · [项目文件清单或核查记录](<PAYLOADS.json>)

<!-- task-usability-current -->
**用途排查（2026-12-07）：其他模态/监护时序：辅助研究或读取诊断。**

按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：3人3试验压力/气流试读及原始设备回查；分离补零、非均匀时钟与错误RR列，缺目标四路与睡眠事件

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

**部分符合：完成固定3人3次试验的原始压力／校准压力／处理后多设备表核查，并回查对应设备原件。17个原始发布文件共100,535,976字节，按CC BY 4.0保留在本目录。不是17条独立记录，也不是3个睡眠夜。**

[PhysioNet官方发布](https://physionet.org/content/respiratory-heartrate-dataset/1.0.0/) · [数据DOI](https://doi.org/10.13026/e4dt-f689) · [数据论文](https://doi.org/10.1016/j.dib.2024.110386)。Ella F. S. Guy、Isaac L. Flett、Jaimey A. Clifton等在新西兰Canterbury采集20名成人清醒坐位CPAP/PEEP、主动屏气和用力呼气试验，每人3次。采用面罩、Venturi压差流量装置、Dräger PulmoVista 500 EIT、自制ECG/PPG和Garmin心率带。

| 项目 | 本次文件证据 |
|---|---|
| 固定选择 | 全部60个处理表按受试者编号和试验名排序，取首／中／末：1号FEM、10号PEEP_BH、20号PEEP_BH；未取得全部20人的数据 |
| 下载 | 3套ADC原表、校准压力表、处理后表共9个CSV；额外4个同批人员设备原件用于回查，另有2份作者代码、README和许可。17文件均核官方SHA256 |
| 原始压力 | 同一试验的三种发布形式只计1条。ADC→cmH2O校准和Venturi压差→L/s计算与作者公式逐点一致；没有执行作者脚本 |
| 实际有效采集区间 | 原始压力采集跨度58.522、348.520、348.527秒，共755.569秒；文件预分配尾部不计采集时长 |
| 原件中的填充 | 原始ADC表尾部138、98、98行是作者预分配零值，时间变成约−1.48秒；处理后表又把短通道补零至最长通道行数。这些不是已证实的设备掉线或ADC削顶 |
| 时间轴 | 压力名义100Hz，但三条采集区间分别有2、14、57次重复时间戳；最大步长34、114、383ms。保留原时钟，不用等间隔100Hz替换 |
| 多设备 | 压力/气流、EIT总体充气、ECG、PPG、心率带各有时间列；表中同一行不代表同一时刻。PPG不是SpO2，心率带不是胸腹呼吸带 |
| 确认的原始间隔 | 20号ECG/PPG分别有35.508/35.667秒原始时间间隔，处理表完整片段与原始设备文件逐值一致；间隔跨350秒试验边界，末端包含一个380.637秒点，不能声称试验内部发生35秒传感器故障 |
| 确认的错误列 | 10号、20号处理表的HRB RR Interval列实际为原始行号，作者代码第233行也如此赋值。原始rr_ms另有其值；读取器标记该列不可作真实RR间期，不静默替换 |
| 其他边界 | 10号心率带时间从−815.952秒开始；原始心率带使用无日期的12小时式时间文本，压力使用24小时式。当前不自动平移，也不宣称独立硬件同步已核实 |
| 标注 | Inspiratory Indicies是算法呼吸索引，主动屏气是实验任务，没有人工睡眠apnea/hypopnea；临床监督窗口0 |
| 去重 | 同批ADC/校准/处理表及回查文件均合并到原试验；三条同模态整段值未发现精确重复。与其他Canterbury试验的人群重叠及完整训练集去重尚未排除 |

此来源可以研究压力/流量转换、不同设备时间轴及读取阶段的填充识别。没有TimeBase要求的四个目标实测通道和人工睡眠事件，严格准入0、新推理0。原始值与表结构都保留，读取器同时返回带明确填充标记的各模态视图，不把导出补零变成质量标签。

```python
from dataset.scripts.aeration_native_reader import read_pressure, read_processed, read_raw_device
raw = read_pressure('data/PQ_rawData/Subject20_PEEP_BH_raw.csv')
t = raw['acquired_time_seconds']  # 原件时钟，含重复时间点
r = read_processed('data/Processed_Dataset/ProcessedData_Subject20_PEEP_BH.csv')
flow = r['modalities']['pressure_flow']  # 单独time_seconds，不按总表行号对齐
# r['source_matrix']保留原表；临床事件标签为None，错误RR列有明确标志。
```

[文件与官方哈希](PAYLOADS.json) · [原始许可](data/LICENSE.txt) · [逐记录审计](../../catalog/two_tier/round024/AERATION_native_audit.json) · [原设备时间/RR回查](../../catalog/two_tier/round024/AERATION_raw_clock_and_RR_audit.json) · [读取器](../../scripts/aeration_native_reader.py) · [来源身份](metadata.json)

[公开文件体回读](../../catalog/two_tier/round024/PUBLIC_BODY_READBACK.json)：在固定发布提交b8fa472e匿名下载3个完整文件，与官方哈希一致；范围是3个所选文件，不是全17文件的新一轮回读。
