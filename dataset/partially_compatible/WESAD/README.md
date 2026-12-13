# WESAD — original RespiBAN respiration and E4 pilot

## 原件下载

[下载 WESAD 作者数据包](<https://uni-siegen.sciebo.de/s/HGdUkoNlW1Ub0Gx/download>)

胸带及腕带采集的实验室压力数据，共发布 15 人。原包保留在作者机构服务器。

[发布方说明](<https://ubi29.informatik.uni-siegen.de/usi/data_wesad.html>)

<!-- task-usability-current -->
**用途排查（2026-12-07）：其他模态/监护时序：辅助研究或读取诊断。**

按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：固定3人胸带原始呼吸及E4已核，约4.95小时胸带；跨设备同步未核，无四路/临床事件，原件再分发暂挂

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

**部分符合：实际取得固定S2、S9、S17三人的原始胸带文本和对应E4 ZIP，胸带呼吸约4.95小时。没有把作者全库15人或多路文件数计入下载人数。**

[作者机构页面](https://ubi29.informatik.uni-siegen.de/usi/data_wesad.html) · [UCI来源索引](https://doi.org/10.24432/C57K5T)。Philip Schmidt、Attila Reiss等的实验室压力/情绪研究。原始说明说招募17人，其中S1/S12因传感器故障未发布；本次不能恢复或计入这两人的原件。

旧下载入口没有按范围返回数据，官方公开DAV入口可用。原包2.25GB，本次只按固定数字ID首、中、尾选3人完整原始成员，取得3个RespiBAN文本、3个E4 ZIP和7个配套说明/问卷文件。全部成员CRC通过，下载中ETag保持一致，保存SHA256；父ZIP未完整下载，因此未核整包哈希。

| 核查项目 | 结果 |
|---|---|
| 胸带 | 依据每个原始头部映射RESPIRATION，不固定把未知列当气流；700Hz、16bit ADC，保留数字原值及作者相对呼吸百分比换算 |
| 时长 | S2 6345.81秒、S9 5356.80秒、S17 6124.45秒；都是样本数/名义采样率，不是独立实测每点时间戳 |
| 完整读取 | 三段全部原始行与另一种文本解析逐点一致；序号从0开始且逐点+1；ADC未越界，也无0/65535端点值。这不证明没有运动伪迹或硬件采样抖动 |
| 腕带 | 原始BVP64Hz、ACC32Hz、EDA4Hz、TEMP4Hz，所有取得值有限，嵌套ZIP各成员CRC通过；BVP不是SpO2 |
| 时钟 | 胸带只有未注明时区的起始日期/时间和序号，E4有Unix起点；作者要求用双击动作人工同步，本轮尚未验证胸带/腕带对齐 |
| 标签 | 仅基线、压力、愉悦、冥想和问卷，不是睡眠分期或apnea/hypopnea；协议时刻按分钟.秒读取，例如50.3按两位秒位还原为50分30秒，不能按50.3分钟换算 |
| 质量备注 | S2/S17原始说明指出温度探头未全程贴好，仅标记温度问题，不据此声称呼吸也掉线 |
| 去重 | 三段完整呼吸值哈希无精确重复；所有配对模态归属于同一个人的同一次实验。跨库裁剪/人员与完整训练集去重未完成 |

协议起止均落在胸带记录内，依作者定义对应胸带起点，但没有用作者同步pickle中的逐点标签做独立复核。未下载或执行pickle。其他7路胸带波形随文本完整保留，本轮尚未完成其数值核查；读取部分呼吸不能宣称全部传感器适配完成。

可用于不同设备、活动条件和原始/名义时钟研究，缺完整气流、SpO2及独立胸腹四路与人工临床事件。严格训练夜、临床监督窗口、新模型推理均为0。

作者允许科学非商业使用并要求引用，未明确原始数据再分发许可；原件留在研究缓存，此目录公开清单、读取器与审计。

```python
from dataset.scripts.wesad_native_reader import read_wesad_respiration, read_wesad_e4, read_wesad_protocol
r = read_wesad_respiration('S2_respiban.txt')
w = read_wesad_e4('S2_E4_Data.zip')
p = read_wesad_protocol('S2_quest.csv')
# 胸带与腕带各自原生时钟保留，不自动同步；任务标签不转成临床事件。
```

[本地原件清单](ORIGINALS_LOCAL_ONLY.json) · [逐人审计](../../catalog/two_tier/round019/WESAD_native_audit.json) · [读取器](../../scripts/wesad_native_reader.py) · [来源身份](metadata.json)
