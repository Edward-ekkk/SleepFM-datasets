# 第十批：人体鼻部原件与多设备处理数据

| 来源 | 实际取得与核查 | 可用范围和限制 |
|---|---|---|
| [RSA toolbox](../../../partially_compatible/DC-f6e10cc88fb3/README.md) | 15 人各 5 分钟的鼻部呼吸/ECG 原生摘段；动物示例单列 | 无睡眠事件、SpO2/双带；名义轴不等于实际逐点时钟 |
| [SONATA](../../../partially_compatible/DC-6de02f22ce1c/README.md) | 3 个固定人/曲目，33 配对设备 CSV + 参与者表 | 作者统一重采样和处理；5 个 PPG 有 NaN，保留但不认定真实硬件故障 |
| [NeuralBreathing](../../../partially_compatible/NEURAL_BREATHING/README.md) | 公开结果包和作者访问说明已核，没有下载原始波形 | 原始数据要求联系作者和共享协议，结果包不算 PSG |

新增严格训练夜、旧 1475 池修复和模型实验均为 0；原生短片段、动物、处理后视图和元数据线索分别统计。每源独立 README、清单和适用读取代码已更新。第九批公开热敏实际文件回读通过。

[本批统计](SUMMARY.json) · [人体逐条审计](RSA_TOOLBOX_native_audit.json) · [多设备逐条审计](SONATA_native_audit.json)。此批完成后继续 Fantasia 原生长呼吸片段和论文附件来源核查。
