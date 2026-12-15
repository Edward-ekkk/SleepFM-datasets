# Biostrap 日常设备样例与间歇光电信号

## 原件下载

[发布入口](<https://doi.org/10.5281/zenodo.5047418>) · [DataCite 元数据](<https://api.datacite.org/dois/10.5281/zenodo.5047418>) · [版本目录](<https://zenodo.org/api/records/5047418>)

[Biostrap-raw-and-processed-data-sample.zip](<https://zenodo.org/api/records/5047418/files/Biostrap-raw-and-processed-data-sample.zip/content>)

以上链接指向发布方，许可为 CC BY 4.0，引用时请按发布页注明作者及 DOI。[校验清单](<../../catalog/two_tier/round096/receipts.json>) · [读取程序](<../../catalog/two_tier/round096/read_samples.py>) · [实测统计](<../../catalog/two_tier/round096/checks.json>)

## 采样间隔和空值

完整读取公开 ZIP。两个 PPG 表分别有 513,055 和 510,106 行。根据整数时间戳量级推断其单位为纳秒，加速度时间戳为毫秒。PPG 的典型步长为 23.81 毫秒，按超过一秒的间隔分段，各有 265 段。264 个段首间隔中分别有 259 和 253 个在 120 秒前后 50 毫秒内，不能将这些定期间隔直接视为意外掉线。

两表在相同时间戳上有 495,165 对完整红光和红外值，没有一对两列都相同。第二表有 4,397 行缺红光或红外值。两个生理汇总表在 255 和 253 行中分别出现 4 和 2 个零血氧，无法由此判断生理含义。未根据文件数推断参与人数。

## 判定

间歇 PPG、加速度和汇总血氧可以用于检验缺值与时钟，未见人工呼吸事件。

未确认同夜的实测气流、胸腹双带、连续血氧与人工逐事件评分。未生成监督窗口，未完成训练集去重，严格新增 0 条。[核查范围](<../../catalog/two_tier/round096/sources.json>)

[历史来源登记](metadata.json) · [本批复核](../../catalog/two_tier/round096/README.md) · [返回部分符合目录](../README.md)
