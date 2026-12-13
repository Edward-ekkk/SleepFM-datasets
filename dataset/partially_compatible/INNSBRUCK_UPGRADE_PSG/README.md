# 因斯布鲁克 UPGRADE 起搏治疗与睡眠呼吸指标

## 原件下载

[UPGRADE 起搏研究原始补充工作簿 mmc1.xls](<https://pmc-oa-opendata.s3.amazonaws.com/PMC7689044.1/mmc1.xls>)

公开基线、两种起搏条件的呼吸指数与血氧分布。各列未给可配对的患者 ID，无整夜波形或事件时间。

[发布方说明](<https://doi.org/10.1016/j.dib.2020.106461>) · [项目文件清单或核查记录](<ORIGINALS_SOURCE_DOWNLOAD.json>)

**部分符合。** 旧版 XLS 含呼吸指标及血氧分布，缺原始波形和事件时间。 [研究来源](https://doi.org/10.1016/j.dib.2020.106461)

研究涉及起搏诱发心肌病与中枢性睡眠呼吸暂停，注册号为 NCT01970423。原表 Boxplots 有 36 列，低通气指数在基线、心脏再同步治疗和右室起搏列分别有 20、20、13 个数值。另有阻塞性、混合性暂停指数，低氧时间、最低和平均血氧。Kaplan_Meier 页用于随访结果。

原表没有用于核实各列患者一一对应的 ID。读取器按列返回各条件的分布，不能将 53 个低通气指数加成 53 个独立夜。相关起搏设备论文同属 UPGRADE 计划，另有参与者身份核验后才可能计数。[试验登记](https://clinicaltrials.gov/study/NCT01970423)

安装 xlrd 后运行 `python read_distributions.py`。[原始工作簿](data/mmc1.xls) · [读取代码](read_distributions.py) · [文件来源和 SHA-256](ORIGINALS_SOURCE_DOWNLOAD.json)

严格新增原始夜 0，未执行完整训练集波形去重。[核查记录](../../catalog/two_tier/round049/README.md)
