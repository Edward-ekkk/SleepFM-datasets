# COPD 分类 PPG 片段

## 原件下载

[项目主页](<https://github.com/kai19and7/COPD-PPG-signal>) · [作者说明](<https://raw.githubusercontent.com/kai19and7/COPD-PPG-signal/HEAD/README.md>)

[256s_db.zip](<https://zenodo.org/records/18109876/files/256s_db.zip?download=1>)

[Zenodo 发布与许可](<https://zenodo.org/records/18109876>)。核对最小压缩包的 MD5 和 SHA-256。六个 CSV 有 1,916 行，按数值比较得到 1,911 种信号，其中 6 行为常数。每行 256 个采样点，另有 copd 分类列。没有据文件名推算每行秒数。

[文件核查](<../../catalog/two_tier/round095/copd_checks.json>) · [读取代码](<../../catalog/two_tier/round095/signals.py>)

关联条目见[来源 DC-39c97e789ec4](<../DC-39c97e789ec4/README.md>)。按上游来源核对，关联项目不增加人数。

## 判定与范围

COPD 的 PPG 片段以疾病状态为标签，无法还原逐夜呼吸事件。

目前未建立同夜实测气流、胸带、腹带、血氧与人工呼吸事件的完整配对。未生成监督窗口，未通过完整训练集去重，严格新增 0 条。请按上游许可使用。

[来源核查](<../../catalog/two_tier/round095/repository_checks.json>) · [文件摘要](<../../catalog/two_tier/round095/receipts.json>)

[历史来源登记](metadata.json) · [本批复核](../../catalog/two_tier/round095/README.md) · [返回部分符合目录](../README.md)
