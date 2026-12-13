# EmoWear — native chest and wrist sensor pilot

## 原件下载

[EmoWear 胸带与腕带原始数据 raw.zip](<https://zenodo.org/records/10407279/files/raw.zip?download=1>)

作者原包包含胸带呼吸、ECG 和腕带 BVP 等记录；项目对 3 人作过配对读取，缺鼻气流、独立腹带、SpO₂ 及睡眠呼吸事件。

[发布方原始记录（可能需要浏览器打开）](<https://zenodo.org/records/10407279>) · [项目文件清单或核查记录](<PAYLOADS.json>)

<!-- task-usability-current -->
**用途排查（2026-12-07）：其他模态/监护时序：辅助研究或读取诊断。**

按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：原生胸带呼吸/ECG 与腕带 BVP 三人配对已核，缺模型气流/血氧/独立腹带及临床事件

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

**部分符合：3 人的原生胸带与腕带 ZIP 已取得并核查；没有当前 TimeBase 所需四通道和人工睡眠呼吸事件。**

[Zenodo 官方发布](https://zenodo.org/records/10407279) · [原论文](https://doi.org/10.1038/s41597-024-03429-3)，Rahmani、Symons、Sobhani、Berkvens、Weyn，University of Antwerp / imec，CC-BY-4.0。

| 项目 | 来源和实测结果 |
|---|---|
| 全库背景 | 49 人观看情绪视频，另含走路、说话、饮水任务；清醒实验，不是整夜 PSG |
| 固定抽样 | 原始 BH3 目录排序首/中/末：01-9TZK、25-9VNK、49-9WEW；每人 bh3.zip、e4.zip，共 6 个完整成员 |
| 胸带原生采集 | Zephyr BioHarness 3：RESP 25 Hz，ECG 250 Hz；CSV 带逐点设备时间戳 |
| 实际呼吸时长 | 首末点跨度 5200.96、6319.96、7009.96 秒；分别 130025、158000、175250 点 |
| 时间与数值 | 三条 RESP 步长均 40 ms，ECG 均 4 ms，没有逆序或重复时间；RESP 未出现作者声明的无效哨兵 0 或 16777216 |
| 腕带 | Empatica E4 BVP 64 Hz，326810、385946、447678 点；仅起点 UTC 与名义采样率，没有逐点实际时钟，BVP 不是 SpO2 |
| 标注含义 | BH3 Event_Data 是自检、佩戴、算法或按钮日志，不是人工 apnea/hypopnea；BB 是设备估计的呼吸间期且时间列全部为空，不擅自补造事件时间 |

三人原生 RESP/ECG/BVP 的完整数组组合无精确重复；未完成跨队列或完整训练集去重。BH3 本地时钟未声明时区，E4 使用 UTC，**本轮没有强行同步两台设备**。作者另发布的清洗同步版和 MAT 版是同一批采集的衍生版本，未重复计数。

原件来自 6.49 GB raw.zip 的指定完整成员：核对固定发布前后文件 ID/体积/作者校验信息，所有选定成员 CRC 和内部 ZIP 全部 CRC 通过，保存 SHA256；整份父压缩包 MD5 未验证。数值核查覆盖 RESP、ECG、BVP，其他原包模态保留，不宣称逐路标定完成。

本次获得 3 人原生配对片段；严格训练夜、临床事件监督窗口及新模型实验均为 0。缺少实测气流、SpO2、独立腹带和临床呼吸事件，不能直接作为当前模型评估集。

## 文件与读取

data/ 保留参与者目录和原始两个 ZIP，不重复展开大文件。[原件清单](PAYLOADS.json)。

```python
from dataset.scripts.emowear_native_reader import read_bh3_waveform, read_e4_bvp
r = read_bh3_waveform('dataset/partially_compatible/EMOWEAR/data/01-9TZK/bh3.zip', 'RESP')
# 原生设备时轴、原 ADC 值及无效样本掩码；不生成临床事件。
```

[逐记录核查](../../catalog/two_tier/round012/EMOWEAR_native_audit.json) · [获取依据](../../catalog/two_tier/round012/EMOWEAR_download_manifest.json) · [来源身份](metadata.json)
