# 自然睡眠床载 BCG、同步心电与心搏表

## 原件下载

[发布入口](<https://doi.org/10.6084/m9.figshare.28643153.v1>) · [DataCite 元数据](<https://api.datacite.org/dois/10.6084/m9.figshare.28643153.v1>) · [版本目录](<https://api.figshare.com/v2/articles/28643153/versions/1>)

[Sub01_heartbeat.csv](<https://ndownloader.figshare.com/files/53303216>) · [Overall_info.xlsx](<https://ndownloader.figshare.com/files/53303201>) · [ReadData.py](<https://ndownloader.figshare.com/files/53303345>) · [Sub01_bcg.csv（仅读文件开头）](<https://ndownloader.figshare.com/files/53303357>) · [Sub01_ecg.csv（仅读文件开头）](<https://ndownloader.figshare.com/files/53303552>) · [Sub46_heartbeat.csv](<https://ndownloader.figshare.com/files/53303327>)

以上链接指向发布方，许可为 CC BY 4.0，引用时请按发布页注明作者及 DOI。[校验清单](<../../catalog/two_tier/round096/receipts.json>) · [读取程序](<../../catalog/two_tier/round096/read_samples.py>) · [实测统计](<../../catalog/two_tier/round096/checks.json>)

## 时间与标签

作者报告 46 人，自然睡眠条件。[发布目录](<../../catalog/two_tier/round096/bcg_manifest.json>)的 142 个文件含 46 组三件套，另有一个总表和三个脚本。与 [关联来源](<../FIGSHARE_BCG32_212NIGHTS/README.md>) 的发布号不同，未假定参与者独立。

编号 01 的两份原始信号各读 32 KiB，首时刻相同。单路 BCG 的步长 8 毫秒，三路心电的步长 5 毫秒。这里只确认开头，未验证整夜漂移。

完整核对编号 01 与 46 的两张心搏表，共 70,130 行，缺少 RR 间隔 435 行。两表各跨午夜一次。处理换日后，69,693 个可比较间隔与时间戳差均在 1 毫秒以内。不能用心搏标记生成呼吸监督。

## 判定

自然睡眠中的 BCG、心电和心搏表可复核跨午夜对齐，未见独立呼吸信号和事件。

未确认同夜的实测气流、胸腹双带、连续血氧与人工逐事件评分。未生成监督窗口，未完成训练集去重，严格新增 0 条。[核查范围](<../../catalog/two_tier/round096/sources.json>)

[历史来源登记](metadata.json) · [本批复核](../../catalog/two_tier/round096/README.md) · [返回部分符合目录](../README.md)
