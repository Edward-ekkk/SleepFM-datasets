# 从采集条件解释模型结果

同一名字的气流通道可以代表不同的物理测量。比较时逐夜登记传感器、原始文件存储频率、人工评分依据及缺失时段。表内频率单位为 Hz。模型最终使用统一的 32 Hz 输入。

| 队列及在本项目中的作用 | 气流与伴随通道 | 人工参考及解释 |
| --- | --- | --- |
| 西班牙 APSAA，同夜配对 | Jaén 的夜间 Embletta Gold 呼吸多导监测。已核验鼻压 50、口鼻热敏 10、血氧 3、胸腹带各 50。 | 作者标注暂停和低通气时参考鼻压。没有 EEG 睡眠分期，采用整段检测时间的事件窗口。原始采样率及气流测量方式同时不同。[作者论文](https://doi.org/10.1186/s13636-025-00410-9) · [原始发布](https://zenodo.org/records/14096541) |
| 希腊 PSG-Audio，同夜配对 | 雅典睡眠实验室。冻结名单 270 夜、1,461 个 EDF 分段均同时有压力气流与热敏气流。原始气流及胸腹带为 100，血氧为 1。 | 技师初判，医生终审，可同时观察 PSG 导联。原始 RML 提供一份临床事件参考；设备标记、机器事件及后处理的 clean 文件另行辨别。[作者论文](https://doi.org/10.1038/s41597-021-00977-w) · [评分导出核查](reference_methods/README.md) |
| 印度 iSLEEPS，同夜配对 | 班加罗尔 NIMHANS 的卒中患者。既有五夜试点的原始 EDF 存储鼻压 256、热敏 32、血氧 4、胸腹带各 32。 | 技师可同时观察各导联。每夜一份呼吸事件表，时间起点取各夜 EDF 和工作簿的实际偏移。不同气流的对照共用这一份标签。[作者论文](https://doi.org/10.1038/s41597-026-06747-w) · [原始 EDF 核验](isleeps/source_validation.json) |
| 荷兰 PSG-IPA，多专家参考 | Haaglanden Medisch Centrum 的 SOMNOscreen plus。鼻压 256、血氧 4、胸腹带各 32；呼吸任务采用 5 个不同夜。 | 12 位同中心技师在共同分期及开关灯时间下独立重评。同一组冻结预测可对照多种人工判断。个人夜与评分者分别计数。[原始发布](https://physionet.org/content/psg-ipa/1.0.0/) · [源内实验](ipa/README.md) |
| 意大利 OSASUD，真实血氧缺口 | 卒中单元中使用 Embletta MPR 的三级呼吸多导，同时记录鼻气流、胸腹努力及血氧。分别保留呼吸多导与床旁监护仪的信号来源。 | 发布的血氧缺口能定位至原始人工阳性窗。数据本身无法判定某次缺口的物理成因。[原始研究](https://pmc.ncbi.nlm.nih.gov/articles/PMC9018698/) · [30 夜血氧核验](../mentor_20261206/oxygen/osasud_oxygen_30.json) |
| 都柏林 UCDDB，单路热敏外部验证 | Jaeger-Toennies 临床 PSG，口鼻热敏、指夹血氧、胸腹努力四路存储率均为 8。 | 单一技师记录原生暂停及低通气时间。25 夜均进入评价，未获得同夜鼻压对照。[核验与逐夜结果](ucddb/README.md) |
| SHHS，冻结 H64 的拟合参考 | 家庭 PSG。SHHS1 采用 Compumedics P-Series，呼吸信号 10，血氧 1。热敏探头及接线在采集中曾变化。SHHS2 的技术说明明确该访视未采集鼻压。 | 模型拟合名单中实际包含 SHHS1 的 4,260 夜和 SHHS2 的 1,913 夜。它们构成外部试验的训练重叠检查基准。[SHHS1 设备说明](https://sleepdata.org/datasets/shhs/pages/08-equipment-shhs1.md) · [SHHS2 设备说明](https://sleepdata.org/datasets/shhs/pages/09-equipment-shhs2.md) |
| MESA、MrOS，比较参考 | MESA 标准设置为鼻压与热敏各 32，早期热敏可靠性问题导致更换传感器。MrOS 两次访视的标准鼻压均为 64，热敏分别为 16 与 32，胸带和腹带的存储频率也随访视变化。 | 设备表列的是各项目的标准设置，单夜仍要检查 EDF 头与实际波形。这些既有参考队列单列，未作为本轮新获公开夜计数。[MESA 设备](https://sleepdata.org/datasets/mesa/pages/equipment) · [MESA 采集变更](https://sleepdata.org/datasets/mesa/pages/polysomnography-introduction.md) · [MrOS 访视一](https://github.com/nsrr/mros-documentation/blob/master/pages/equipment-mros1.md) · [MrOS 访视二](https://sleepdata.org/datasets/mros/pages/equipment-mros2.md) |

公开发布、具备四路原件、能生成输入、拥有可用人工标签、与训练集未发现波形重叠及正式训练准入，各有独立证据。评价已知阳性中心时，同时报告有多少能获得预测、在能预测的时段又检出了多少。
