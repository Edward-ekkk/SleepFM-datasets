# WoW — Wearable Respiration Monitoring Dataset

## 原件下载

[下载作者原包](<https://data.mendeley.com/public-files/datasets/9h2y3z8x5r/files/08c5690a-803b-478d-884a-b9f73b2554f1/file_downloaded>)

包内含 120 份实验 CSV，可读取多传感器呼吸数据。未配套血氧与人工睡眠呼吸事件。

[发布方说明](<https://data.mendeley.com/datasets/9h2y3z8x5r/1>)

<!-- task-usability-current -->
**用途排查（2026-12-07）：其他模态/监护时序：辅助研究或读取诊断。**

按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：全包 120 原始 CSV 已核；缺血氧/人工呼吸事件，保留不规则时钟和多传感器研究用途

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

**部分符合：原始压缩包已下载，120 个原始 CSV 全部读取核查；不具备当前四通道睡眠事件监督条件。**

[官方来源与作者](https://data.mendeley.com/datasets/9h2y3z8x5r/1) · DOI 10.17632/9h2y3z8x5r.1 · CC-BY-4.0，无需申请。

葡萄牙科英布拉大学团队采集可穿戴呼吸贴片数据。作者报告 4 名受试者；实际文件包含不同贴片、坐/站/半卧及移动条件下 30 个采集组。每组有鼻部热敏参考，10 组还含两路应变信号。不同贴片/姿势不是新增受试者，30 组也不是 30 个睡眠夜。

| 项目 | 文件核验结果 |
|---|---|
| 原始包 | DataSet_RR.zip，21,090,263 字节；作者 SHA256 与全包 ZIP CRC 通过 |
| 内容 | 120 个原始 CSV，另有作者的 PDF、图片和 pickle 分析产物；pickle 没有反序列化，不当原始信号 |
| 信号 | 热敏、应变、IMU；部分条件有 BioZ。没有发布完整 Flow/SpO2/Thor/Abdo 实测组合，尤其缺 SpO2 |
| 原始时长 | 热敏各组约 530.30–948.20 秒；这只是记录跨度，不是通过训练质控的有效监督时长 |
| 时间轴 | 48 个 CSV 有非递增时刻：30 个 IMU、11 个热敏、7 个第二应变流。采样间隔不规则，不能据行号假定固定采样率 |
| 同步边界 | 保留原始日期时刻；BioZ 使用独立的相对秒数，其与其他流的锚点尚未证实；共同文件名前缀不是同步证明 |
| 标签 | 姿势/实验条件来自目录和文件名；没有人工 apnea/hypopnea 起止，不构造呼吸阴性窗口 |
| 准入 | 事件监督时长和窗口 0；严格成人睡眠训练夜 0；未完成与完整训练集去重 |

可用于研究传感器、姿势和运动对呼吸波形的影响，以及不规则时间戳的处理。不能直接送入当前 TimeBase 或报告 AHI ACC。120 个原始 CSV 未发现字节完全相同的重复文件；这不排除时移、裁剪或同受试者重复采集。

## 文件与读取

原始包就在本数据集的 `data/DataSet_RR.zip`，使用 Git LFS 下载实际内容；[文件清单和 SHA256](PAYLOADS.json)。

```python
from dataset.scripts.wow_native_reader import read_wow_csv
record = read_wow_csv(
    'dataset/partially_compatible/WOW_RESPIRATION/data/DataSet_RR.zip',
    'DataSet_P1/_Subject1_P1/test1_sitting_therm_out.csv',
    require_monotonic=False,  # 仅诊断：保留重复时刻，不排序/补值
)
```

默认严格模式会拒绝非递增时钟，诊断模式保留原始行与异常索引。传感器数字单位未被替换成未经证实的生理单位，也没有伪造四路输入。

[逐文件和逐采集组结果](../../catalog/two_tier/round002/WOW_native_audit.json) · [读取器](../../scripts/wow_native_reader.py) · [核查脚本](../../scripts/audit_wow_originals.py) · [返回目录](../README.md)
