# 双气流论文、都柏林对时和荷兰参考去重

**新增两项临床采集说明和一项既有队列的分析附件，独立事件监督原始记录新增 0 夜。** 从 Europe PMC 的 180 篇开放论文命中中取最新 70 条，按 DOI、PMCID 或题名前缀发现 60 条未直接命中目录。下表前两项已回到论文核对；独立队列数、训练夜数均不能从检索命中数推算。[检索条件、入口及标识符](literature_search.json)

| 研究 | 采集条件及实际公开材料 |
|---|---|
| [上海中山医院](../../../partially_compatible/ZHONGSHAN_PM50B_PAIRED_PSG/README.md) | 475 人中 37 人所属组明确同时记录鼻压与热敏。46 人因设备或质量问题剔除，含鼻气流丢失超过一小时，具体人数未细分。另有 57 人因两设备时长差超过两小时被排除。已归档作者两张汇总表。|
| [西班牙赫罗纳](../../../partially_compatible/GIRONA_PRIMARY_CARE_DUAL_FLOW/README.md) | 264 人有院内视频 PSG，采集鼻压与口鼻热敏；家庭与医院监测平均相隔 101 天。个体数据须索取。|
| [都柏林既有队列的对时分析](../../../partially_compatible/UCDDB_OXIMETRY_CLOCK_S26237431/README.md) | 已归档作者分析代码的原始 ZIP，并独立读取 PhysioNet 的 25 份波形及 25 份技师事件表。|

### 都柏林血氧与人工参考的时间轴

按每条带最低血氧数值的技师事件，比较呼吸事件期间及其后 30 秒内的实测最低血氧。在 −300 至 +300 秒间以 15 秒递增，24/25 夜在 ±15 秒内误差最小，其中 16 夜在 0 秒。ucddb018 的 9 行评分中有 8 个事件可比。按原始时间对齐，中位绝对误差为 0.628 个血氧百分点；搜到的 −135 秒为 0.099，+15 秒为 0.110。逐次去掉一个事件，最佳偏移落在 −135 秒 2 次、0 秒 4 次、+45 和 +60 秒各 1 次。保留原时间轴，对依赖事件精确位置的分析标记该夜，建议同时给出去除此夜的结果。该数值反映血氧与评分中最低值的吻合程度，不能单独确定气流事件起点或证明设备时钟确实漂移。[逐夜结果](ucddb_clocks.json) · [作者方法](https://doi.org/10.3390/s26237431) · [PhysioNet 原始资料](https://physionet.org/content/ucddb/1.0.0/)

### 首批 64 夜与荷兰 20 份参考的重复风险

按冻结登记取 31 个西班牙 APSAA 夜、24 个意大利 OSASUD 夜和 9 个美国 MGH 夜，本次逐字节重现 62 个四通道输入，完成 1,240 对比较。转换字节尚有差异的 APSAA 记录为 20211107B、20220211B。它们保留在原候选表，本次板块没有覆盖这些夜。以下列出在某些时移无法取得两条共同导联连续 600 秒的配对。

| 查询来源 | 查询夜 | 荷兰文件 | 窗口内未决时移次数 | 分段最高相关 |
|---|---|---|---:|---:|
| APSAA | 20211005C | SN1_SleepStages | 1,538 | 0.02295 |
| OSASUD | patient_26 | SN1_SleepStages | 6,152 | 0.05130 |
| OSASUD | patient_26 | SN4_LimbMovements | 3,845 | 0.02263 |
| MGH | tr03-0086 | SN1_SleepStages | 3,076 | 0.02893 |
| MGH | tr03-0086 | SN4_LimbMovements | 4,614 | 0.03827 |

这 5 对共涉及 19,225 次窗口内时移，分段复核包含 75 次直接计算，最高相关系数 0.051304，候选阈值为 0.95。其余 59 个已核查询夜未出现此处所列的连续信号不足。此前整批报告 5 对、19,225 次时移，最高系数相同。以上实测比较中，荷兰 5 个专门做人工呼吸评分的夜均未出现此问题。公开参考其他来源、完整训练集检查和受试者独立性仍分别登记。1,108 夜为既有质量候选，正式准入仍是 0。[意大利](osasud_dutch.json) · [美国](mgh_dutch.json) · [西班牙](apsaa_dutch.json) · [历史总数](../round060/first_batch_fragmented_waveforms.actual.json) · [训练参考回执](../round058/README.md)

### 复算

在完整仓库的本目录中运行。需要 Python、NumPy、SciPy 和 requests。西班牙官方归档支持按文件分段下载；也可将已获的原始 ZIP 传给 `--apsaa-zip`。可选缓存保存每夜的区间特征并校验，用于中断后继续。结果文件给出每个保留和未决对照的范围。

```sh
python check_ucddb_clocks.py clocks.json
python recheck_first_batch.py italy.json --cohort OSASUD
python recheck_first_batch.py mgh.json --cohort PHYSIONET_2018
python check_reproducible_subset.py spain.json --cohort APSAA --feature-cache .features
```
