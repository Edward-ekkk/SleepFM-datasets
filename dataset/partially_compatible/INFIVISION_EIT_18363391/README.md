# Infivision ET1000 — 健康呼吸EIT示例

## 原件下载

[含屏息段的 EIT 原始测量 Healthy_Lung_Breate_Hold.mes](<https://zenodo.org/records/18363391/files/Healthy_Lung_Breate_Hold.mes?download=1>)

两份原始 MES 各含 6,000 帧电阻抗测量，可测试成像设备读取；缺四路 PSG、临床呼吸事件和独立人数证明。

[作者目录另列的正常呼吸 MES](<https://zenodo.org/records/18363391/files/Healthy_Lung.mes?download=1>) · [发布方原始记录（可能需要浏览器打开）](<https://zenodo.org/records/18363391>) · [项目文件清单或核查记录](<PAYLOADS.json>)

<!-- task-usability-current -->
**用途排查（2026-12-07）：其他模态/监护时序：辅助研究或读取诊断。**

按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：两份EIT原件全浮点解码通过；缺四路PSG与人工睡眠事件，人数及物理标度未核

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

**部分符合：两份完整原件可读取，用于设备数据格式和呼吸操纵研究；不能直接用于当前四通道TimeBase，也不能计成两名受试者或两夜PSG。**

[官方发布](https://zenodo.org/records/18363391)，L. Chen、A. Adler等；Infivision Medical Imaging Technology Co. 采集。健康受试者仰卧、佩戴电极带，在ET1000设备上进行平静呼吸、呼气后及吸气后屏息。来源明确记载本人同意公开。平台许可为CC BY 4.0；描述中“Creative Commons Artistic License”措辞不规范，保留该差异，按平台CC BY 4.0署名发布原件。附带EIDORS读取代码为GPL v2或v3，仅作本地格式参照，未执行或按数据许可重新发布。

| 核查项 | 结果 |
|---|---|
| 已下载原件 | Healthy_Lung.mes、Healthy_Lung_Breate_Hold.mes，各6,144,000字节；官方MD5和SHA256均通过 |
| 原生结构 | 各6000帧，每帧256个小端float32；208个测量电压字段、16个注入电流字段、16个注入电压字段、16个保留字段 |
| 独立读取 | 全部3,072,000个浮点值经NumPy与独立struct解码逐值一致；不是抽看几个值 |
| 时间轴 | 来源20帧/秒，对应各300秒名义N/fs；文件没有逐帧时间戳，读取器保留0.05–300秒名义轴，不宣称实测时钟核准 |
| 单位 | 来源激励为0.7mA，电流字段恒约8.22624e-7；两者物理标度未确认，不据此推算阻抗单位 |
| 信号质量 | 测量字段全部有限且非零；注入电压及保留字段全零属于文件布局，不能算传感器掉线 |
| 标签 | 屏息是实验操纵，无人工睡眠事件起止、分期或AHI；演示代码的绘图区间不是事件标签 |
| 去重 | 两个文件SHA不同，完整测量帧及完整单测量通道向量跨文件无精确相同项；不能证明人员独立，未完成跨库或完整训练集去重 |

这里的208个电压字段不是208个PSG通道。当前模型需要的气流、胸带、腹带、SpO2及人工呼吸事件并不齐全。监督窗口不适用；严格准入、旧1475条修复、新模型推理均为0。

```python
from dataset.scripts.infivision_mes_reader import read_mes
r = read_mes('data/Healthy_Lung.mes')
voltage = r['measured_voltage_fields']  # 原始6000×208，不做滤波或重采样
```

[原件清单](PAYLOADS.json) · [完整审计](../../catalog/two_tier/round031/INFIVISION_native_audit.json) · [来源元数据](../../catalog/two_tier/round031/ZENODO_18363391_primary.json) · [读取器](../../scripts/infivision_mes_reader.py) · [来源身份](metadata.json)
