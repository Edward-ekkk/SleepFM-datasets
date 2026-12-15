# Abches 健康志愿者呼吸记录及动态胸廓模体

## 原件下载

[发布入口](<https://doi.org/10.6084/m9.figshare.6290924.v1>) · [DataCite 元数据](<https://api.datacite.org/dois/10.6084/m9.figshare.6290924.v1>) · [版本目录](<https://api.figshare.com/v2/articles/6290924/versions/1>)

[respiratory_signals.zip](<https://ndownloader.figshare.com/files/11507405>)

以上链接指向发布方，许可为 CC BY 4.0，引用时请按发布页注明作者及 DOI。[校验清单](<../../catalog/two_tier/round096/receipts.json>) · [读取程序](<../../catalog/two_tier/round096/read_samples.py>) · [实测统计](<../../catalog/two_tier/round096/checks.json>)

## 人体与模体分开

完整读取公开 ZIP。志愿者表有十条不同的非常数序列，每条 10,000 点，时间从 0 到 299.97 秒。原作者说明 0.03 秒为简化后的名义间隔，无法据此确认硬件时钟精度。

模体表长 667 点，原信号和加噪列仅在 13.68 秒有数值差异。该点为人为构造的对照，不属于真实人体缺损。

## 判定

呼吸监测含十名健康志愿者和动态模体，适合单通道短时验证。

未确认同夜的实测气流、胸腹双带、连续血氧与人工逐事件评分。未生成监督窗口，未完成训练集去重，严格新增 0 条。[核查范围](<../../catalog/two_tier/round096/sources.json>)

[历史来源登记](metadata.json) · [本批复核](../../catalog/two_tier/round096/README.md) · [返回部分符合目录](../README.md)
