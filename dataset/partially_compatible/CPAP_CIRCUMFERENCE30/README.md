# Controlled CPAP pressure, flow and circumference

## 原件下载

[第 1 位参与者 0 cmH₂O 正常呼吸 CSV](<https://physionet.org/files/pressure-flow-circum-cpap/1.0.0/raw-data/01/CPAP2022_Subjecct1_0cmH2O_norm.csv>)

公开受控 CPAP 下的压力、气流和动态胸腹围度，部分本地试读出现非单调时钟。缺整夜睡眠事件监督。

[发布方说明](<https://physionet.org/content/pressure-flow-circum-cpap/1.0.0/>) · [项目文件清单或核查记录](<PAYLOADS.json>)

<!-- task-usability-current -->
**用途排查（2026-12-07）：其他模态/监护时序：辅助研究或读取诊断。**

只用于原生压力、围度及异常时钟诊断；试读未通过单调时钟，不支持连续监督或模型ACC。

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

**部分符合，保留原件作采集条件和时钟诊断；本轮抽样未通过连续时间轴，不直接训练，暂停批量扩量。** 更新：2026-12-06。

[官方来源](https://physionet.org/content/pressure-flow-circum-cpap/1.0.0/)；CC-BY-4.0，无需申请。

作者对 30 名健康成人在 CPAP 0/4/8 cmH2O 下采集不同控制呼吸方式，每人多个短试验；条件不能重复算人或夜。

GaugeP、吸/呼气差压、胸腹围度；围度传感器和 Venturi 差压与临床鼻压/呼吸带的采集方式不同，缺 SpO2。

3 个预选原件分别 6,500、3,500、6,500 行，各有 147 个非递增时间边界，包含负时刻/恒值尾段；约 35–65 秒数组不能拼装成真实 80 秒上下文。源文件名保留作者的 Subjecct 拼写。

## 标签、有效时长与用途

正常/深呼吸/屏气等文件名表示实验条件，不是人工夜间 apnea/hypopnea 的起止真值。原始压力 CSV 的非单调和尾段需要依据采集协议解释；不能静默排序、删行后强造时钟，也不能把主动屏气当成临床呼吸暂停标签。有效连续监督时长尚未成立，本任务监督窗口 0、严格训练夜 0。

原件全部匹配作者 SHA256，故这些异常不是本次下载损坏。当前可作原生波形、传感器差异及读取健壮性诊断；不能用于当前四通道模型 ACC/AHI ACC。

## 下载与读取

```bash
python dataset/scripts/download_partial_manifest.py --source CPAP_CIRCUM
```

```python
from dataset.scripts.partial_signal_readers import load_native_csv
# path 指向下载后的单个 CSV。
# 默认 require_monotonic=True 会拒绝上述时钟异常；下面仅用于检查原始数据。
record = load_native_csv(path, require_monotonic=False)
```

下载清单固定到本轮已核文件，不会直接下载整个来源。读取器保留全部原始行和异常边界，不做 TimeBase 标签或预处理。

去重：逐文件散列及作者试验编号已保留；多试验、配对传感器不算独立睡眠夜。未完成跨训练集波形或跨研究受试者去重。后续只有取得原始采集时钟和尾段解释时才恢复扩量，避免反复检查同一问题。

[逐文件审查](../../catalog/two_tier/round001/CPAP_CIRCUM_pilot.json) · [读取器](../../scripts/partial_signal_readers.py) · [拒绝错误时钟的验证](../../catalog/two_tier/round001/READER_VERIFICATION.json)。

[本轮汇总](../../catalog/two_tier/round001/README.md) · [历史审查及来源身份](metadata.json) · [返回目录](../README.md)

## 仓库中的实际文件

本页对应的原始文件已归入 `data/`，逐文件路径、来源和 SHA256 见 [PAYLOADS.json](PAYLOADS.json)。下载仓库时需启用 Git LFS；只有收到 LFS 文件内容才是原件，指针文本不是波形。发布及远端下载校验另有回执。
