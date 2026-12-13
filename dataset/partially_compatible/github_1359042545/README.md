# CEBSDB — ECG、呼吸带与心震图

## 原件下载

[CEBSDB 原作者 WFDB 文件目录](<https://physionet.org/files/cebsdb/1.0.0/>)

清醒记录的 ECG、呼吸带和心震图及心搏标注；缺鼻气流、胸腹双带和临床睡眠事件。

[原始波形示例](<https://physionet.org/files/cebsdb/1.0.0/b001.dat>) · [对应 WFDB 头](<https://physionet.org/files/cebsdb/1.0.0/b001.hea>) · [发布方说明](<https://physionet.org/content/cebsdb/1.0.0/>) · [项目文件清单或核查记录](<PAYLOADS.json>)

<!-- task-usability-current -->
**用途排查（2026-12-07）：其他模态/监护时序：辅助研究或读取诊断。**

按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：原源 3 条清醒 ECG/呼吸带/心震图核验；非模型四通道，缺呼吸事件

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

**部分符合：固定选取的 3 条原始记录和配套心搏标注已下载并核查；属于清醒实验，缺少 TimeBase 所需四通道及呼吸事件真值。**

[PhysioNet 原始来源](https://physionet.org/content/cebsdb/1.0.0/) · 官方 DOI 10.13026/C2KW23 · ODC-By-1.0，无需申请。Miguel Ángel García-González、Ariadna Argelagós-Palau 等在西班牙加泰罗尼亚理工大学采集。此目录沿用最初 GitHub 线索编号；本次下载来自 PhysioNet，不把镜像另算队列。

作者全库 20 人、60 条记录，每人基线/听音乐/结束三个阶段，仰卧且保持清醒。当前只下载 b001、m018、p020，分别是作者 1、18、20 号受试者，不能写成已下载全库。

| 记录 | 实际秒数 | 心搏标记数 | 采集条件 |
|---|---:|---:|---|
| b001 | 272.01 | 596 | 基线 |
| m018 | 3000 | 8210 | 听音乐；作者记录第 34–38 分钟 ECG II 接触不良 |
| p020 | 300 | 676 | 音乐结束 |

Biopac MP36 同步记录 ECG I、ECG II、SS5LB 胸部压阻呼吸带和 LIS344ALH 心震图，存储 5 kHz。虽然恰好有四列，它们并非气流、SpO2、胸带、腹带。`.atr` 是心搏标记，不能当呼吸暂停标注。接触不良是 ECG 条件，也不能自动解释为气流掉线。

完整文件 SHA256 与官方清单一致；字节数和每通道 WFDB 校验和通过。三条头部的初值字段均写 0，与实际首样本不同，保留这项源头不一致；诊断读取不修改头部、不移动样本。独立 WFDB 6.1.0 对照首/中/末数值一致，心搏轴递增且在范围内。逐通道全长哈希未发现抽样三条中的同通道完全重复；训练全集和同人跨队列去重尚未完成。

## 原件与读取

`data/` 内含原始 `.dat/.hea/.atr` 和作者说明、官方校验表；使用 Git LFS 获取实际文件。[PAYLOADS.json](PAYLOADS.json)。

```python
from dataset.scripts.partial_signal_readers import read_wfdb16
r = read_wfdb16('dataset/partially_compatible/github_1359042545/data/b001',
                require_initial_sample=False)  # 诊断模式，返回 initial_sample_mismatches
```

默认严格模式会拒绝上述初值不一致；诊断模式仍强制完整字节数与通道校验和。当前用途是呼吸带/心震图/ECG 方法及已记录接触问题研究。睡眠事件监督窗口、严格训练新增为 0；未运行 TimeBase。

[逐记录证据](../../catalog/two_tier/round003/CEBSDB_native_audit.json) · [读取核查脚本](../../scripts/audit_physionet_partial_round003.py) · [返回目录](../README.md)
