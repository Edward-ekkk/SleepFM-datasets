# Millimeter-wave vital sensing with reference — 全部24人48条件

## [第 115 批核对](../../catalog/two_tier/round115/README.md)

按文件名检索命中 [CORA 原站](https://doi.org/10.34810/DATA2962) 的 48 个带有 Apnea 字样的附件。原站清单共 98 个文件，与之前核对的 24 人静息和主动屏息研究为同一 DOI。保留雷达与参考传感器的实验用途。主动屏息不计作睡眠呼吸事件，未重新下载或重复计数。 本批未新增严格准入记录。

## 原件下载

[静息／屏息原件示例：VS01_Apnea.mat](<https://dataverse.csuc.cat/api/access/datafile/403514>)

24 人、48 个静息或屏息条件下的毫米波雷达与监护仪参考导出；有呼吸和脉搏信号，缺整夜 PSG 四通道和人工呼吸事件。

[同次监护仪参考 MAT](<https://dataverse.csuc.cat/api/access/datafile/403463>) · [发布方说明](<https://dataverse.csuc.cat/dataset.xhtml?persistentId=doi:10.34810/DATA2962>) · [项目文件清单或核查记录](<PAYLOADS.json>)

<!-- task-usability-current -->
**用途排查（2026-12-07）：其他模态/监护时序：辅助研究或读取诊断。**

按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：24人48条件全量原件已核，新增42条件、复用6；ECG周期空点保留，无目标四通道和人工睡眠事件

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

**部分符合：完整24名健康人的静息、主动屏息共48个配对条件片段已下载。第13轮已有3人/6条件，本轮复用原件并新增21人/42条件；不是新增48个，也不计整夜PSG。**

[CORA官方数据](https://doi.org/10.34810/DATA2962)，版本1.3、CC0；Ruochen Wu、Laura Miró、Albert Aguasca等，UPC / Hospital Germans Trias i Pujol。[2026年论文](https://doi.org/10.1038/s41597-026-07016-6)、IEEE DOI 10.21227/wq68-sv85和[作者GitHub](https://github.com/Rc-W024/VS_DATASET)指向同一健康队列。另一个临床队列尚未发布，未混入此数据。

| 项目 | 完整核查结果 |
|---|---|
| 原件 | 全96个MAT，共32,404,660字节，均核官方MD5及本地SHA256；其中12个复用旧件、84个新取得。保留此前README及原参数工作簿，目录合计98文件 |
| 数值读取 | 48×6共288个完整波形数组经独立MAT数值解码逐点一致；参考采样标量及HR/RR/血压数值也独立核对。嵌套Radar结构和MeasurementInfo仍由SciPy读取，不宣称独立解析所有MAT结构 |
| 雷达 | 每条件40,000点、333.333Hz、120秒；实际存储t_frame从0.003至120秒。VitalSig为处理后的胸壁位移mm，不是原始雷达ADC |
| 参考信号 | Mindray三导联ECG 500Hz、阻抗呼吸256Hz、pleth 60Hz；参考时间按作者代码用1/fs至N/fs名义轴，无逐样本原时戳 |
| 呼吸长度 | 47条件为120秒；VS24_Resting为30,600点、119.53125秒，未补齐。呼吸总N/fs支持时间5,759.53125秒，不代表监督或质量合格时长 |
| ECG空值 | 47条件有NaN，三导联缺失位置完全相同，均每隔501个样本出现1个空点，每次2ms。每导联合计5,629个空点；原值保留，不插补 |
| 缺失原因边界 | 周期空点可能与导出/时钟处理有关，但缺少原始监护数据包和转换证据，原因未确定。雷达、呼吸和pleth无NaN，不能把ECG规律当呼吸传感器掉线 |
| 单位与监护值 | 原说明ECG为mV、pleth为%；幅值标定未核且pleth存在负值，因此不能当SpO2。BPM是平均血压，HR才是心率；监护数值没有独立时间轴 |
| 去重 | 健康队列多入口合并；完整六路组合及同通道全值哈希无精确重复。静息和屏息各为独立条件片段，同人需同组划分；未完成裁剪/时移匹配、跨库或完整训练集去重 |
| 标签 | Apnea只是主动屏息条件名，无人工事件起止和睡眠分期；不能把整段设成临床阳性 |

可以用于雷达与阻抗参考的采集条件研究；缺少实测气流、独立胸腹带和连续SpO2，不能直接输入当前四通道TimeBase。跨设备对齐没有独立认证，也不强制补齐或缩放信号。临床监督窗口不适用，严格准入、旧1475条修复和新模型推理均为0。

```python
from dataset.scripts.mmw_reference_native_reader import read_mmw_reference_pair
r = read_mmw_reference_pair('data/VS12/VS12_Resting.mat',
                            'data/VS12/VS12_Resting_Mindray.mat')
# 每一路保留自身时轴、长度、NaN和幅值；pleth_is_not_SpO2为True。
```

原件内容未改，按官方CC0发布，保留作者说明与论文归属。[原件清单](PAYLOADS.json) · [全量审计](../../catalog/two_tier/round030/MMW_full_native_audit.json) · [周期ECG空点](../../catalog/two_tier/round030/MMW_periodic_ECG_missingness.json) · [旧试读](../../catalog/two_tier/round013/MMW_REFERENCE_native_audit.json) · [来源去重](../../catalog/two_tier/round029/VITALSENSE_SOURCE_IDENTITY.json) · [读取器](../../scripts/mmw_reference_native_reader.py) · [来源身份](metadata.json)

[公开原件回读](../../catalog/two_tier/round030/PUBLIC_BODY_READBACK.json)：固定提交e8b40b48的三份新增完整MAT匿名下载后SHA256一致，范围为三份，不宣称全96份重读。
