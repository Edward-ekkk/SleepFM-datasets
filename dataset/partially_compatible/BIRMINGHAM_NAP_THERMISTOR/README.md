# 伯明翰两次午睡的热敏气流与吸气峰

## 原件下载

[P29_obj_dat.mat 午睡处理后信号](<https://osf.io/download/64f9836d989de63445dd14b0/>)

作者开放 20 人、40 次午睡的处理后 MAT 与算法呼吸峰等标记。已核信号样例有脑电和热敏气流，缺胸带、腹带、血氧与人工暂停标注。原始实验数据另有限制。

[同次午睡的算法标记](<https://osf.io/download/gt8z5/>) · [发布方说明](<https://doi.org/10.17605/OSF.IO/D6YHB>) · [项目文件清单或核查记录](<../../catalog/cloud_archive/downloads/birmingham.md>)

[按午睡实验编号选择信号和配套标记](../../catalog/cloud_archive/downloads/birmingham.md)。

[40 次午睡信号与标记的逐件作者直链和 SHA-256](sessions.json) · [GitHub 已存的 41 份文件](https://github.com/Edward-ekkk/SleepFM-datasets/releases/tag/birmingham-nap-respiration-osf-d6yhb)。公开的是作者处理后的信号与标记，原始实验数据另有伦理限制。

**部分符合。** 20 名参与者各做两次白天的午睡实验，两次间隔至少一周，一次学习物体，一次学习场景。研究使用 Embla 热敏气流传感器记录呼吸，另采脑电、肌电和心电，两名评分者离线判读睡眠分期。40 次实验来自同一组 20 人。文章没有专门筛查睡眠呼吸障碍，无法把没有暂停标记的时间当作可靠阴性。[论文与采集说明](https://doi.org/10.1038/s41467-023-43450-5)

| 可取得的材料 | 已核查的内容 |
|---|---|
| 40 份睡眠相关标记 MAT | 均从作者 OSF 下载，逐份对上 SHA-256。共 37,167 个 BreathMetrics 算法吸气峰，物体任务 18,183 个、场景任务 18,984 个。它们反映呼吸相位，不能代替人工暂停和低通气事件。 |
| 40 份处理后信号 MAT | 作者目录提供全部下载链接及哈希。本库实际取回其中 1 份 `P29_obj_dat.mat`，包含 54 个 EEG 通道和一个热敏 `resp` 通道。样例没有胸带、腹带及血氧。 |
| 本库归档 | 40 份标记和 1 份代表性信号共 457,148,162 字节，GitHub Releases 按作者原名保存。其余 39 份处理后信号可从作者站直接下载。 |

**时间轴使用作者给出的时间向量。** 样例的 `resp` 为 200 Hz，有 1,024,251 个有限值，记录首末采样点相距 5,374.335 秒。时间向量出现 24 次大于常规 5 毫秒步长的跳变，合计多出 253.085 秒。397 个吸气峰均落在有效数组位置。文件只证明发布后的时间轴有间隔，其成因无法据此区分。做窗口实验时应避开跨间隔的窗口；按样本序号除以采样率会把时间提前。[逐次文件、样例实测及作者直链](sessions.json)

在同一目录放置一对同名次的 MAT，再运行下面命令。Python 接口返回原发布数值、时间戳、零起始吸气索引、对应秒数和时间跳变位置。需要 h5py 和 NumPy。[读取器](read_session.py)

```sh
python read_session.py P29_obj_dat.mat P29_obj_graphelements.mat
```

Thomas Schreiner 等公开的 OSF 处理后数据采用 CC0 1.0。作者在论文中说明实验原始数据受伦理限制。这里保存的是作者已开放的处理后 MAT，归档字节未经修改。严格准入 0 夜。[GitHub 直接下载](https://github.com/Edward-ekkk/SleepFM-datasets/releases/tag/birmingham-nap-respiration-osf-d6yhb) · [匿名回读明细](release_readback.json) · [作者项目](https://doi.org/10.17605/OSF.IO/D6YHB) · [OSF 项目元数据](https://api.osf.io/v2/nodes/d6yhb/)
