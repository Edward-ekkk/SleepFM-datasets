# 巴西坎皮纳斯大学 FOSQ-10 与 PSG 汇总

## 原件下载

[下载大学资料库原始临床表（ZIP）](<https://redu.unicamp.br/api/access/dataset/:persistentId/?persistentId=doi:10.25824/REDU/NNUOR6&format=original>)

包内有作者 XLSX，涵盖 182 名接受 PSG 检查的参与者，包括问卷和睡眠临床变量。未附原始 PSG 波形。

[发布方说明](<https://doi.org/10.25824/REDU/NNUOR6>)

**部分符合。** 182 名接受多导睡眠检查的受试者同时完成了睡眠功能与嗜睡问卷。研究按 AASM 评分。大学资料库发布了葡萄牙语变量说明和个体级临床原表。[原数据集](https://doi.org/10.25824/REDU/NNUOR6) · [研究方法](https://pmc.ncbi.nlm.nih.gov/articles/PMC11295562/)

| 原表字段 | 有数值的行 | 用途 |
|---|---:|---|
| IAH、IA、IHIP | 各 182 | 整夜 AHI、暂停指数、低通气指数 |
| Sat O2 min、Sat O2 med | 182、174 | 最低及平均血氧 |
| T 90、Ind Desp | 175、173 | 低氧及觉醒指标 |

作者原 XLSX 共 67,045 字节，与发布方 MD5 一致。首张表为 182 行 × 47 列，另有葡萄牙语缩写说明。资料库的 TAB 是同一工作簿的另一种表示。原表没有连续四通道和人工事件起止，不能生成带监督的模型输入。表内行号唯一，不能据此确定与其他数据集的受试者重叠。

通过大学的“原格式整包”下载 ZIP，原样保留其中的 XLSX。安装 openpyxl 后运行 `python read_summary.py 下载的文件.zip`，也可直接传入 XLSX。代码只读取指定的研究指标。来源许可为 CC BY-NC 4.0，原件由大学提供。[官方原格式下载](https://redu.unicamp.br/api/access/dataset/:persistentId/?persistentId=doi:10.25824/REDU/NNUOR6&format=original) · [读取代码](read_summary.py) · [原文件名与校验值](ORIGINALS_SOURCE_DOWNLOAD.json) · [许可](https://creativecommons.org/licenses/by-nc/4.0/)
