# Respiratory and Pulse Oximetry Waveforms During Simulated Apnoea

## 原件下载

[下载 1 份实测压力 CSV](<https://physionet.org/files/respiratory-oximetry-apnoea/1.0.0/Inline_PQ_Data/Subject1/Subject1_0cmH2O_normal.csv>)

作者按试验分别发布压力和 PPG 文件；可从完整文件目录选其他条件。这组模拟呼吸暂停实验没有临床整夜人工评分。

[全部原始文件目录](<https://physionet.org/files/respiratory-oximetry-apnoea/1.0.0/>) · [发布方说明](<https://physionet.org/content/respiratory-oximetry-apnoea/1.0.0/>)

<!-- task-usability-current -->
**用途排查（2026-12-07）：其他模态/监护时序：辅助研究或读取诊断。**

只用于原生压力/光电容积及异常时钟诊断；主动屏息不等于临床事件，不支持当前模型ACC。

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

**部分符合，保留原件作采集条件和时钟诊断；本轮抽样未通过连续时间轴，不直接训练，暂停批量扩量。** 更新：2026-12-06。

[官方来源](https://physionet.org/content/respiratory-oximetry-apnoea/1.0.0/)；CC-BY-4.0，无需申请。

作者对 20 名健康成人在 CPAP 0/4/8 cmH2O 下进行正常呼吸和主动屏气等短时试验；全库是短试验，不是睡眠夜。

压力/差压与颈部多路原始 PPG；PPG 不是已经定标的连续 SpO2，也没有完整胸腹带。

3 个预选试验各配压力与 PPG 文件，共 6 个原件。压力 CSV 各 30,000 行；非递增时间边界分别为 10,000、9,997、9,997。PPG 时间序列单独保留，不能因为两个流起点均为 0 就认定同步。

## 标签、有效时长与用途

正常/深呼吸/屏气等文件名表示实验条件，不是人工夜间 apnea/hypopnea 的起止真值。原始压力 CSV 的非单调和尾段需要依据采集协议解释；不能静默排序、删行后强造时钟，也不能把主动屏气当成临床呼吸暂停标签。有效连续监督时长尚未成立，本任务监督窗口 0、严格训练夜 0。

原件全部匹配作者 SHA256，故这些异常不是本次下载损坏。当前可作原生波形、传感器差异及读取健壮性诊断；不能用于当前四通道模型 ACC/AHI ACC。

## 下载与读取

```bash
python dataset/scripts/download_partial_manifest.py --source SIM_APNOEA
```

```python
from dataset.scripts.partial_signal_readers import load_native_csv
# path 指向下载后的单个 CSV。
# 默认 require_monotonic=True 会拒绝上述时钟异常；下面仅用于检查原始数据。
record = load_native_csv(path, require_monotonic=False)
```

下载清单固定到本轮已核文件，不会直接下载整个来源。读取器保留全部原始行和异常边界，不做 TimeBase 标签或预处理。

去重：逐文件散列及作者试验编号已保留；多试验、配对传感器不算独立睡眠夜。未完成跨训练集波形或跨研究受试者去重。后续只有取得原始采集时钟和尾段解释时才恢复扩量，避免反复检查同一问题。

[逐文件审查](../../catalog/two_tier/round001/SIM_APNOEA_pilot.json) · [读取器](../../scripts/partial_signal_readers.py) · [拒绝错误时钟的验证](../../catalog/two_tier/round001/READER_VERIFICATION.json)。

[本轮汇总](../../catalog/two_tier/round001/README.md) · [历史审查及来源身份](metadata.json) · [返回目录](../README.md)

## 仓库中的实际文件

本页对应的原始文件已归入 `data/`，逐文件路径、来源和 SHA256 见 [PAYLOADS.json](PAYLOADS.json)。下载仓库时需启用 Git LFS；只有收到 LFS 文件内容才是原件，指针文本不是波形。发布及远端下载校验另有回执。
