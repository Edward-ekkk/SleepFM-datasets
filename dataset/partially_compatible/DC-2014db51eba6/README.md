# 石墨烯 LIG 呼吸传感器与标量血氧参考

## 原件下载

[signal_01.csv 原始传感器片段](<https://zenodo.org/records/18451416/files/signal_01.csv?download=1>)

89 条设备片段中有 88 份不同波形，一组血氧标签冲突。缺可用于四通道整夜睡眠监督的时轴和标签。

[发布方说明](<https://zenodo.org/records/18451416>) · [项目文件清单或核查记录](<PAYLOADS.json>)

<!-- task-usability-current -->
**用途排查（2026-12-07）：其他模态/监护时序：辅助研究或读取诊断。**

按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：89 原始片段全核，88 个唯一波形；一组血氧标签冲突，无精确时钟/四通道

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

**部分符合：作者发布的 89 个呼吸片段已全部下载和读取；只有 88 个字节不同的波形，发现一组重复波形的血氧标签冲突。**

[Zenodo 原始来源](https://zenodo.org/records/18451416) · DOI 10.5281/zenodo.18451416 · CC-BY-4.0，无需申请。作者 Bojana Koteska、Ana Madevska Bogdanova、Nevena Ackovska、Magdalena Kostoska，主要来自北马其顿圣西里尔与美多德大学。

健康志愿者在实验室佩戴胸部激光诱导石墨烯机械形变传感器，作者报告以恒流测量捕捉呼吸形变，另以商用脉搏血氧仪给出每段血氧参考。没有公开可核对的受试者映射，89 段不是 89 人，也不是 89 个睡眠夜。

| 项目 | 文件核查结果 |
|---|---|
| 原件 | 89 个单列信号 CSV、1 个血氧表、作者 README，共 91 文件；官方 MD5/大小与本地 SHA256 已核 |
| 通道 | 每段仅一路机械形变数值；血氧是每段一个参考值，不是连续 SpO2 波形 |
| 时间轴 | 文件没有时间戳、作者没有明确采样频率；20–30 秒只是概述，不能精确换算每个样本的秒数 |
| 重复 | signal_25.csv 和 signal_50.csv 内容完全相同，血氧参考分别是 98 和 100；冲突组不能直接进入血氧监督 |
| 标签 | 无人工睡眠分期或 apnea/hypopnea 起止，不产生睡眠事件阴性窗口 |
| 研究用途 | 单传感器波形形态与标量参考的探索；时钟、人员独立性及标签冲突需要另行解决 |
| 模型准入 | 缺当前四路输入、时钟和睡眠事件真值；严格训练夜和事件监督窗口均为 0 |

## 原件、去重和读取

全部原始文件保留在 `data/`，通过 Git LFS 保存。[PAYLOADS.json](PAYLOADS.json) 是原始文件清单；[去重后的波形索引](UNIQUE_SIGNAL_INDEX.json) 将完全相同的两份文件合并为一组，并暂停该组标量标签使用。完整训练集去重未完成，时移或部分重叠也未排除。

```python
from dataset.scripts.lig_native_reader import read_lig_signal
r = read_lig_signal('dataset/partially_compatible/DC-2014db51eba6/data', 'signal_01.csv')
# sampling_hz 和 time_seconds 均为 None；reference_spo2_scalar_percent 不是时间序列。
```

读取器不按作者近似时长猜采样率，也不将单个血氧值铺成整段实测血氧。

[89 条逐文件审计与冲突](../../catalog/two_tier/round004/LIG_full_native_audit.json) · [读取器](../../scripts/lig_native_reader.py) · [返回目录](../README.md)
