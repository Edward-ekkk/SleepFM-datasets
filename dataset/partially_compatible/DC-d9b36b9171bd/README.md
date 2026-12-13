# Shafiq chest-motion dataset — nasal thermal, strain belt and optical motion

## 原件下载

[屏息实验原始 MAT 压缩包](<https://ndownloader.figshare.com/files/5309563>)

四个实验包共核对 72 个短片段，含鼻部热敏和胸部运动。自由呼吸、屏息、呼吸不规则与运动后实验分别发布，缺血氧、腹带和睡眠事件。

[呼吸不规则 ZIP](<https://ndownloader.figshare.com/files/5309557>) · [运动后 ZIP](<https://ndownloader.figshare.com/files/5309560>) · [自由呼吸 ZIP](<https://ndownloader.figshare.com/files/5309566>) · [发布方原始记录（可能需要浏览器打开）](<https://springernature.figshare.com/collections/3258022>) · [项目文件清单或核查记录](<PAYLOADS.json>)

<!-- task-usability-current -->
**用途排查（2026-12-07）：其他模态/监护时序：辅助研究或读取诊断。**

按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：72 个原始短实验片段已核；热敏/胸带有实际波形，缺血氧/腹带和临床事件

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

**部分符合：当前实际取得 4 个原始 ZIP，共 72 个 MAT 实验片段，均完成数组和成员 CRC 核查。没有临床睡眠事件监督，不能直接作为当前 TimeBase 的完整输入。**

[Figshare 官方合集](https://springernature.figshare.com/collections/3258022) · [论文](https://doi.org/10.1038/sdata.2017.52) · [作者代码](https://github.com/gshafiq/SData_CDM)，Ghufran Shafiq、Kalyana C. Veluvolu，Kyungpook National University。原始数据发布许可 CC0；代码另有自身许可。

| 项目 | 取得和核查结果 |
|---|---|
| 采集背景 | 论文报告 11 名男性完成清醒仰卧、自由呼吸、主动屏气、不规则呼吸和运动后恢复；不是整夜睡眠 PSG |
| 本库原件 | Breath Hold.zip：11 条、Free Breathing.zip：51 条、Irregular Breathing.zip：5 条、Post Exercise.zip：5 条；四个条件包属于同一队列，不计为四个独立数据集 |
| 生理数组 | mp36_s 四行依次为手持按钮、胸部应变带、ECG Lead II、鼻部热敏；这四行不等于模型的气流/SpO2/胸/腹四路 |
| 采样和时长 | 原生 100 Hz，实际片段 138.62–280.09 秒；名义相对时间从首个存储点设为零，没有原始逐点时戳 |
| 运动坐标 | vicon_s 保留全部原始行；1 条不符合论文描述的 60 行布局，具体文件见审计，读取器不强行映射这些行的标记身份 |
| 实际缺失 | 72 条生理四行均为有限值；Free_T14 的光学坐标约 2.03% 为非有限值，保留原始缺口，未认证其硬件成因 |
| 事件/同步缺项 | 72/72 条缺少文中 ofst；已取的 11 条屏气片段缺 s_pos/e_pos。按钮仍是原始信号，未自动生成事件区间 |

已核片段的数值、原数组哈希和形状逐条保存在审计；读取器与独立直接 MAT 读取的生理四行逐点一致。论文描述某些松带片段失真，本库保留作者所述条件和原值，不将其直接标成已认证的削顶或掉线。热敏只有一条，没有同步鼻压，不能单独据此评估鼻压与热敏替换的差异。

当前完整组合数组精确重复组 0；这不是完整训练集、时移裁剪或人员去重。原论文说明 S1–S9 与其早期工作重合，不能把前后论文重复计人。缺少 SpO2、独立腹带、人工临床事件及已核整夜分期；严格准入夜和临床监督窗口新增为 0，没有运行 TimeBase。

## 原件与读取

data/ 保存作者 ZIP 原字节，不另生成大量解压副本；均与官方 MD5 匹配。[文件清单](PAYLOADS.json)。

```python
from dataset.scripts.shafiq_native_reader import read_shafiq_trial
r = read_shafiq_trial(
    'dataset/partially_compatible/DC-d9b36b9171bd/data/Breath Hold.zip',
    'Breath Hold/Hold_T1.mat')
# r['signals']['nasal_thermal'] 与 r['signals']['sternal_effort_belt']
# 原幅值、名义时间和缺项标记；不补造人工事件。
```

[完整审计](../../catalog/two_tier/round013/SHAFIQ_native_audit.json) · [读取器](../../scripts/shafiq_native_reader.py) · [作者通道映射代码依据](../../catalog/two_tier/round013/SHAFIQ_author_reader_evidence.json) · [来源身份](metadata.json)
