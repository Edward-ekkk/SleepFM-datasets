# WestRo COPD — author-released native EDF example

## 原件下载

[下载作者发布的 1 份 EDF 样例](<https://drive.usercontent.google.com/download?id=1qN3RvNNA2KnmVmZpy_PrY1xjrSz79nNS&export=download&confirm=t>)

该样例长 13.5 小时，有四个呼吸相关通道，无配套分期或人工呼吸事件。这一入口只覆盖作者实际发布的样例。

[作者的 EDF 云盘文件夹](<https://drive.google.com/drive/folders/15VuS5EbrmnktFh9dsAX1NRQX-t-eGzV_>) · [发布方说明](<https://github.com/chenzhoy/Fractional-dynamics-foster-deep-learning-of-COPDstage-prediction>)

<!-- task-usability-current -->
**用途排查（2026-12-07）：原生四通道已核：尚未完成当前模型适配。**

1条13.5小时四路EDF原生解码；可研究气流/胸腹/血氧采集，缺人工事件与分期，未适配当前模型，再分发许可待核。

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

**部分符合：1 条 13.50 小时 EDF 已匿名公开下载，四个实际通道已逐点核对。没有人工呼吸事件或分期，当前不能用于事件监督或整夜 AHI ACC。**

[论文](https://doi.org/10.1002/advs.202203485) · [作者代码与数据入口](https://github.com/chenzhoy/Fractional-dynamics-foster-deep-learning-of-COPDstage-prediction) · [作者 EDF 文件夹](https://drive.google.com/drive/folders/15VuS5EbrmnktFh9dsAX1NRQX-t-eGzV_)。

Chenzhong Yin、Mihai Udrescu 等公开的 COPD 研究示例，作者说明为轻度 COPD 患者记录。论文介绍 WestRo 队列采用 NOX T3 等设备；本次仅核查作者实际提供的 1_test_00.edf，不能把整个论文队列的规模计成已下载。

| 核查项目 | 结果 |
|---|---|
| 原件完整性 | 864,291,944 字节，与作者云盘文件 MD5 一致；本地 SHA256 留存；完整 EDF 字节数与头部参数严格一致 |
| 实测四路 | Nasal Pressure 200 Hz、SpO2 3 Hz、Thorax 20 Hz、Abdomen 20 Hz；均为实际存储通道 |
| 时间 | 4861 个 10 秒数据块，48610 秒；连续 EDF 的名义采样时轴，记录时长不是人工睡眠时长 |
| 独立读取检查 | 自编读取器和 pyEDFlib 的四路全部数字样本相同，物理值标定差异小于数值容差；未重采样或补齐 |
| 实际质量问题 | SpO2 范围 0–127，约 1.498% 超出 0–100，不能把 127 当正常血氧；保留原值与异常统计 |
| 边界与平直 | 鼻压有少量数字上下界样本，最长完全相同值跨度 8.7 秒；胸腹各有约11.15秒相同值。未认证其硬件成因或将其标为呼吸暂停 |
| 标签 | EDF 无 annotation 通道，作者示例目录没有配套事件或分期文件；COPD 疾病等级不是睡眠呼吸事件标签 |

已与本库现有公开 PAYLOADS 的完整文件 SHA256 比较，没有精确文件匹配；未完成完整训练集、跨来源裁剪/平移或受试者去重。可研究真实鼻压/胸腹/血氧采集和读取，但严格训练夜、可用临床监督窗口及新模型实验均为 0。

## 存储、许可与读取

**原件已取得，仅保存在研究缓存；本目录公开 README、哈希、审计和读取器。** 作者公开下载可访问，但尚未确认外部云盘数据的再分发许可；不把论文开放许可或代码仓库存在当作原始数据再分发授权。原件位置及完整性见 [本地原件清单](ORIGINALS_LOCAL_ONLY.json)，可从上方作者入口下载同一文件。

```python
from dataset.scripts.westro_native_reader import read_westro_native
r = read_westro_native('你从作者处取得的1_test_00.edf')
# r['signals'] 分别保留原始采样率、数字值、物理值和相对时间。
# 读取器拒绝把不连续 EDF+D 强行解释成均匀时轴。
```

[完整核查](../../catalog/two_tier/round014/WESTRO_native_audit.json) · [读取器](../../scripts/westro_native_reader.py) · [来源追溯](../../catalog/two_tier/round014/WESTRO_author_source_review.json) · [来源身份](metadata.json)
