# SAR20 — measured respiratory-belt references

## 原件下载

[SAR20 作者数据包](<https://uni-siegen.sciebo.de/s/c6mlUI5JDTDapBc/download>)

机构发布深度相机实验与呼吸带数据；本项目完整核查了 14 人的 42 个呼吸带 CSV。深度视频未逐件核查。

[发布方说明](<https://ubi29.informatik.uni-siegen.de/usi/data_sar20.html>)

<!-- task-usability-current -->
**用途排查（2026-12-07）：其他模态/监护时序：辅助研究或读取诊断。**

按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：14人42段实测呼吸带已核；1段实测10Hz其余20Hz；深度视频未下载，再分发许可待明确

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

**部分符合：14人、42段原始呼吸带CSV已完整取得并逐段核查；没有下载对应深度视频，不能称为42组双模态验证完成。**

[作者大学页面](https://ubi29.informatik.uni-siegen.de/usi/data_sar20.html) · [论文](https://doi.org/10.3390/s20143884)。Jochen Kempfle、Kristof Van Laerhoven 使用 Kinect v2 与 Vernier GDX-RB 胸部力传感呼吸带进行对比。论文整体有24名参与者，其中14人参与呼吸带比较；本次实际取得的是这14人的42段参考信号。

作者整包6.63GB。本次先核固定首、中、尾3段，再按HTTP范围取得全部小型参考CSV，保留完整成员CRC、SHA256及下载前后相同ETag；没有验证整个父ZIP的哈希。原始深度记录149个只是包目录中看到的数量，下载数为0。

| 项目 | 实际核查 |
|---|---|
| 原始字段 | 时间秒、胸带力N、稀疏设备呼吸率bpm；设备呼吸率空白保持空白，不补成连续标签 |
| 时长 | 42段约103.95–198.95秒；文件名3m是相机距离3米，不能当成记录时长3分钟 |
| 时间步长 | 41段50ms，19_stand_3m_fast_rb为100ms即10Hz，与论文统一20Hz说明有差异，按实存时间读取 |
| 导出结构 | 两个CSV另含全空的第二组列；另一CSV唯一有效组名为Datensatz 2。读取器依据非空组与单位核对，不固定取第一组 |
| 质量与去重 | 所有力值有限、时钟严格递增；42段完整时间+力值无精确重复；未完成跨库裁剪/人员/训练集去重 |
| 标签 | 任务条件和设备呼吸率不是人工睡眠事件，不能生成apnea/hypopnea监督；深度与呼吸带对齐也尚未实测 |

当前缺完整气流/SpO2/独立胸腹四路和临床事件。可用于不同呼吸频率条件下的实测胸带研究；新增严格训练夜、临床事件窗口和模型实验均为0。

作者许可科学、非商业使用并要求引用，但未明确原始数据再分发条件；原CSV留在研究缓存，本目录提供证据和读取器。

```python
from dataset.scripts.sar20_belt_reader import read_sar20_belt
r = read_sar20_belt('19_stand_3m_fast_rb.csv')
# 时间戳按源文件保留；设备呼吸率不是人工呼吸事件。
```

[本地原件清单](ORIGINALS_LOCAL_ONLY.json) · [逐段审计](../../catalog/two_tier/round017/SAR20_native_audit.json) · [读取器](../../scripts/sar20_belt_reader.py) · [来源身份](metadata.json)
