# Respiratory Sinus Arrhythmia toolbox — human and animal examples

## 原件下载

[人体鼻部呼吸和 ECG 原段 human.zip](<https://zenodo.org/records/8019849/files/human.zip?download=1>)

15 条人体记录为作者自较长记录摘取的呼吸和 ECG 原段，另发动物示例。缺其余模型通道和睡眠事件。

[发布方原始记录（可能需要浏览器打开）](<https://zenodo.org/records/8019849>) · [项目文件清单或核查记录](<PAYLOADS.json>)

<!-- task-usability-current -->
**用途排查（2026-12-07）：其他模态/监护时序：辅助研究或读取诊断。**

按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：15 条人体原生鼻部呼吸/ECG 已核；另含 1 个动物示例，缺模型四路及睡眠事件

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

**部分符合：15 个健康成人的原生鼻部呼吸/ECG 片段已全部下载核查；动物示例单列。没有四通道或人工睡眠呼吸事件。**

[Zenodo 官方发布](https://zenodo.org/records/8019849) · [论文](https://www.eneuro.org/content/10/10/ENEURO.0197-23.2023) · DOI 10.5281/zenodo.8019849。Valentin Ghibaudo 等，CRNL/CNRS；CC-BY-4.0。

| 项目 | 实测与来源说明 |
|---|---|
| 人体采集 | 15 名健康成人静坐放松；Sensortechnics 鼻部传感器和 ECG 接同一 actiCHamp Plus，来源标称 1000 Hz |
| 人体原件 | human.zip 中 S00–S14，15 个无表头 TSV，每个 300000 行、两列；第 1 列 ECG，第 2 列呼吸，名义时长均 300 秒 |
| 数据处理 | 作者从更长的 Brain Products 记录摘取这两个原生通道，说明未预处理；原有 EEG 和完整会话未包含 |
| 时间轴 | TXT 没有逐点时间戳；读取器按作者 1000 Hz 给名义相对轴，不宣称测到了设备时钟抖动或绝对开始时间 |
| 动物示例 | rat.zip 的 R00 为 1 只大鼠、30 秒、15000 点；ECG 发布率 500 Hz，呼吸硬件原为 200 Hz，作者线性插值至 500 Hz，单独标明 |
| 标签与缺项 | 没有临床 apnea/hypopnea、睡眠分期、SpO2 或分别实测的胸带/腹带；不能从未给标签推断整段呼吸阴性 |

两个 ZIP 和 README 均通过发布者 MD5；所有成员 CRC、数值与精确重复检查完成。全部值有限，完整两列数组没有精确重复组。动物、人、同一片段的两个通道不混计独立睡眠记录；与完整训练集的裁剪、时移和人员去重未完成。

新增人体原生短片段 15、动物示例 1；新增睡眠夜、严格准入及临床事件监督窗口均为 0。可用于原生鼻部呼吸/心肺方法核查，没有运行 TimeBase。

## 文件与读取

官方 human.zip、rat.zip 和 README 在 data/，直接从原压缩成员读取，避免再存展开副本。[PAYLOADS.json](PAYLOADS.json)。

```python
from dataset.scripts.rsa_toolbox_native_reader import read_rsa_toolbox
r = read_rsa_toolbox('dataset/partially_compatible/DC-f6e10cc88fb3/data/human.zip', 'S00')
# ECG、RESP、relative_nominal_seconds；没有实际采集时间戳和临床事件真值。
```

[逐记录审计](../../catalog/two_tier/round010/RSA_TOOLBOX_native_audit.json) · [读取验证](../../catalog/two_tier/round010/RSA_TOOLBOX_reader_checks.json) · [来源身份](metadata.json)
