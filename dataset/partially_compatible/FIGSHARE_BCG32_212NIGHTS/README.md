# BCG32：自然睡眠中的床垫 BCG 与参考传感器

## 原件下载

[床垫 BCG 夜间数据 dataset.zip](<https://ndownloader.figshare.com/files/46976602>)

32 人、212 个 BCG 夜，原包有 53 份呼吸带文件；项目逐点读取 3 份呼吸带及同夜 BCG。呼吸参考与人工事件覆盖不足。

[发布方原始记录（可能需要浏览器打开）](<https://doi.org/10.6084/m9.figshare.26013157.v1>) · [项目文件清单或核查记录](<PAYLOADS.json>)

<!-- task-usability-current -->
**用途排查（2026-12-07）：其他模态/监护时序：辅助研究或读取诊断。**

按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：3 个完整呼吸带原始成员已读；212 夜仅为作者总规模，缺模型四通道与事件真值

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

**部分符合：3 个完整原始呼吸带文件及对应的 3 个同夜 BCG 文件已下载并逐点读取，另保留作者说明和处理脚本；没有把发布的 212 夜全部记作已取得或可训练。**

[Figshare 原始来源](https://doi.org/10.6084/m9.figshare.26013157.v1) · [原始论文](https://www.nature.com/articles/s41597-024-03950-5)。作者 Yong-Xian Li 等。已保存的官方原始元数据为 CC-BY-4.0，当前 API 许可字段为空；[原始许可及文件身份](../../catalog/two_tier/round006/BCG_original_license_metadata.json)保留对应的 ZIP 文件 ID 与发布 MD5。

研究在自然睡眠环境采集床垫 BCG，部分夜还有 Polar H9 心搏间期和电容式胸带参考。原发布共 32 人、212 个 BCG 夜，压缩包仅有 53 个呼吸带 CSV；参考传感器并非每夜齐全。

| 项目 | 本次实际核查 |
|---|---|
| 固定抽样 | 53 份呼吸带文件按名字排序的首、中、末：07_20231116、24_20231201、32_20240125 |
| 原件完整性 | HTTP 范围读取整个所选 ZIP 成员，逐成员 CRC、SHA256 通过；未下载或验证整个 1.6 GB ZIP 的 MD5 |
| 输入 | 20 Hz 呼吸带与 140 Hz 床垫 BCG 已配对，仍缺当前模型的气流、SpO2、独立腹带 |
| 时间 | 第二行保存起始 Unix 毫秒时间和 20 Hz，之后每行一个呼吸值，没有独立逐点时间戳 |
| 名义跨度 | 33,836.15、23,223.25、26,006.10 秒，约 6.45–9.40 小时；不是已核监督时长 |
| 完整性限制 | 三份数值有限；等间隔轴由文件 fs 构造，无法仅凭行数排除设备实际掉点 |
| 标签 | 无人工睡眠呼吸事件；不能把没有标注的时间当阴性 |
| 去重 | 三份完整呼吸数组不同；公开人员号不同不等于完整训练集去重已完成 |
| 准入 | 缺气流、SpO2、腹带及人工事件；新增严格训练夜和事件窗口为 0 |

## 原件和读取

原始成员保留在 `data/dataset/`，不改作者目录或 CSV 内容；[文件清单](PAYLOADS.json)。共 3 个呼吸 CSV、3 个同夜 BCG CSV、1 个说明工作簿、4 个作者脚本；脚本仅归档，没有执行其插补、异常值替换逻辑。

```python
from dataset.scripts.bcg32_native_reader import read_bcg32_resp
r = read_bcg32_resp('dataset/partially_compatible/FIGSHARE_BCG32_212NIGHTS/data/dataset/data/07/Reference/resp/07_20231116_resp.csv')
# 保留 source_first_timestamp_unix_ms；nominal_relative_time_seconds 是名义时钟。
```

同夜起点并不相同：呼吸带相对 BCG 的起点差分别为 +138.099、−74.015、+117.629 秒；按发布起点和采样率得到的名义重叠为 33,836.15、23,149.235、26,006.10 秒。读取器不按行号强行对齐，也未独立验证设备时钟漂移。新增的是同 3 夜的传感器原件，不增加夜数。

可继续做床垫/胸带形态及条件比较，不能报告当前四通道整夜 AHI。[配对起点与重叠证据](../../catalog/two_tier/round007/BCG_pair_native_audit.json)；BCG 用 `read_bcg32_signal(path, 'BCG')` 读取。

[下载与范围证据](../../catalog/two_tier/round006/BCG_download_manifest.json) · [逐条核查](../../catalog/two_tier/round006/BCG_native_audit.json) · [读取器](../../scripts/bcg32_native_reader.py) · [返回目录](../README.md)
