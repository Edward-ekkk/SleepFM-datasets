# 第九批：热敏原件与处理后片段分别归档

| 来源 | 本轮取得及核查 | 主要缺项 |
|---|---|---|
| [MARSH](../../../partially_compatible/DC-f010c851ca7e/README.md) | 全部 29 条四模态原生记录，233 文件 | 缺 SpO2/双带和人工睡眠事件；20 条 ECG 峰越界、4 个呼吸峰表不递增、热敏标注时基有差异 |
| [Bistable respiration](../../../partially_compatible/GH_1112971838/README.md) | 20 人处理后热敏 MAT，456 试验视图、6925 按键视图，4 文件 | 不是原始连续波形；派生相位/行为标签不是临床事件，视图不可重复累计 sample |

两者均是原目录已有来源的实际数据恢复；不是两个新发现队列。全量数组均读通，异常、NaN、原始 ID 和不同时间语义保留。233+4 个允许发布的文件进入各自部分符合/data 目录，均有 README 和读取代码。

没有新增严格训练夜、旧 1475 池修复或 TimeBase 实验。完整训练集去重仍未完成。第八批的公开原件回读通过；本批上传后的公开回读单独记录。

[本批统计](SUMMARY.json) · [MARSH 审计](MARSH_native_audit.json) · [处理后热敏审计](RESP_PERCEPT_native_audit.json)。下一批继续 RSA 工具箱的人体原生鼻部信号、SONATA 不同设备采集及论文原始发布检查。
