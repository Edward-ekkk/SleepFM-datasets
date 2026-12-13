# 控制呼吸与自主神经调制：仅汇总表

## 原件下载

[baza_nonlinear.csv 参数表](<https://zenodo.org/api/records/12806431/files/baza_nonlinear.csv/content>)

34 行控制呼吸研究汇总，没有原始逐点波形与标注时轴。

[发布方说明](<https://zenodo.org/records/12806431>) · [项目文件清单或核查记录](<PAYLOADS.json>)

<!-- task-usability-current -->
**用途排查（2026-12-07）：仅参数表、汇总表或派生数据。**

控制呼吸研究的34行汇总表；不含原始波形与逐样本时间轴。

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

**部分符合／统计资料：作者发布表格已下载核查，但没有原始波形，不计原始记录或训练夜。**

[Zenodo 原始来源](https://zenodo.org/records/12806431)，DOI 10.5281/zenodo.12806431，CC0。作者 Agnieszka Uryga、Monika Najdek、Mikołaj Najda、Piotr Urbański、Cyprian Mataczyński、Teodor Buchner，主要来自弗罗茨瓦夫理工大学。

作者研究 34 名健康成人的控制呼吸，说明提到 CNAP/Finapres 血压设备及经鼻导管的 Nonin RespSense CO2 监护。实际公开文件 `baza_nonlinear.csv` 只有 34 行、27 列汇总参数；不能把实验设备说明当成已公开这些设备的连续波形。

| 项目 | 文件核查 |
|---|---|
| 原件 | 10,239 字节；官方 MD5、本地 SHA256 通过 |
| 内容 | 不同呼吸节律下的血压、末呼气 CO2、心率及统计指标；CNAP 19 行、Finapres NOVA 15 行 |
| 格式 | 分号分列、小数逗号；数值字段全部可读，保留原 CSV |
| 时间/标签 | 无逐点时间轴、无人工睡眠分期或呼吸事件 |
| 用途 | 实验背景与汇总统计参考，不能进行波形、窗口或整夜 AHI 实验 |
| 计数 | 取得原始发布表 1 份；原始波形记录、事件窗口、严格训练夜均为 0 |

文件位于 `data/baza_nonlinear.csv`；[文件清单](PAYLOADS.json)。使用 `read_controlled_breathing_stats(path)` 读取，返回的 `signals` 与 `sample_time` 均为 None。

[表格核查](../../catalog/two_tier/round007/CONTROLLED_BREATHING_table_audit.json) · [读取器](../../scripts/controlled_breathing_stats_reader.py) · [返回目录](../README.md)
