# Nox 厂商支持站的成人呼吸监测示例

## 原件下载

[鼻压原件示例（NDF）](<https://drive.usercontent.google.com/download?id=1B5ofAZJFjZ8gMf1_wRScjDOj0_Gs_y26&export=download&confirm=t>) · [厂商支持站](<https://support.noxmedical.com/hc/en-us/sections/201822583-PG-Demonstration-Recordings>)

每个成人文件夹中选择 nasal pressure.ndf、thorax.ndf、abdomen.ndf、spo2.ndf 和 data.ndb。两个 PLM 文件夹的波形相同。

| 教学目录 | 波形及评分 |
|---|---|
| Adult PLM + Flow Limitation | [厂商原始文件夹](<https://drive.google.com/drive/folders/1BBxkRFOf4IMCsggKBQeOA0b3cWG-IWf9?usp=sharing>) |
| Adult PLM 1 | [厂商原始文件夹](<https://drive.google.com/drive/folders/1F9HpY4ft9veGxKHM53CHRM2jwDw_PlmO?usp=sharing>) |
| Adult PLM 0 | [厂商原始文件夹](<https://drive.google.com/drive/folders/1AAY9b3Sd2veAV9cSq4AKfGC9T8DCqdOU?usp=sharing>) |
| Adult Bruxism 2 | [厂商原始文件夹](<https://drive.google.com/drive/folders/17SX4K_JjH3kt9ui4c75OvyboHdYJjmZC?usp=sharing>) |
| Adult Bruxism 1 | [厂商原始文件夹](<https://drive.google.com/drive/folders/1F9R9AknGx3J4VXmVjmxuccTP-C_kl0Ly?usp=sharing>) |
| Adult Apneic + Flow Limitation | [厂商原始文件夹](<https://drive.google.com/drive/folders/1qhPkYbLRTinp64uQVGGMNjYDCqjlOwVf?usp=sharing>) |

三组带标记的示例按评分版本分别检查。至少一个版本完整标为阳性的 10 秒目标位置去重后有 70 个，其中仅 6 个在本组全部未删除版本中均为阳性。其他位置保留未知。详见[窗口结果](../../catalog/two_tier/round084/nox_positive_windows.json)和[复算方法](../../catalog/two_tier/round084/README.md)。

**部分符合。** 六个成人目录含五组不同的四通道波形；三组有可对齐的人工呼吸标记，评分版本和阴性覆盖未确定。

支持站 8 个目录中，6 个由厂家标为成人，另 2 个标为儿童。六个成人目录的气流、血氧、胸带和腹带原件逐件读回，共 24 份，同时读回 6 个 SQLite 评分数据库。两个 PLM 目录的四通道文件 SHA-256 完全相同，其中 4 条人工标记（类型、起止与重数）也相同。其余文件与这组一起构成 5 组不同的四通道文件身份。这一结果不证明有 5 名不同的受试者。

鼻压原生采样为 200 Hz，胸腹带各 20 Hz，血氧约 3 Hz。Adult Bruxism 2 的血氧起点比该目录最早的波形晚约 44 分 37 秒，中间另有 53.41 秒的块间空档。这个目录只见自动呼吸标记。Adult Apneic + Flow Limitation 的鼻压文件含两段采样，中间相隔 67,648 秒。按采样块保留空档；不能将两次采集拼成一段连续的整夜输入。现有目录名没有提供可核实的同夜热敏通道。

呼吸标记只取正式评分表中未删除、正时长、归为 manual 的暂停或低通气。同一波形组内跨多个历史评分版本，以（类型、开始、结束）辨认不同标记。94 条均落在四条原始信号实际覆盖的时段，且样本有限。血氧在 (0,100]%，三条呼吸波形在各标记内均有变化。这是局部可读性验证。研究未核实唯一的最终评分版本、全夜阴性标注、波形质量终审或与实际训练集的受试者独立性。**94 是历史标记行数，不能当作独立临床事件数、夜数或整夜 AHI 的分子。**

| 不同的四路波形组 | 跨版本不同人工标记 | 各未删除评分版本的标记数 | 四路均可读的标记 |
|---|---:|---|---:|
| Adult PLM + Flow Limitation | 4 | 4, 4, 4 | 4 |
| Adult Bruxism 1 | 87 | 0, 42, 42, 42, 42, 51, 51, 78 | 87 |
| Adult Apneic + Flow Limitation | 3 | 1, 2 | 3 |

厂商允许非商业下载，并要求再分发取得书面许可。公开目录提供厂商入口、核对结果与读取代码，读者可直接取回厂家原件。当前正式准入 0 夜。[厂商目录](https://support.noxmedical.com/hc/en-us/sections/201822583-PG-Demonstration-Recordings) · [厂商使用条件](https://noxmedical.com/legal-disclaimer/) · [原件目录与校验](../../catalog/two_tier/round083/nox_legacy_public.json) · [信号与人工区间读取代码](../../catalog/two_tier/round083/read_legacy_nox_events.py) · [复算与范围](../../catalog/two_tier/round083/README.md)
