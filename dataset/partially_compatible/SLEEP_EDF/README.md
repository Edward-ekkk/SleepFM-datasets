# Sleep-EDF Expanded — 低采样率口鼻呼吸与人工分期

<!-- task-usability-current -->
**用途排查（2026-12-07）：其他模态/监护时序：辅助研究或读取诊断。**

按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：3 条 PSG/人工分期配对原件核验；呼吸 1 Hz，缺血氧/胸腹带/呼吸事件

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

**部分符合：3 个固定抽样 PSG 与人工分期配对已完整下载、核查；口鼻呼吸原始存储仅 1 Hz，缺完整四通道和人工呼吸事件。**

[PhysioNet 原始来源](https://physionet.org/content/sleep-edfx/1.0.0/) · Bob Kemp 等 · ODC-By-1.0，无需申请。全库发布 197 条记录，不是 197 人；本目录只持有下表 3 条 Sleep Cassette 记录及配套标注，不代表全库已验证。

| 记录 | 实际波形小时 | 呼吸存储频率 | 波形结束后的未知分期 |
|---|---:|---:|---:|
| SC4001E0 | 22.083 | 1 Hz | 6900 秒 |
| SC4401E0 | 21.917 | 1 Hz | 7500 秒 |
| SC4822G0 | 23.417 | 1 Hz | 2100 秒 |

作者研究包含家庭磁带记录及另一组医院实验，本次只核查家庭磁带部分。原始通道有 EEG、EOG、口鼻呼吸、下颏肌电包络、体温和事件标记；缺 SpO2 及独立胸腹两带。1 Hz 呼吸不具有 32 Hz 的原始信息，插值不能补回高频内容。

所有下载体均匹配官方 SHA256；经典 EDF 完整字节数、原生定标与独立 pyEDFlib 首/中/末对照通过。PSG 与 hypnogram 的头部起点相同，分期不重叠；作者未知分期可延伸至整日 24 小时，波形已经结束的部分保留原标注并在覆盖统计中明确截取交集，不能填造波形。R&K 分期 1–4、REM、清醒、运动或未知不是 apnea/hypopnea 真值。

本次未发现 3 个 PSG 的完整文件重复；原始通道哈希已保存。完整训练集、同人多夜和局部重叠去重未完成。表中是整段记录跨度，包括清醒，不是人工睡眠时长或可监督时长。

## 原件与读取

原始 EDF、hypnogram 和官方说明表位于 `data/`，通过 Git LFS 保存；[文件与校验值](PAYLOADS.json)。

```python
from dataset.scripts.sleep_edf_partial_reader import read_sleep_edf_partial
r = read_sleep_edf_partial(
    'dataset/partially_compatible/SLEEP_EDF/data/sleep-cassette/SC4001E0-PSG.edf',
    'dataset/partially_compatible/SLEEP_EDF/data/sleep-cassette/SC4001EC-Hypnogram.edf')
```

读取器保留实际 1 Hz 呼吸和完整分期原表；起点不一致、不同记录配对或缺原始呼吸导联会报错。当前用途是低采样率信号和分期方法研究；事件监督窗口、严格训练新增为 0，不能直接评估当前四通道 TimeBase 的 AHI ACC。

[逐记录核查](../../catalog/two_tier/round003/SLEEP_EDF_native_audit.json) · [读取器](../../scripts/sleep_edf_partial_reader.py) · [返回目录](../README.md)
