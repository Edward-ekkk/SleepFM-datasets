# CASE — original physiological recordings and continuous emotion ratings

## 原件下载

[CASE_full.zip 作者原始研究包](<https://ndownloader.figshare.com/files/16260497>)

公开多导生理信号及情绪摇杆评分。已对 3 人的八路生理实测核查，摇杆时间不均匀。未提供 SpO₂ 或睡眠呼吸事件。

[Figshare 作者发布元数据](<https://api.figshare.com/v2/collections/4260668/articles>) · [发布方原始记录（可能需要浏览器打开）](<https://doi.org/10.6084/m9.figshare.c.4260668.v1>) · [项目文件清单或核查记录](<PAYLOADS.json>)

<!-- task-usability-current -->
**用途排查（2026-12-07）：其他模态/监护时序：辅助研究或读取诊断。**

按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：固定3人原始八路生理与摇杆评分全点核对；评分时钟不均匀，无SpO2/四路和临床事件

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

**部分符合：固定sub1、sub15、sub30三人，取得3段完整原始生理记录、3个配套摇杆评分文件和5个说明文件。约2.043小时生理数据，不是睡眠夜或呼吸事件监督样本。**

[官方集合](https://doi.org/10.6084/m9.figshare.c.4260668.v1) · [完整原包](https://doi.org/10.6084/m9.figshare.8869157.v1) · [论文](https://doi.org/10.1038/s41597-019-0209-0) · [CC0和引用](NOTICE.md)。Sharma、Castellini等收集30人观看视频时的生理信号和连续情绪评分；本次只计算实际取得的3人。完整包、两人示例包及插值版本属于同一队列。

| 核查项 | 实测结果与使用限制 |
|---|---|
| 生理输入 | ECG、BVP、GSR、呼吸、皮温和三路EMG，共8路。原始列全部为电压；BVP不是SpO2，呼吸不是独立的气流、胸带和腹带三路 |
| 生理时间 | 原始LabVIEW秒钟保留；每人约2451.6秒、1000Hz。全部时差约1ms，无逆序或超过1.5ms的间隙；这不构成运动伪迹不存在的证明 |
| 标注时间 | 摇杆名义20Hz，实测并非均匀网格。三人各有22/32/35个间隔超过75ms，最大分别212/304/199ms；sub15、sub30的首个评分早于DAQ起点，分别约1ms和2ms，不自动裁剪或平移 |
| 标注含义 | 两轴为情绪效价和唤醒度，原始整数范围−26225至26225；全部值在范围内，不是apnea/hypopnea或睡眠分期 |
| 数值校验 | 三人的8路生理与两路评分全部有限；两种独立文本解析全点一致。所有取得成员CRC通过，下载前后官方原包文件ID、大小、MD5元数据一致；未下载4.55GB完整ZIP，不能宣称整包MD5已验证 |
| 去重 | 三人同种信号整段值哈希无精确重复。配对文件和处理版本不另计人；尚未完成跨库裁剪/人员及完整训练集去重 |

用于原始呼吸采集、情绪条件及不等间隔人工评分的处理研究。不能直接用于当前四通道TimeBase或整夜AHI评估；本次严格准入、临床监督窗口和模型推理均为0。

```python
from dataset.scripts.case_native_reader import read_case_physiology, read_case_joystick
r = read_case_physiology('sub1_DAQ.txt')
j = read_case_joystick('sub1_joystick.txt')
# 两套原始秒钟保留；读取器不做插值、滤波或标签扩展。
```

[公开原件清单](PAYLOADS.json) · [逐人完整审计](../../catalog/two_tier/round020/CASE_native_audit.json) · [下载校验](../../catalog/two_tier/round020/CASE_download_manifest.json) · [读取器](../../scripts/case_native_reader.py) · [来源身份](metadata.json)
