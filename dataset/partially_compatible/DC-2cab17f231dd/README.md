# RespDB — 放疗胸壁运动，原数据库待取得

**部分符合／来源与说明已核：已取得官方README并校验MD5，尚未下载数据库或任何实际波形。作者公布的数量不计本库已取得sample。**

[汉堡大学官方仓库](https://doi.org/10.25592/uhhfdm.17691)，Wimmert、Madesta、Gauer、Werner；[研究论文](https://doi.org/10.1002/mp.17038)。Varian RPM红外相机跟踪胸壁标记块，发布单轴位移。应用为放疗前CT、CBCT和剂量递送，不是自然睡眠PSG；没有目标四通道或人工睡眠事件证据。

| 项目 | 目前证据范围 |
|---|---|
| 作者公布规模 | 2,510条信号、419人；按人员划分的训练/验证/测试表使用2,502条、416人，作者明确剔除8条损坏信号。未通过实际数据库复核这些数字 |
| 采样 | 官方说明CT为25Hz，CBCT/剂量递送为66Hz；原始时间轴、实际采样与损坏机制未核 |
| 文件 | open_access_rpm_signals_master.db，613,515,264字节；官方MD5已记清单，本地未取得，因此不能写成哈希通过 |
| 当前阻碍 | C盘可用空间不足以下载后仍保留至少1GiB；D盘也不足。停止大型传输，继续其他小型来源，并保留可恢复入口 |
| 许可 | 平台元数据CC BY 4.0；作者README又链接MIT。保留两项原证据，未把代码或文档许可自动扩大为整个数据库的唯一许可 |

下一步在存储条件满足后，先按固定首/中/末记录核表结构、人员分组和实际位移，特别检查作者排除的8条记录能否提供真实采集异常证据。当前原始记录、临床监督窗口、严格准入和新模型推理均为0。

[官方原说明](documentation/source_README.md) · [说明文件身份](SOURCE_DOCUMENTS.json) · [空间与范围证据](../../catalog/two_tier/round029/RESPDB_STORAGE_GATE.json) · [官方文件清单](../../catalog/two_tier/round029/RESPDB_file_bucket.json) · [来源身份](metadata.json)
