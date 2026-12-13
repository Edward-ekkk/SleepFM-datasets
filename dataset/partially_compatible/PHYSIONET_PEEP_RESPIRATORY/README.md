# PEEP expiratory occlusion — pressure, flow and chest/abdomen circumference

## 原件下载

[作者实测压力、气流原件 Subject1_raw.csv](<https://physionet.org/files/respiratory-dataset/1.0.0/PQ_rawData/Subject1_raw.csv>)

受控清醒实验的原始压力与气流另存于 PQ_rawData，作者另发布包含呼吸带等的处理后数据。干预是正压及呼气阻断，缺夜间临床事件标签。

[原始 CSV 目录](<https://physionet.org/files/respiratory-dataset/1.0.0/PQ_rawData/>) · [作者处理后数据目录](<https://physionet.org/files/respiratory-dataset/1.0.0/Processed_Dataset/>) · [发布方说明](<https://physionet.org/content/respiratory-dataset/1.0.0/>) · [项目文件清单或核查记录](<PAYLOADS.json>)

<!-- task-usability-current -->
**用途排查（2026-12-07）：其他模态/监护时序：辅助研究或读取诊断。**

按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：历史排除来源恢复：3条压力/流量/胸腹围记录已核，1旧2新；缺SpO2与睡眠事件，处理时间轴为作者重建

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

**部分符合：恢复此前因缺SpO2和人工睡眠事件而排除的来源。已核固定1、40、80号三人的3条记录；1号复用旧原件，真正新增原始参与者记录为2条。不能把9个波形CSV、呼吸索引或不同发布形式累计成9条记录。**

[PhysioNet](https://physionet.org/content/respiratory-dataset/1.0.0/) · [数据DOI](https://doi.org/10.13026/d767-e709) · [论文](https://doi.org/10.1016/j.dib.2023.109874)。Ella F. S. Guy等在Canterbury对80名成人进行清醒坐位CPAP/PEEP和快速呼气阻断试验，记录Venturi压力/流量、机械卷尺式胸腹围和EIT充气信号。实验阻断不是睡眠呼吸暂停诊断。

| 项目 | 固定三条核查 |
|---|---|
| 原件范围 | 3套ADC/编码器原表、校准单位表、处理后表，共9个CSV；另3份作者代码、README和许可，共14文件89,321,338字节，均与官方SHA256一致；其他77人的文件未下载 |
| 旧件复用 | 1号旧处理表13,175,069字节与当前官方哈希相同，从已有D盘档案复用，没有重新下载；新增的是40号和80号记录以及试读所需的其他发布形式 |
| 真实通道 | 压力、吸/呼气压差、胸腹围编码器；由压差计算流量、编码器计算围长。胸腹运动是机械卷尺测量，不是RIP；没有SpO2 |
| 原始采集跨度 | 1/40/80号分别1198.517、1198.520、1198.521秒，约20分钟/人；没有睡眠时长或整夜AHI依据 |
| 数值/单位转换 | 9个CSV全数组与独立CSV解析一致；ADC→压力、编码器→围长、作者偏置校正后的Venturi气流计算均验证通过；未执行作者脚本 |
| 原始时间 | 有31、0、23次重复时间点；最大步长34、20、66ms，均保留。尾部120、124、119行是未写入的预分配区，不是采集掉线；采集区未发现0/16383压力ADC端点 |
| 处理后时间 | 作者用100Hz重建轴，再做EIT对齐及裁剪；三条处理表分别裁去前43、64、73个原样本，压力和胸腹围与剩余原表逐值相同 |
| 时间差 | 去除起点偏移后，原时钟与重建时钟的最大偏差约0.268、0.231、0.271秒；处理表规则采样不能证明原始采集无抖动 |
| EIT | 这里只取得处理后的总体充气信号，51,000、50,200、50,150点；50Hz单独时间轴，表尾补零不计真实信号。原始EIT二进制未下载，不宣称重新核过硬件同步 |
| 标签/单位边界 | Inspiratory Indicies为算法生成的呼吸索引，不是人工睡眠事件。胸部深度/宽度列头写mm而作者代码注释写cm，保留原值并标记单位冲突，不自动改倍率 |
| 去重 | 同人ADC/校准/处理版本合并计数，3条五路原始数值整体哈希无精确重复；与其他Canterbury队列的人员交集及完整训练集去重未解决 |

可以用于气流与胸腹机械传感器差异、原始时钟和作者导出流程研究。缺少完整目标四路和人工睡眠事件，当前不能直接用于TimeBase既定监督训练。严格准入、旧1475条修复、新模型推理均为0。

```python
from dataset.scripts.peep_native_reader import read_native, read_processed
r = read_native('data/PQ_rawData/Subject40_raw.csv')
t = r['acquired_time_seconds']  # 保留原始时钟；source_matrix保留预分配尾部
p = read_processed('data/Processed_Dataset/ProcessedData_Subject40.csv')
# p的100Hz轴为作者生成，EIT另有时间列；不能把算法吸气索引当作临床事件。
```

原件采用CC BY 4.0，保留作者README、许可及未修改文件。[原件清单](PAYLOADS.json) · [许可](data/LICENSE.txt) · [逐记录审计](../../catalog/two_tier/round025/PEEP_native_audit.json) · [旧文件复用](../../catalog/two_tier/round025/PEEP_EXISTING_RECORD_RESTORATION.json) · [读取器](../../scripts/peep_native_reader.py) · [历史排除证据](metadata.json)

[公开文件体回读](../../catalog/two_tier/round025/PUBLIC_BODY_READBACK.json)：固定提交6c0b6652的3个完整文件匿名下载后核官方SHA256通过，包含复用的1号处理表及80号原始/处理表。
