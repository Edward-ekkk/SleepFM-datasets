# Stillness 2025 — thoracic respiration and device quality

## 原件下载

[下载 Stillness2025.zip](<https://zenodo.org/api/records/21964815/files/Stillness2025.zip/content>)

作者原包含长时呼吸测量及设备汇总表，项目核查了 10 人的记录。实验没有整夜睡眠呼吸事件评分。

[发布方说明](<https://doi.org/10.5281/zenodo.21964815>)

<!-- task-usability-current -->
**用途排查（2026-12-07）：其他模态/监护时序：辅助研究或读取诊断。**

按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：10人实测呼吸及设备质量表已核，5人见边界值，P06时钟倒退93/62ms；无四路与临床事件

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

**部分符合：实际取得10人的10段呼吸原件及10张对应设备摘要表。每段约2.5小时，不是睡眠夜；其余6人的原件下载遇到超时，重试一次后暂挂。**

[作者Zenodo v1.0.4](https://doi.org/10.5281/zenodo.21964815) · [数据族概念DOI](https://doi.org/10.5281/zenodo.21840411) · [许可和引用](NOTICE.md)。Alexander Refsum Jensenius等、奥斯陆大学fourMs/RITMO，记录2025-10-09公共图书馆站立/步行表演。27人参加，16人佩戴Equivital EQ02；27不是有信号的人数，16也不是本库已下载人数。不同Zenodo版本不重复计数。

先固定核查P01/P08/P16，再按原包目录扩展。取得原始呼吸CSV、15秒设备摘要、必要字典和来源文件。每个完整成员CRC与作者逐文件SHA256均通过，独立说明附件MD5通过；父ZIP未完整下载，未验证父包MD5。最终扩展后的元数据复查未完成，不能套用最初三人试读的复查结果。没有下载ECG或加速度原件，也没有完成这些模态的数值或配对验证。

| 核查项目 | 实际结果 |
|---|---|
| 原始信号 | 单路胸部呼吸，10bit任意设备单位0–1023；不是气流或SpO2 |
| 时间 | 每段230426点、首末跨度9000.976–9000.977秒；UTC明确，名义25.6Hz，保存每个原始时间戳 |
| 数值检查 | 全部10段逐点与另一种CSV解析路径相同；无超出10bit范围的值。没有滤波、插值或重排 |
| 边界值 | 5人出现0或1023，P06最长0值连续78点，名义约3.047秒；这些是触及量程边界的实测值，不能解释成临床呼吸暂停 |
| 时钟问题 | P06在样本1301后倒退93ms、3809后倒退62ms，实际原始行再次复核；其余9段时间递增 |
| 设备摘要 | 保留BELT OFF、LEAD OFF、HRC、MOTION和姿态；心率置信度不是呼吸质量金标准，不把15秒表值自动扩展成逐点有效标签 |
| 条件标签 | 作者站立/行走分段从运动信号计算，是近似派生结果，非人工时间标注；未当成临床事件或经过独立验证的动作真值 |
| 去重 | 10段全值哈希无精确重复；未完成跨库裁剪/平移、人员或完整训练集去重 |

作者README写最大时钟倒退小于1ms，与本轮P06实存的93/62ms不一致，以原始行和审计为准。原始顺序保留；P06在需要单调时钟的处理中为HOLD，不能静默排序后声称没有问题。

可用于真实活动条件、触顶/触底及时间异常研究。缺完整四路及人工睡眠呼吸事件，严格训练夜、事件监督窗口和新TimeBase推理均为0。

```python
from dataset.scripts.stillness_native_reader import read_stillness_respiration, read_stillness_summary
r = read_stillness_respiration('respiration.csv')
q = read_stillness_summary('summary.csv')
# 保留UTC纳秒时间、原始值和nonmonotonic_clock_requires_review；不自动修复异常。
```

[原件清单](PAYLOADS.json) · [逐人审计](../../catalog/two_tier/round018/STILLNESS2025_native_audit.json) · [固定三人试读](../../catalog/two_tier/round018/STILLNESS2025_fixed_pilot_audit.json) · [读取器](../../scripts/stillness_native_reader.py) · [来源身份](metadata.json)
