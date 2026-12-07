# BCG32：自然睡眠中的床垫 BCG 与参考传感器

**部分符合：3 个完整原始呼吸带文件已下载并逐点读取，另保留作者说明和处理脚本；没有把发布的 212 夜全部记作已取得或可训练。**

[Figshare 原始来源](https://doi.org/10.6084/m9.figshare.26013157.v1) · [原始论文](https://www.nature.com/articles/s41597-024-03950-5)。作者 Yong-Xian Li 等。已保存的官方原始元数据为 CC-BY-4.0，当前 API 许可字段为空；[原始许可及文件身份](../../catalog/two_tier/round006/BCG_original_license_metadata.json)保留对应的 ZIP 文件 ID 与发布 MD5。

研究在自然睡眠环境采集床垫 BCG，部分夜还有 Polar H9 心搏间期和电容式胸带参考。原发布共 32 人、212 个 BCG 夜，压缩包仅有 53 个呼吸带 CSV；参考传感器并非每夜齐全。

| 项目 | 本次实际核查 |
|---|---|
| 固定抽样 | 53 份呼吸带文件按名字排序的首、中、末：07_20231116、24_20231201、32_20240125 |
| 原件完整性 | HTTP 范围读取整个所选 ZIP 成员，逐成员 CRC、SHA256 通过；未下载或验证整个 1.6 GB ZIP 的 MD5 |
| 输入 | 每份只有 Resp 胸带数值；本次未下载配对 BCG，不能声称已获得四路同步输入 |
| 时间 | 第二行保存起始 Unix 毫秒时间和 20 Hz，之后每行一个呼吸值，没有独立逐点时间戳 |
| 名义跨度 | 33,836.15、23,223.25、26,006.10 秒，约 6.45–9.40 小时；不是已核监督时长 |
| 完整性限制 | 三份数值有限；等间隔轴由文件 fs 构造，无法仅凭行数排除设备实际掉点 |
| 标签 | 无人工睡眠呼吸事件；不能把没有标注的时间当阴性 |
| 去重 | 三份完整呼吸数组不同；公开人员号不同不等于完整训练集去重已完成 |
| 准入 | 缺气流、SpO2、腹带及人工事件；新增严格训练夜和事件窗口为 0 |

## 原件和读取

原始成员保留在 `data/dataset/`，不改作者目录或 CSV 内容；[文件清单](PAYLOADS.json)。共 3 个呼吸 CSV、1 个说明工作簿、4 个作者脚本；脚本仅归档，没有执行其插补、异常值替换逻辑。

```python
from dataset.scripts.bcg32_native_reader import read_bcg32_resp
r = read_bcg32_resp('dataset/partially_compatible/FIGSHARE_BCG32_212NIGHTS/data/dataset/data/07/Reference/resp/07_20231116_resp.csv')
# 保留 source_first_timestamp_unix_ms；nominal_relative_time_seconds 是名义时钟。
```

适合后续扩展床垫/胸带的条件比较。当前只有胸带原件抽样，不能报告同夜 BCG 对比或整夜 AHI。

[下载与范围证据](../../catalog/two_tier/round006/BCG_download_manifest.json) · [逐条核查](../../catalog/two_tier/round006/BCG_native_audit.json) · [读取器](../../scripts/bcg32_native_reader.py) · [返回目录](../README.md)
