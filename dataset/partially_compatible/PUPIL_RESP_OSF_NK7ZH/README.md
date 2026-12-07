# The Pupillary Respiratory-Phase Response — 派生数据

<!-- task-usability-current -->
**用途排查（2026-12-07）：仅参数表、汇总表或派生数据。**

瞳孔及呼吸相位派生数组，时间/长度不一致；没有原始呼吸波形，不能从相位伪造气流。

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

**部分符合／派生指标来源：取得第1个实验的预处理MAT和分析代码。没有实测气流波形，不能直接输入TimeBase，不计新增临床原始记录。**

Martin Schaefer等，[论文](https://doi.org/10.1113/JP287205)及[论文全文中的数据声明](https://pmc.ncbi.nlm.nih.gov/articles/PMC11908488/)公开了[OSF只读共享链接](https://osf.io/nk7zh/?view_only=cc85090d703e4c98be421e2bcfe31b6b)。普通OSF入口返回401，使用的是论文公开的共享链接；项目本身的public字段仍为false，不把它写成普通公开节点。论文明确：公开预处理数据及代码，原始数据需向作者申请。

| 项目 | 文件核查结果 |
|---|---|
| 实际取得 | data_exp1.mat和analyses_and_figures.m，共26,448,995字节，与OSF提供的SHA256一致；代码只读未执行 |
| 数据内容 | nose和mouth两组，均为pupilSize、respPhase、subject、pupilSizemm、time；respPhase是角度，不是气流波形 |
| 人员去重 | 鼻呼吸视图41个编号、口呼吸视图44个，交集38个、并集47个；不能相加为85人，更不等于47条已验证原始临床记录 |
| 长度与对齐 | 鼻组相位/瞳孔/人员645,821点，独立的瞳孔毫米/时间655,939点；口组分别618,860和677,738点。没有对应掩码，不能把时间列直接配给相位 |
| 时钟 | 时间字段混有不同人员/试次，不能据此当连续整夜或计算临床监督时长 |
| 缺项 | 无实测气流、独立胸腹带、SpO2和人工睡眠呼吸事件；相位不能合成后冒充实测气流 |
| 核查范围 | 完成首容器结构预检；未完成整个发布集的首/中/末人员试读，也未运行独立MAT数值解码。发现缺波形后停止其余大文件下载 |

这些数据可用于呼吸相位与瞳孔关系的复现。临床监督窗口不适用，严格准入、旧1475条修复和新TimeBase推理均为0。整文件哈希及容器内编号已核；完整训练集去重未完成。

原件按项目所附[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)许可保留两份未修改文件，作者、来源及既有预处理性质如上。[许可证据](../../catalog/two_tier/round027/PUPIL_RESP_license.json)与[项目许可关联](../../catalog/two_tier/round027/PUPIL_RESP_primary_author_link.json)可核对；数据无担保。

```python
from dataset.scripts.pupil_resp_derived_reader import read_derived_experiment
r = read_derived_experiment('data/data_exp1.mat')
# 保留两组原数组；phase_time_seconds、measured_respiration_waveform均为None。
```

[原件清单](PAYLOADS.json) · [结构审计](../../catalog/two_tier/round027/PUPIL_RESP_SCHEMA_GATE.json) · [读取器](../../scripts/pupil_resp_derived_reader.py) · [来源身份](metadata.json)

[完整公开文件回读](../../catalog/two_tier/round027/PUBLIC_BODY_READBACK.json)：固定提交99b76e41的两份文件均与本地及OSF官方哈希一致。
