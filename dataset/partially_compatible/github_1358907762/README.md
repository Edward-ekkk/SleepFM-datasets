# Fantasia — native resting respiration and ECG

## 原件下载

[Fantasia 原作者 WFDB 文件目录](<https://physionet.org/files/fantasia/1.0.0/>)

静息 ECG、呼吸和心搏标注，用于心肺耦合研究；无睡眠气流、胸腹双带或人工呼吸事件。

[原始波形示例](<https://physionet.org/files/fantasia/1.0.0/f1o01.dat>) · [对应 WFDB 头](<https://physionet.org/files/fantasia/1.0.0/f1o01.hea>) · [发布方说明](<https://physionet.org/content/fantasia/1.0.0/>) · [项目文件清单或核查记录](<PAYLOADS.json>)

<!-- task-usability-current -->
**用途排查（2026-12-07）：其他模态/监护时序：辅助研究或读取诊断。**

按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：原生 RESP/ECG 长静息记录已抽样核验；心搏标签不是呼吸事件

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

**部分符合：已下载并独立核验 3 条约两小时的原生记录；没有模型四通道和人工睡眠呼吸事件。**

[PhysioNet 官方版本](https://physionet.org/content/fantasia/1.0.0/) · DOI 10.13026/C2RG61 · ODC Attribution 1.0。Iyengar、Peng、Morin、Goldberger、Lipsitz 等。原有 GitHub 镜像与官方发布属于同一来源，不重复计数。

| 项目 | 核查结果 |
|---|---|
| 来源采集 | 全库 40 名健康受试者，年轻和老年各 20 名；仰卧、清醒观看电影，约两小时 |
| 固定抽样 | 官方记录排序首/中/末：f1o01、f2o01、f2y10；本库不是全量 40 条 |
| 实际信号 | 250 Hz RESP、ECG；后两条另有未校准 BP。RESP 传感器细分类和物理单位未由原头文件证实 |
| 时长 | 分别 7251.612、7011.232、7175.488 秒（样本数/250）；相对名义时轴，不宣称设备时钟抖动已测 |
| 文件与编码 | 9 个原始 hea/dat/ecg 文件；涵盖 WFDB 16 与 212，两种编码均通过完整校验和、首样本和独立 WFDB 首/中/末解码比较 |
| 标签 | 心搏标记在记录范围内且递增；不是 apnea/hypopnea 或睡眠分期 |

三条完整波形没有精确重复；未完成与完整训练集的人员、裁剪或时移去重。缺少连续 SpO2 和分别实测胸带、腹带，不能直接输入当前 TimeBase。严格准入夜及临床监督窗口新增均为 0，没有运行模型。

## 文件和读取

原件在 data/；[文件哈希](PAYLOADS.json)。

```python
from dataset.scripts.fantasia_native_reader import read_fantasia_native
r = read_fantasia_native('dataset/partially_compatible/github_1358907762/data/f1o01')
# 返回原生信号、通道名称和校验结果；没有临床事件标签。
```

[读取器](../../scripts/fantasia_native_reader.py) · [逐记录验证](../../catalog/two_tier/round011/FANTASIA_native_audit.json) · [来源身份](metadata.json)
