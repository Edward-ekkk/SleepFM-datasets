# LLaMAC — emotion-elicitation respiration recordings

## 原件下载

[1.zip（参与者 1 的原始信号）](<https://ndownloader.figshare.com/files/53570540>)

情绪诱发实验的人体生理信号。已读 3 名参与者 150 段约 60 秒的呼吸数据，问卷标签描述情绪。

[Figshare 作者发布元数据](<https://api.figshare.com/v2/articles/28748696/versions/6>) · [发布方原始记录（可能需要浏览器打开）](<https://figshare.com/articles/dataset/LLaMAC_Low-cost_Biosignal_Sensor_based_Large_Multimodal_Dataset_for_Affective_Computing/28748696/6>) · [项目文件清单或核查记录](<../../catalog/cloud_archive/20261210/direct_files.json>)

## 原件归档 · 2026-12-10 第二批

原发布中编号 1、60、114 的三个参与者 ZIP，研究任务为情绪诱发。本批收录 3 份不同内容，共 89,746,096 字节。此版本在出版方登记的 DOI 元数据中明确采用 CC BY 4.0，补全了早期 Figshare 接口缺失的许可字段。[版本许可记录](https://api.datacite.org/dois/10.6084/m9.figshare.28748696.v6)

署名为 Chang-Gyu Lee、Joo Young Kim。原件保留来源许可。[原始发布](https://doi.org/10.6084/m9.figshare.28748696.v6) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

在仓库根目录运行 `python dataset/scripts/restore_release_originals.py --source DC-54391ebd3e79 --output restored` 即可按原文件名下载并校验。[批次清单与恢复说明](../../catalog/cloud_archive/20261210/README.md)

<!-- public-original-files:start -->
### 逐文件下载

点击左列文件名即可单独下载。右列追溯到作者的原始发布；若标有 ZIP 名称，可在该包中按列出的路径找到同一文件。每件的完整 SHA-256 见[逐文件清单](../../catalog/cloud_archive/20261210/direct_files.json)。

3 个作者压缩包均能从 GitHub 单独下载，已匿名回读并核验大小和 SHA-256。[归档回执](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/originals-20261210-02/PUBLIC_READBACK.json)

| 原始文件名和下载链接 | 字节 | 作者发布 |
| --- | ---: | --- |
| [1.zip](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/originals-20261210-02/DC-54391ebd3e79--1.zip) | 30,429,659 | [作者原文件](https://ndownloader.figshare.com/files/53570540) |
| [114.zip](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/originals-20261210-02/DC-54391ebd3e79--114.zip) | 29,309,239 | [作者原文件](https://ndownloader.figshare.com/files/53570486) |
| [60.zip](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/originals-20261210-02/DC-54391ebd3e79--60.zip) | 30,007,198 | [作者原文件](https://ndownloader.figshare.com/files/53570684) |
<!-- public-original-files:end -->

<!-- task-usability-current -->
**用途排查（2026-12-07）：其他模态/监护时序：辅助研究或读取诊断。**

按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：3名参与者、150段约60秒原始呼吸已核；情绪问卷非事件标签，当时仍待核原件许可。该版本的许可补证见本页第二批归档说明

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

**部分符合：3名参与者、150段原始呼吸试验已经核查。不是150人或150个睡眠夜，当前不能直接用于 TimeBase 事件监督。**

[官方 Figshare v6](https://figshare.com/articles/dataset/28748696/6) · [论文](https://doi.org/10.1038/s41597-025-06165-4)。作者 Chang-Gyu Lee、Joo Young Kim 等以短视频诱发情绪，发布呼吸、脑电、腕带信号和自评问卷。当前官方文件列表包含108个参与者压缩包；本次固定选择数字编号首、中、尾 1、60、114，未把完整发布人数计入已下载。

| 核查项目 | 实际结果 |
|---|---|
| 原件 | 3个完整ZIP；官方MD5及全部成员CRC通过。每包151个文件，原有EEG/腕带内容保留但本轮未做数值验证 |
| 呼吸 | 每人50段，共150段；Time与Force (N)两列，保留原始力值，不冒充气流或血氧 |
| 时间 | 本地日期时间精确到微秒，时区未注明；每段首末跨度59.900–60.001秒，594–595个样本 |
| 采样 | 实测时间步长中位数对应约9.895–9.918 Hz；不强行当作精确10 Hz，也不跨设备强行对齐 |
| 质量 | 全部呼吸值有限、时间严格递增；无超过各段中位步长1.5倍的间隙。这个检查不等于证明硬件从未丢帧 |
| 标签 | 每段对应1行效价、唤醒度、喜爱程度等情绪自评；不是呼吸暂停起止标注 |
| 去重 | 150段的完整时间+值哈希、纯值哈希均无精确重复；没有完成跨库裁剪、受试者或完整训练集去重 |

缺少模型完整的实测气流、SpO2及独立胸腹四路，也没有临床事件。单段约60秒，短于当前80秒模型上下文；不能跨试验间隔拼接凑长度。可以用于短时呼吸采集和不规则时间戳研究。新增事件监督窗口、严格训练夜和模型实验均为0。

## 原件与读取

早期核查时，Figshare 当前接口及 v6 接口均未填写许可，当时仅公开了说明、哈希和读取代码。此后通过出版方登记的 v6 DOI 元数据确认了 CC BY 4.0，见本页第二批归档说明。

```python
from dataset.scripts.llamac_native_reader import read_llamac_respiration, read_llamac_questionnaire
r = read_llamac_respiration('1.zip', 'respiration_1.csv')
q = read_llamac_questionnaire('1.zip')
# 原始日期时间、相对时钟与力值保留；不生成临床事件标签。
```

[原件清单](ORIGINALS_LOCAL_ONLY.json) · [150段逐段审计](../../catalog/two_tier/round015/LLAMAC_native_audit.json) · [读取器](../../scripts/llamac_native_reader.py) · [来源身份](metadata.json)
