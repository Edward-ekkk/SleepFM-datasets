# VitaStress — wearable stress experiment pilot

## 原件下载

[下载 VitaStress v1.1 原包](<https://zenodo.org/records/22206150/files/paulvincenz/VitaStress-v1.1.zip?download=1>)

实验室压力任务的可穿戴生理记录按受试者分目录，同时含原始导出、活动标记和处理后的参数。

[发布方原始记录（可能需要浏览器打开）](<https://zenodo.org/records/22206150>)

<!-- task-usability-current -->
**用途排查（2026-12-07）：其他模态/监护时序：辅助研究或读取诊断。**

按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：3 人可穿戴抽样已核，实测时间缺口；无原生气流及胸腹双带、无呼吸事件

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

**部分符合：已取得 3 名参与者的 15 个原始 CSV 导出，并核对时轴与任务标签；不具备当前模型的四通道和人工呼吸事件。**

[Zenodo v1.1](https://zenodo.org/records/22206150) · [作者 GitHub v1.1](https://github.com/paulvincenz/VitaStress/tree/v1.1)。Schreiber、Cinar、Mackert、Burbach、Maleshkova，Helmut Schmidt University 等；全库说明为 21 人的实验室压力任务。固定提交 d3d308cffe4bfe95a17a406cfdf90ac54e6cab5b 与 v1.1 标签一致，不把 GitHub 与 Zenodo 算两个队列。

| 项目 | 实测结果 |
|---|---|
| 抽样 | 21 个原 UUID 排序首/中/末，取 0a73…、87bf…、f951…；每人 bioz、activity、emography、rr_interval、annotation 各一份 |
| 采集条件 | Corsano 腕部设备；基线、身体活动、认知任务、公开演讲等阶段。没有夜间 PSG |
| bioz 时间轴 | 正常步长 40 ms（25 Hz），三条跨度约 90、84.25、90 分钟；分别 10、6、10 个超过 60 ms 的间隔，最大 10.04、16.04、13.04 秒 |
| 信号语义 | bioz 字段为 metric_id=0x3d 的原值，不能仅凭名称认定为呼吸波形；rr_interval 是心搏间期 |
| 呼吸/血氧字段 | activity 每人 180 行，包含设备计算 respiration_rate、spo2 和质量字段；大量 0/缺失，不能视为连续原生气流，也不据此诊断暂停 |
| 标签 | 53、51、65 个时间标记是任务和备注；前两人各有 1 个标记超出 bioz 时段。没有临床呼吸事件或睡眠分期 |

三个 bioz 全数组没有精确重复，时间均单调；保留实际缺口、空字段、原阶段名称和来源日期。发布日期值落在 2035 年，本库不假设它是真实采集日，也不擅自平移日历或校准设备。时间缺口可以研究数据不连续，不能直接称为已确认的硬件掉线。

新增已取得参与者抽样为 3，严格训练夜、临床事件监督窗口均为 0；完整训练集去重未完成。没有运行 TimeBase。

## 许可和读取

Zenodo 元数据标 CC-BY-4.0，但相同版本作者 README 写 **CC-BY-NC-4.0**。本库保留作者非商业限制及完整说明，不把它改写为无限制许可。[作者说明](data/AUTHOR_README.md)。原始 15 个 CSV 均验证 Git blob 哈希及 SHA256；data/ 保留原 UUID 层级。

```python
from dataset.scripts.vitastress_native_reader import read_vitastress_csv
# r = read_vitastress_csv('...原始 CSV 路径...')
# 返回原始行和精确微秒时间；不插值，不自动生成睡眠或呼吸标签。
```

[逐文件时钟和数值核查](../../catalog/two_tier/round011/VITASTRESS_native_audit.json) · [原件清单](PAYLOADS.json) · [来源身份](metadata.json)
