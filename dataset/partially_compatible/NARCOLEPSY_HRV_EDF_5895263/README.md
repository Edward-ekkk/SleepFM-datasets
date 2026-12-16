# 发作性睡病心率变异性研究中的匿名整夜 EDF 样例

## 原件下载

[匿名原始 EDF，305,827,908 字节](<https://zenodo.org/api/records/5895263/files/anonymized_sample.edf/content>) · [Zenodo 记录](<https://zenodo.org/records/5895263>) · [文件大小、发布方 MD5 和完整 SHA-256](<../../catalog/two_tier/round114/sources.json>)

Sarah-Lee Mendenhall，2022 年 1 月 24 日。[Entwicklung einer computergestützten Analyse der Herzratenvariabilität bei Narkolepsie](<https://doi.org/10.5281/zenodo.5895263>)。原件采用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)，使用时请注明来源和所作改动。下载指向发布方原件。此处提供自行编写的读取程序及匿名统计。

## 采集条件与时间轴

作者提供一份硕士研究样例，未确认年龄、个体诊断、机构及采集设备。全文件 27,242 秒，即 7 小时 34 分 2 秒。逐秒核对 EDF+C 时间标记，从 0 秒连续到 27,241 秒。记录时长不等于睡眠时长。34 路数值信号之外另有一条 EDF+ 注释轨。

| 文件中的名称 | 采样率 | 对应输入 |
|---|---:|---|
| Druck Flow | 256 Hz | 气流版本一，名称指向压力 |
| Flow Th | 32 Hz | 气流版本二，疑似热敏 |
| SPO2 | 4 Hz | 血氧 |
| RIP.Thrx | 32 Hz | 胸部努力 |
| RIP.Abdom | 32 Hz | 腹部努力 |

五路均用原始字节和 pyedflib 两种方法核对采样值及定标。气流传感器说明字段为空，未确定导管设置或热敏元件类型。注释仅为测量开始、关灯、开灯。没有呼吸事件起止和人工睡眠分期，未知标签全部为 -1，不能按阴性训练或计算 AHI。

## TimeBase 读取结果

输入顺序始终为气流、血氧、胸带和腹带。两版各选一路气流。按仓库实现转为 32 Hz，首尾各裁 900 秒，80 秒上下文每 10 秒移动一次。共有 2,537 个可选起点。压力版 1,583 个通过信号检查，另一版 1,614 个。按两个版本共同有效的采样点归一化后，1,583 个共同窗口的血氧和胸腹带逐点一致。

共同排除 954 个窗口。其中 923 个涉及胸带端点，527 个仅涉及胸带，31 个仅涉及压力气流。端点会触发既有质控，不能仅凭此判断设备削顶。还发现血氧不在 (0,100] 范围的连续记录最长 123.75 秒。未推断掉线的物理原因。

在现有 LFS 和三个归档清单的 5,526 个不同文件散列中没有整件命中。未进行该样例与训练集的跨版本波形及个体独立性核验。两路气流只计一份原件，新增人工监督记录为 0。

## 复核方式

下载上方原件，安装 NumPy、SciPy、pyedflib 和 h5py。在仓库根目录运行下方命令，仅输出汇总。用 read_views(path) 返回的 views["paired"] 取得两组数组及未知标签计划。

~~~sh
python dataset/catalog/two_tier/round114/read_5895263.py anonymized_sample.edf
~~~

[读取程序](<../../catalog/two_tier/round114/read_5895263.py>) · [逐通道核对与窗口损失](<../../catalog/two_tier/round114/signals.json>)

## 实验用途

**部分符合。** 同夜两路气流、血氧和独立胸腹带均可读取。没有人工呼吸事件，1,583 个共同窗口仅用于采集质量对照。 本次新增严格准入 0 夜。

[发布方说明](<https://zenodo.org/records/5895263>) · [核查证据与开放范围](<../../catalog/two_tier/round114/sources.json>) · [本批汇总](../../catalog/two_tier/round114/README.md) · [返回来源目录](../README.md)
