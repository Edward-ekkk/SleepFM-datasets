# BreathMetrics — author respiratory waveform example

## 原件下载

[作者工具箱 sample_data.mat](<https://raw.githubusercontent.com/zelanolab/breathmetrics/master/sample_data.mat>)

工具箱公开的演示文件包含 humanAirflow 向量。采集者身份、设备、单位及单独的数据许可未核实。适用于读入示例。

[发布方说明](<https://github.com/zelanolab/breathmetrics>) · [项目文件清单或核查记录](<ORIGINALS_LOCAL_ONLY.json>)

<!-- task-usability-current -->
**用途排查（2026-12-07）：工具箱示例：采集身份与用途证据不足。**

一个已解码的呼吸向量可作读取示例；人员、传感器、单位及数据许可未明确，不计独立人体实验数据集。

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

**部分符合／工具箱样例：已取得并完整读取1个作者发布MAT，1000Hz、660,001点，时间跨度660秒。没有足够信息把它认定为新增1名独立受试者或1条完整临床记录。**

[作者GitHub](https://github.com/zelanolab/breathmetrics) · [方法论文](https://doi.org/10.1093/chemse/bjy045)。Torben Noto、Guangyu Zhou及Northwestern Human Neuroscience Lab等维护的呼吸分析工具箱。作者README和demo将本样例指定为humanAirflow；这不是文件级传感器型号或人员身份证明。

| 项目 | 实际文件核查 |
|---|---|
| 原件 | sample_data.mat 811,734字节，另取README和demo用于核对；均与GitHub文件清单的Git blob SHA1一致，并保存SHA256 |
| MAT内容 | 仅resp向量与srate标量，两者均与独立MAT解析逐点一致；不是已存储的BreathMetrics特征对象 |
| 时间 | 文件srate=1000Hz，660,001点，首末样本跨度660秒、N/fs名义长度660.001秒；没有独立逐样本时钟 |
| 数值 | 全部有限，最长完全相同数值连续13点；原件没有ADC量程或故障标签，不能用数值极值断言削顶 |
| 真实/模拟边界 | demo前段读取这个既有MAT；模拟呼吸在另一段代码中生成。本次未执行作者脚本、滤波、特征提取或模拟，但不能仅凭变量名独立证明样例的完整采集来源 |
| 缺项 | 无传感器型号、物理单位、采集日期、人员ID、独立胸腹带、SpO2、人工呼吸周期或睡眠事件标签 |
| 去重 | 保存整文件及完整resp值哈希；无法据此排除与其他来源的裁剪/人员重叠，完整训练集去重未完成 |

可用于MAT读取和呼吸波形方法的样例核查。文件数、660秒和后续可生成的呼吸周期都不增加独立临床sample；严格准入、临床事件监督窗口、新模型推理均为0。GitHub许可为空，根目录没有许可文件，原件保留研究缓存，不将论文许可替代数据再分发许可。

```python
from dataset.scripts.breathmetrics_sample_reader import read_breathmetrics_sample
r = read_breathmetrics_sample('sample_data.mat')
# resp、sampling_hz、relative_seconds；physical_units和clinical_event_labels均为None。
```

[原件位置和身份](ORIGINALS_LOCAL_ONLY.json) · [完整数值审计](../../catalog/two_tier/round026/BREATHMETRICS_native_audit.json) · [GitHub原件清单](../../catalog/two_tier/round026/BREATHMETRICS_primary.json) · [读取器](../../scripts/breathmetrics_sample_reader.py) · [来源身份](metadata.json)
