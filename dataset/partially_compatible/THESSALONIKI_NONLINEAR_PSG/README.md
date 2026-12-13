# 塞萨洛尼基 PSG 与人工评分汇总表

## 原件下载

[下载 S2 Table（XLS）](<https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0150163.s003>)

逐人表内有 AHI 和从 PSG 计算出的非线性指标，连续 PSG 与逐事件时间未随表公开。

[发布方说明](<https://doi.org/10.1371/journal.pone.0150163>)

**部分符合。** 公开患者级 AHI 和 PSG 派生指标，未公开本表对应的逐事件波形。 [来源](https://doi.org/10.1371/journal.pone.0150163)

希腊 G. Papanikolaou 总医院的疑似 OSA 成人接受整夜 Somnologica PSG，同一位有经验的医生盲法评分。研究用鼻导管气流、胸带和血氧计算特征。试验登记、论文和附件属于同一项研究，院址在塞萨洛尼基。与既有雅典数据的人员关系未经核验。

作者的 S2 表有 135 行不同编号的患者，均有 AHI、暂停指数 AI、低通气指数 HI 及 T90。TST 有 97 个数值，另有 38 个空单元格。其余工作表主要支撑统计图。可以把它作为已发表的患者级参考数据；附件未给连续气流、两条努力带和血氧波形，也未列单次人工呼吸事件的起止。

原表 1,105,408 字节，与 PLOS/Figshare 提供的 MD5 相符，按 CC BY 4.0 原样保存。作者及出处见清单。安装 xlrd 后运行 `python read_patients.py` 可核对每个字段的可用人数；读取器保留 TST 空值。[作者原表](data/S2%20Table.xls) · [读取代码](read_patients.py) · [逐文件来源、作者与校验](ORIGINALS_SOURCE_DOWNLOAD.json) · [许可](https://creativecommons.org/licenses/by/4.0/)

新增可直接用于四通道事件监督的原始夜 0，未做完整训练集去重。[来源核查](../../catalog/two_tier/round047/README.md) · [来源档案](metadata.json)
