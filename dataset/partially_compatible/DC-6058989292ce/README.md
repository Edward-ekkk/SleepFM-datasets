# Gdańsk Respiratory Rhythm Phases Classification

## 原件下载

[acc_cough.csv 原始波形样例（项目镜像）](<https://media.githubusercontent.com/media/Edward-ekkk/SleepFM-datasets/dc4f39130812850844a321ed7dcb3de301f90a40/dataset/partially_compatible/DC-6058989292ce/data/inode_acc/raw/acc_cough.csv>)

作者发布了加速度或张力计采集的呼吸运动波形，以及配套的呼吸相位标签。学校的整包下载入口本次返回浏览器验证页。已从项目镜像完整下载全部 46 份原始 CSV 和 46 份标签 TXT，共 13,851,383 字节，逐文件长度和 SHA-256 都与作者 ZIP 的归档记录一致。相位标签对时仍有疑点，且缺少人工睡眠呼吸事件。

[按组下载全部 46 份 CSV 和 46 份标签](<../../catalog/cloud_archive/downloads/gdansk.md>) · [发布方说明](<https://doi.org/10.34808/ray2-4g53>) · [项目文件清单或核查记录](<PAYLOADS.json>)

<!-- task-usability-current -->
**用途排查（2026-12-07）：其他模态/监护时序：辅助研究或读取诊断。**

46组呼吸运动/相位材料可做波形诊断；标签时间支持未核，不能直接声称相位监督可用。

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

**部分符合：46 组原始传感器/标签文件均可读；原始波形与相位标签的时间支持仍须核实，不能直接用于 TimeBase 呼吸事件训练。**

[大学原始仓库](https://mostwiedzy.pl/en/open-research-data/respiratory-rythm-phases-classifiction-dataset,40910301641618-0) · DOI 10.34808/ray2-4g53 · [论文](https://doi.org/10.1038/s41597-025-04625-5)。CC0；首次归档时已从学校取得整包；本次复核的可用下载入口见页首。

| 项目 | 实际核查 |
|---|---|
| 采集 | Gdańsk University of Technology；作者报告 3 人、张力计和两类加速度计；受控呼吸动作、咳嗽及暂停，不是睡眠 PSG |
| 原件 | 完整 27,027,204 字节 ZIP 通过发布者 multipart ETag 和所有成员 CRC；GitHub 只发布唯一的 data 子树 92 文件 |
| 数量 | 46 原始 CSV + 46 标签 TXT；包含同步传感器及处理版本，不能计成 46 人或 46 独立睡眠夜 |
| 波形 | 12 个 iNode 加速度记录标称 25 Hz；11 个 WitMotion 加速度及 23 个张力计记录标称 10 Hz；单条实际跨度 120.449–603.920 秒 |
| 时钟 | 46 个原始及标签时间轴均严格递增；保留逐点不等间隔时间，标称频率不用于替换时间戳 |
| 标签 | 处理后数值、相位码、时间三列；原码 -1、0、1、2、999 全保留；999 为来源噪声标记，不等于设备掉线或削顶真值 |
| 关键缺项 | 没有气流/SpO2/独立胸腹带四路，没有人工睡眠 apnea/hypopnea 起止及分期 |
| 当前用途 | 原生呼吸运动、采样不均匀、相位/噪声方法研究；训练前须另核相位时钟及标签产生方式 |

## 时间与标签为什么暂不直接配给原始采样点

46 个标签序列都比原始序列短。44 个标签时间表对应原时间表前缀；另外 2 个原 CSV 无表头，标签时间表从原始第 2 点开始。读取器明确识别这两个文件并保留真正的第 1 个样本。

所附代码采用 valid 平滑、滑窗归一化，写标签时使用原时间表前缀；另有自动标注、模型标注、人工修改及按 0.1 秒最近时间转移标签的路径。代码证据提示处理后数值的时间支持可能不同于同一行原始值，但尚不能确认每个文件的全部处理来源，也未做物理时延修正。因此原始波形、处理后波形及来源标签分别返回，标签映射统一保持 HOLD，不自动平移、补尾或构造临床阴性窗口。

## 去重与可用计数

代码目录重复保存了同一套 92 文件；这些镜像不再上传、不再计数。46 个完整原始时间/数值数组没有精确重复，但这不证明独立受试者或无裁剪/时移重叠。作者宣称同步的传感器仍按配对模态处理，完整训练集去重未完成。

本批新增严格训练夜、事件监督时长和窗口均为 0；没有运行 TimeBase 或新增 AHI ACC。

## 文件与读取

原件在本目录 data/，Git LFS 保存内容。[PAYLOADS.json](PAYLOADS.json) 列出每个文件、哈希及来源。压缩包中的应用程序、密钥库及代码数据镜像不属于发布数据子集。

```python
from dataset.scripts.gdansk_rhythm_native_reader import read_gdansk_pair
r = read_gdansk_pair(
    'dataset/partially_compatible/DC-6058989292ce',
    'data/inode_acc/raw/acc_normal.csv')
# raw_values / source_raw_time_seconds 为原始数据。
# source_normalized_values / source_phase_labels 使用自己的来源时间表。
# apnea_event_truth is None；不生成未经核实的四通道或事件窗口。
```

[46 组逐条审计](../../catalog/two_tier/round008/GDANSK_native_audit.json) · [处理代码证据](../../catalog/two_tier/round008/GDANSK_label_semantics_evidence.json) · [读取验证](../../catalog/two_tier/round008/READER_VERIFICATION.json) · [来源身份](metadata.json)
