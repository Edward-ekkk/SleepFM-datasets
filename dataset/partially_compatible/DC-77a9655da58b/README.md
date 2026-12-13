# 节律与自由呼吸：Sleepsense 呼吸带和心搏间期

## 原件下载

[resp_hrvb.txt 呼吸带处理序列](<https://zenodo.org/api/records/23820925/files/resp_hrvb.txt/content>)

作者 6 个文件中有 184 个呼吸会话和 208 个 RR 会话，另提供 RR 原始工作簿。部分会话缺测，没有睡眠呼吸事件与四通道。

[RR 原始工作簿](<https://zenodo.org/records/23820925/files/raw_data_RSA.xlsx?download=1>) · [发布方说明](<https://zenodo.org/records/23820925>) · [项目文件清单或核查记录](<PAYLOADS.json>)

<!-- task-usability-current -->
**用途排查（2026-12-07）：其他模态/监护时序：辅助研究或读取诊断。**

按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：全部 6 发布文件取得；184 呼吸会话/208 RR 会话，部分参考缺失与会话编号待核，无四通道/睡眠事件

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

**部分符合：最新公开版本的 6 个原始发布文件已全部下载；实际读到 184 个呼吸带会话、208 个 RR 会话，不能按“35 人 × 6 次”补齐缺失记录。**

[Zenodo 最新核查版本 23820925](https://zenodo.org/records/23820925)（1.1.2，CC-BY-4.0）· [原版本 19115193](https://zenodo.org/records/19115193)。作者 Tony Estrella、Juan Ramos Castro、Josep-Maria Losilla、Lluis Capdevila，来自巴塞罗那自治大学、加泰罗尼亚理工大学。不同版本归入同一数据集，不重复计人或会话。

作者报告 35 名健康成人，在数周内完成节律呼吸与自由呼吸交替实验。节律目标从每分钟 6.5 次逐步减至 4.5 次。呼吸振幅来自 Sleepsense 带，RR 是心搏间期，不能当作原始 ECG 波形。

| 项目 | 原件核查结果 |
|---|---|
| 发布文件 | resp_hrvb.txt、RR_long_format.csv、raw_data_RSA.xlsx、data_dictionary.xlsx、hrv_indexes.xlsx、breathing_frequency.xlsx；官方 MD5 与本地 SHA256 通过 |
| 呼吸数据 | 35 人、184 个人员-会话组合；每个已发布处理序列的时间跨度 1079.9 秒，约 18 分钟，而非说明概述的 20 分钟 |
| RR 数据 | 35 人、208 个组合；比呼吸带多 24 个组合，不能把这些组合的呼吸信号自行补齐 |
| 会话异常 | RR 文件出现 006/s7，与说明的 1–6 次不一致；保留发布标签，不静默重命名 |
| 时钟 | 已发布呼吸数组时钟递增，正时间差中位数约 0.1 秒，未发现大于 1.5 倍中位数的步进；不是对原始设备掉点的独立验证 |
| 数值 | 184 个呼吸带数组数值有限；不同完整数组未发现相同哈希 |
| 标签语义 | protocol_step 是呼吸节律目标，output 是节律/自由呼吸；都不是 apnea/hypopnea 事件标签 |
| 原始 RR 工作簿 | 文件及内部 ZIP CRC 已核，表头结构已看；尚未完成全部单元格到处理 CSV 的数值追溯，不能称其已逐点一致 |
| 准入 | 缺气流、SpO2、独立胸腹组合及睡眠事件，严格训练新增、事件监督窗口为 0 |

## 原件和读取

6 个原始发布文件在 `data/`，包括处理后的发布序列和未裁剪 RR 工作簿，角色不混淆。[文件清单](PAYLOADS.json)。

```python
from dataset.scripts.paced_free_rsa_reader import read_rsa_series
resp = read_rsa_series('dataset/partially_compatible/DC-77a9655da58b/data/resp_hrvb.txt', 'resp')
r = resp[('001', 's1')]
# source_time_seconds 为原表时钟，source_paced_vs_free 不是睡眠事件。
```

适合不同呼吸节律及真实带传感器的辅助研究。不能用于当前冻结模型四通道整夜 AHI 评估。完整训练集去重、实际设备连续性与跨设备同步独立复核仍未完成。

[184 个会话与缺项清单](../../catalog/two_tier/round006/RSA_native_audit.json) · [官方新版元数据](../../catalog/two_tier/round006/19115193_latest_primary.json) · [读取器](../../scripts/paced_free_rsa_reader.py) · [返回目录](../README.md)
