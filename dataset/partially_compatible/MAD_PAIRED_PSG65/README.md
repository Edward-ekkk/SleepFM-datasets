# 下颌前移器治疗前后配对 AHI

**部分符合。** 65 名成人的治疗前后 AHI 均可读取，公开附件仅有研究指标和字段说明。

2026 年 12 月 10 日，Jairo Roa-Mora 等六位作者在 Mendeley Data 公开了 V1。原表共有 65 个匿名编号，每人一行，年龄为 26–88 岁。可配对读取全部 65 人的基线 AHI（`IAHBASAL`）及使用下颌前移器后的 AHI（`IAHDAM`）。按 5、15、30 次/小时划分，基线四档依次为 0、17、31、17 人，治疗后为 15、33、11、6 人。这是两种治疗条件下的临床报告值，不能据此计算冻结模型的 ACC。[作者发布](https://data.mendeley.com/datasets/h9fpkk2dgf/1)

免申请可下载的附件只有这一个工作簿。BD 表 27 个字段，另有一张西班牙语字段字典。文件缺少整夜波形、传感器类型、睡眠时轴和逐次暂停／低通气的起止时间。可用于检查 AHI 分层和成对汇总方法。一个人两次测量保留同一编号；新增独立事件监督记录 0 条。

[作者原文件](data/BD%20Efectividad_DAM_0.xlsx) · [公开原件校验和完整作者名单](original.json) · [读取代码](read_pairs.py) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

```sh
python read_pairs.py "data/BD Efectividad_DAM_0.xlsx"
```
