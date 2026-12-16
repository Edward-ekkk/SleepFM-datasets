# 中国青年睡眠期间的代谢与呼吸参数

## 原件下载

| 版本 | 研究人数 | 发布方 | 本库原件 | 内容 |
|---|---|---|---|---|
| V2 | 20 | [下载 XLSX](<https://data.mendeley.com/public-files/datasets/fks5wd8cp4/files/3fc2bba8-c110-40a1-885a-1de0e785d1a5/file_downloaded>) | [V2](data/v2.xlsx) | 总体、男性、女性三张趋势表 |
| V1 | 12 | [下载 XLSX](<https://data.mendeley.com/public-files/datasets/fks5wd8cp4/files/802c7443-b6ca-479e-b68d-71919320b418/file_downloaded>) | [V1](data/v1.xlsx) | 一张总体趋势表 |

两版同属一个研究。作者说明每分钟采集一次，工作簿实际按每 10 分钟一个时间点发布。每张趋势表从 23:00 到次日 06:30，共 46 个时间点和 10 个数值列。时间点含首尾，跨度 450 分钟。两个版本的人数不能相加，也不能把分组均值还原成个人数据。

## 来源与引用

Yi Xu、Lijuan Wang、Mingming Zhai、Yinhui Zhu，2025，[Sleep respiratory parameters of Chinese young adults over time](https://doi.org/10.17632/fks5wd8cp4.1)，Mendeley Data V1。

以上作者及 Hao Xu，2025，[Metabolism-related respiratory parameters of Chinese young adults while sleeping](https://doi.org/10.17632/fks5wd8cp4.2)，Mendeley Data V2。

两份原表按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 原样保存，仅更改本库文件名。下载与引用时请标明作者、版本与出处。[V1 发布页](<https://data.mendeley.com/datasets/fks5wd8cp4/1>) · [V2 发布页](<https://data.mendeley.com/datasets/fks5wd8cp4/2>) · [完整 SHA-256 和时间核对](<../../catalog/two_tier/round117/parameters.json>)

## 读取方法

使用 Python 和 openpyxl，在此目录运行以下命令。[读取程序](<../../catalog/two_tier/round117/read_parameters.py>)会校验原件和四张趋势表，read_tables 以当晚 23:00 为零点，返回分组、列名和数值行。程序不插值，不生成监督窗口。

~~~sh
python ../../catalog/two_tier/round117/read_parameters.py data/v1.xlsx data/v2.xlsx
~~~

## 实验用途

**部分符合。** 可比较夜间通气量、呼吸率和血氧的群体趋势。没有个人整夜波形、胸腹带或人工暂停和低通气起止时间。 本次新增严格准入 0 夜。

[发布方说明](<https://data.mendeley.com/datasets/fks5wd8cp4/2>) · [核查证据与开放范围](<../../catalog/two_tier/round117/parameters.json>) · [本批汇总](../../catalog/two_tier/round117/README.md) · [返回来源目录](../README.md)
