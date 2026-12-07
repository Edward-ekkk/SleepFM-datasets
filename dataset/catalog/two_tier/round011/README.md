# 第 11 次获取与核查检查点

继续按两个目录收集；检查点完成后已转入第 12 次任务，不以轮次作为停止条件。

| 来源 | 本次实际结果 | 分类与用途限制 |
|---|---|---|
| [Fantasia](../../../partially_compatible/github_1358907762/README.md) | 固定 3 条约两小时静息记录、9 个原件，完整校验和及独立 WFDB 解码通过 | 部分符合；RESP/ECG 和心搏标签，缺四路及人工呼吸事件 |
| [RRest-MIMIC](../../../partially_compatible/RREST_MIMIC_SQI/README.md) | 100 条一小时 ICU 摘录全部核查；95 条有人工呼吸标注、518 个 32 秒区间，独立重建一致 | 部分符合；MIMIC-III 衍生来源，逐次呼吸不是 apnea，7 条血氧完全缺失 |
| [VitaStress](../../../partially_compatible/VITASTRESS/README.md) | 3 人、15 个原始 CSV 及作者说明；确认时轴缺口、原任务标签和设备输出 | 部分符合；无气流及胸腹双带；保留非商业许可和缺失值 |
| [WWBS](../../../partially_compatible/DC-acb04cc12c51/README.md) | 纠正此前非数据命中判断，确认公开智能背心来源 | 元数据已核，1.09 GB 原包尚未下载，容量允许后继续 |
| [热成像论文](../../../partially_compatible/VISIBLE_THERMAL_APNEA_STUDY/README.md) | 核对采集协议和公开发布线索 | 自主屏气实验；尚无已定位的公开原始发布，保留说明 |

本次放入来源目录的原件和作者说明共 32 个文件；这是文件数，不是 32 个睡眠夜。新增严格训练夜、旧 1475 条修复数及新 TimeBase 推理均为 0。上述部分数据未完成完整训练集去重。

存储方面：对一个 1.12 GB 的 Git LFS 缓存副本与下载原件分别验证完整 SHA256 后，以同内容硬链接保留两个路径，释放重复占用；未删除原始数据或更改公开字节。[记录](STORAGE_DEDUP_RECEIPT.json)。

[机器统计](SUMMARY.json) · [本次完成状态](WORKLIST.json) · [接续工作](../round012/WORKLIST.json) · [持续总清单](../WORKLIST.md)
