# prefSLEEP-8 成人额带双通道脑电与伪迹标记

## 原件下载

[下载发布包 · 186.53 MB](<https://zenodo.org/api/records/22975566/files/prefSLEEP-8_v1_3.zip/content>) · [记录目录](<https://zenodo.org/records/22975566>)

作者将数据按 CC BY 4.0 发布，相关软件及权重另有 MIT 许可。核对整个 ZIP 的 MD5 和 SHA-256。仅静态读取 EDF 和阶段表，不运行下载的代码或权重。

## 采集和标注

8 名成人各一夜 ZMax 额带 EEG。两路均为 256 Hz，有 4 个文件右侧通道排在前面，读取程序按标签恢复为先左后右。8 份 EDF 哈希各异，合计 234,955 秒。

两位评分者和合并表均有 7,829 个 30 秒分期，逐段编号从 1 递增。两名评分者的原始分期编码有 5,884 次相同。合并表标出的 1,399 段包含觉醒、数据异常、汗液干扰等多种情形，不能当作设备故障。EDF 比完整分期合计多 85 秒，每份剩余 0–20 秒，未向后补标。

没有计算 TimeBase 呼吸监督窗口或完整训练集去重。[读取代码](<../../catalog/two_tier/round097/pref_sleep.py>) · [逐文件统计](<../../catalog/two_tier/round097/pref_sleep.json>)

## 实验用途

**部分符合。** 有双人分期和合并的觉醒或伪迹标志，没有独立呼吸波形和逐次呼吸事件。 本次新增严格准入 0 夜。

[发布方说明](<https://doi.org/10.5281/zenodo.22975566>) · [核查证据与开放范围](<../../catalog/two_tier/round097/receipts.json>) · [本批汇总](../../catalog/two_tier/round097/README.md) · [返回来源目录](../README.md)
