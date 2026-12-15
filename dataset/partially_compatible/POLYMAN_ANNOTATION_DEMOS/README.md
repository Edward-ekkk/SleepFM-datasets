# Polyman 睡眠报告的两份 EDF+ 标注示例

## 原件下载

[PolymanReport.zip](<https://zenodo.org/api/records/3903097/files/PolymanReport.zip/content>)

[发布页](<https://zenodo.org/records/3903097>) · [文件核验](<../../catalog/two_tier/round102/downloads.json>) · [读取程序](<../../catalog/two_tier/round102/check_materials.py>) · [统计结果](<../../catalog/two_tier/round102/checked.json>)

## 读取结果

作者发布的 CC BY 4.0 压缩包包含程序和两个示例。校验 ZIP 后仅读取示例和说明，未运行其中的程序。每个 EDF+ 都只有 EDF Annotations 一路，数据块时长为零，不能由此推算整夜时长。注释中的 Resp nasal 和 SaO2 说明评分所指的信号，不提供这些信号的样本。

| 示例 | 中枢暂停 | 阻塞暂停 | 混合暂停 | 低通气 | 血氧下降 |
|---|---:|---:|---:|---:|---:|
| 1 | 95 | 22 | 1 | 68 | 179 |
| 2 | 97 | 49 | 30 | 50 | 205 |

读取器按 EDF+ TAL 提取相对起点、时长和类别。两份文件内按这三个字段分别去重后仍为 186 和 226 条。第一份有 2 条短于 10 秒，保持原值。另列的 384 条血氧下降未当作暂停。未证实人工评分、成年人身份或与其他库的同夜关系。

## 实验范围

没有同时满足当前四通道和人工事件要求的可验证配对。有效监督时长和窗口数未成立，未进行训练集去重，未计入独立原始夜。

## 实验用途

**部分符合。** 两份纯标注 EDF+ 共有 412 条暂停或低通气区间。未找到对应波形，不能单独用于监督。 本次新增严格准入 0 夜。

[发布方说明](<https://zenodo.org/records/3903097>) · [核查证据与开放范围](<../../catalog/two_tier/round102/checked.json>) · [本批汇总](../../catalog/two_tier/round102/README.md) · [返回来源目录](../README.md)

[第 104 批复核](../../catalog/two_tier/round104/README.md) 已查到官方软件中另两对四通道和评分短例，起始时钟与受试者组合均不匹配。保留这 412 个事件的纯评分用途，未拼接波形。

## [第 106 批复核](../../catalog/two_tier/round106/README.md)

另一软件仓库的一个 EDF 与第二份报告示例逐字节相同。仅登记复用关系，未新增事件或原始记录。
