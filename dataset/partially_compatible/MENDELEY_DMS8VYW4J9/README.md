# MMSAC 睡眠呼吸与代谢特征表

## 原件与版本

[Mendeley Data 发布页](<https://data.mendeley.com/datasets/dms8vyw4j9/1>) · [MMSAC_Dataset.csv](<https://data.mendeley.com/public-files/datasets/dms8vyw4j9/files/ba4bb0f3-8aea-4cfb-8d4f-9786ded4f462/file_downloaded>) · [许可 CC BY 4.0](<https://creativecommons.org/licenses/by/4.0/>)

发布者列出 2 个下载地址，按 SHA-256 合并为 2 份不同内容，共 2,585,184 字节。按不同散列完整下载并核对大小。下表保留全部地址，同名文件依据散列区分。

Omar Elzeki 等，Mendeley Data 第 1 版，DOI 10.17632/dms8vyw4j9.1。可用于比较特征字典及识别重复键。

CSV 中有 10,044 行、47 列，所有整行均不同。鼻气流、胸部用力和血氧各为一列统计值，没有逐采样点时钟和独立腹带波形。说明文件注明使用合成组合键。实际有 7,766 种键值，其中 1,792 种出现多次，涉及 4,070 行。键值重复不能确定是同一个人，无法据此推算独立夜数。

## 实验用途

**部分符合。** 只有汇总特征，缺少四通道原波形和带起止时间的人工事件。 不签发监督窗口或独立记录数，未用于冻结模型或训练集去重。严格新增 0 夜。

[读取程序](../../catalog/two_tier/round091/read_attachments.py) · [逐文件结构核对](../../catalog/two_tier/round091/inspections.json) · [历史核查](metadata.json) · [返回目录](../README.md)

## 发布方全部下载地址

| 文件名 | 字节 | 原件 | SHA-256 |
|---|---:|---|---|
| Dataset Description.docx | 36424 | [下载](<https://data.mendeley.com/public-files/datasets/dms8vyw4j9/files/00beea16-136f-4306-8a4f-912f0c0c3dfb/file_downloaded>) | `00c711798712c962096bdd7e6817cc0221a2ee3a4136e901506c9b29bf6c1aed` |
| MMSAC_Dataset.csv | 2548760 | [下载](<https://data.mendeley.com/public-files/datasets/dms8vyw4j9/files/ba4bb0f3-8aea-4cfb-8d4f-9786ded4f462/file_downloaded>) | `713c9a65cb06bfc8dd2b92aa6e8726feb92e47f1d0b7f30618f5633baa22bf0e` |
