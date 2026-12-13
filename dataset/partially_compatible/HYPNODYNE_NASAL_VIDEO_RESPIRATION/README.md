# Hypnodyne 的鼻部热敏、视频呼吸与真实运动干扰示例

## 原件下载

[同段鼻部热敏与视频呼吸原始 EDF 压缩包](<https://hypnodynecorp.com/downloads/nasal-v-test-20251124004903.zip>)

厂商示例含左右鼻孔热敏和视频估计的呼吸，另有约十小时记录及血氧样例包；没有专家逐事件标签，示例之间不视为同夜四路。

[长时鼻部传感器记录](<https://hypnodynecorp.com/downloads/nasalv-10hrs.zip>) · [独立血氧样例](<https://hypnodynecorp.com/downloads/Hypnodyne_sample_files_oximetry.zip>) · [发布方原始记录（可能需要浏览器打开）](<https://hypnodynecorp.com/ncrs.php>) · [项目文件清单或核查记录](<ORIGINALS_SOURCE_DOWNLOAD.json>)

**部分符合。** 可研究同段热敏气流与视频呼吸的差异，以及人在画面中移动或离开后的视频信号变化。发布方未给出逐段掉线、削顶或人工暂停/低通气标签，也未说明可核对的独立参与者人数。新增事件监督原始夜 0。[视频呼吸示例](https://hypnodynecorp.com/ncrs.php) · [鼻部传感器原理](https://hypnodynecorp.com/azdiff.php)

| 作者原包 | 包内可读信号与时长 | 可以回答的问题 |
|---|---|---|
| [鼻气流与视频同段](https://hypnodynecorp.com/downloads/nasal-v-test-20251124004903.zip) | 左右鼻孔热敏和视频呼吸 EDF 均为 6,495 秒（1 小时 48 分 15 秒）。另有光学传感器分量。 | 比较接触式热敏与基于体动的视频估计。鼻孔左右两路都是热敏。 |
| [长视频呼吸示例](https://hypnodynecorp.com/downloads/nasalv-10hrs.zip) | 单一视频呼吸 EDF 为 35,685 秒（9 小时 54 分 45 秒）。作者描述了人员不在场、较晚入睡和多次改变体位。 | 观察视频信号在真实干扰下的变化；各段原因与时点须有独立参考才能量化。 |
| [独立发布的鼻部/血氧传感器示例](https://hypnodynecorp.com/downloads/Hypnodyne_sample_files_oximetry.zip) | 左右鼻孔热敏各含 28,491 个完整秒，末尾另有 170 和 189 个导出样本。附光学分量和 `spo2.txt`。 | 核对鼻部传感器的输出。它与前两包之间的人员及时间对应关系未知。 |

三包都能从作者站点匿名下载，合计 57,929,207 字节。已校验各包 SHA-256 和 ZIP 内部 CRC。仓库提供原件直链与校验值。作者页面未列明公开再分发这些记录的许可。[下载清单](ORIGINALS_SOURCE_DOWNLOAD.json) · [血氧和鼻气流发布字典](https://hypnodynecorp.com/sampledatafiles.php)

### 读取 EDF 呼吸信号

在仓库根目录运行下面的命令，即可使用已有下载器获取三个原包。

```shell
python dataset/scripts/fetch_source_originals.py dataset/partially_compatible/HYPNODYNE_NASAL_VIDEO_RESPIRATION
```

在本 README 所在目录中：

```python
from reader import read_respiration

stream = read_respiration("data/nasal-v-test-20251124004903.zip", "NASAL L.edf", start_sample=0, sample_count=256)
samples = stream["digital_counts"]
export_hz = stream["export_rate_hz"]
```

读取器直接从 ZIP 读取原始有符号 16 位计数，返回 EDF 的导出采样率、相对于该文件起点的时间和尾部样本数。7 个已检查的 EDF 均以 256 Hz 导出；厂商给出的 ZMax 鼻部装置采样率为 85.33 Hz。两者用于不同环节。视频 EDF 将数字上限写为 +32768，常规严格 EDF 读取器会据此报错。此处按包内真实编码读取，保留原文件字节。[读取代码](reader.py) · [格式与边界验证](../../catalog/two_tier/round041/reader_verification.json)

这三个包没有列出独立胸腹带或人工呼吸事件表。两个鼻孔、原始与已处理信号、同段的视频均不增加原始夜数。此前的 Vitaport/ZMax 对照片段使用另一份压缩包。[已有 PSG 对照来源](../SOURCE_Hypnodyne_official_PSG_comparison_sample/README.md)
