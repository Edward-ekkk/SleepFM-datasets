# BIDMC PPG and Respiration Dataset

## 原件下载

[bidmc01.dat ICU 原始监护信号](<https://physionet.org/files/bidmc/1.0.0/bidmc01.dat>)

53 段 ICU 短记录，提供阻抗呼吸、心电、脉搏波及人工呼吸标记等。缺独立气流、胸腹双带及人工睡眠暂停起止。

[配套记录头](<https://physionet.org/files/bidmc/1.0.0/bidmc01.hea>) · [人工呼吸标记](<https://physionet.org/files/bidmc/1.0.0/bidmc01.breath>) · [发布方说明](<https://physionet.org/content/bidmc/>) · [项目文件清单或核查记录](<PAYLOADS.json>)

<!-- task-usability-current -->
**用途排查（2026-12-07）：其他模态/监护时序：辅助研究或读取诊断。**

按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：53 段 ICU 短记录已下载；缺气流/双呼吸带及人工呼吸暂停起止；部分标记序列异常

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

**部分符合，53 段原生记录全部下载并校验；不能直接作为当前 TimeBase 四通道事件训练样本。** 更新：2026-12-06。

| 项目 | 实际核验结果 |
|---|---|
| 来源及采集 | [PhysioNet BIDMC 1.0.0](https://physionet.org/content/bidmc/1.0.0/)；从 MIMIC-II ICU 床旁监护波形摘取，非整夜睡眠 PSG |
| 许可/获取 | ODC-By-1.0；无需申请，官方 HTTPS 文件；保留许可与作者 README |
| 单位和数量 | 53 个约 8 分钟片段，318 个原生波形、头部、标记及人工呼吸表文件；不能算 53 个睡眠夜 |
| 实测通道 | 125 Hz 阻抗呼吸 RESP、PPG PLETH、ECG；1 Hz HR/PULSE/RESP/SpO2 数值。不同记录 ECG 列顺序不同，按名称读取 |
| 人工标签 | 两名标记者的单次呼吸位置；不是 apnea/hypopnea 起止标签，不构造阴性事件窗口 |
| 时间轴 | 使用 WFDB 原生样本数和频率；三个 CSV 抽样有舍入导致重复时刻，不能用 CSV 时间差重建采样频率 |
| 已知缺项 | 缺真实气流与分别采集的胸/腹带；bidmc19 血氧标定为 NaN，读取为缺失，不代填 |
| 标记质量 | bidmc06, bidmc09, bidmc19, bidmc20 共 4 条有标记重复或顺序异常，保留原表和评分者身份，不静默排序去重 |
| 可用范围 | PPG/呼吸辅助任务、短段信号质量；参考呼吸点的索引基准及异常需任务级审查 |
| 监督统计 | 本任务新增呼吸暂停监督时长 0、窗口 0、严格原始夜 0；片段时长不是有效事件监督时长 |

每个原件通过作者 SHA256；53 条格式 16 波形通过原生逐通道校验码。三个抽样的 WFDB/CSV 生理值交叉检查通过。53 条全通道定标波形哈希没有完全相同组；这是完整片段精确匹配，不排除裁剪、时移或受试者重复。BIDMC 是 MIMIC-II 的衍生片段，不能另计独立母队列；与完整训练集的波形去重未完成。

## 下载与读取

在仓库根目录运行；原件现在直接放入本数据集的 data 子目录，由 Git LFS 保存；原始来源下载代码仍可使用。

```bash
python dataset/scripts/download_partial_manifest.py --source BIDMC
```

```python
from pathlib import Path
from dataset.scripts.partial_signal_readers import load_bidmc_native
record = load_bidmc_native(Path('private_cache/two_tier_round001'), 'bidmc01')
# waveforms 与 numerics 使用各自原生时钟；respiratory_apnea_events 为 None。
```

[逐记录时长、标记和缺失统计](../../catalog/two_tier/round001/BIDMC_acquisition.json) · [交叉读取](../../catalog/two_tier/round001/BIDMC_native_pilot_validation.json) · [读取器](../../scripts/partial_signal_readers.py)。

[本轮汇总](../../catalog/two_tier/round001/README.md) · [历史审查及来源身份](metadata.json) · [返回目录](../README.md)

## 仓库中的实际文件

本页对应的原始文件已归入 `data/`，逐文件路径、来源和 SHA256 见 [PAYLOADS.json](PAYLOADS.json)。下载仓库时需启用 Git LFS；只有收到 LFS 文件内容才是原件，指针文本不是波形。发布及远端下载校验另有回执。
