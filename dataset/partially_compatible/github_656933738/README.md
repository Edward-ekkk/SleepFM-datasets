# Dreem 头带的两次睡眠记录

## 原件下载

[项目主页](<https://github.com/meiyor/Sleep_EEG_data_denoising_Dreem>) · [作者说明](<https://raw.githubusercontent.com/meiyor/Sleep_EEG_data_denoising_Dreem/HEAD/README.md>) · [已查目录](<https://api.github.com/repos/meiyor/Sleep_EEG_data_denoising_Dreem/git/trees/9a042b4978ddb9337e3e132053f1ee4a24a4c920?recursive=1>)

[文件 1 · zip](<https://raw.githubusercontent.com/meiyor/Sleep_EEG_data_denoising_Dreem/9a042b4978ddb9337e3e132053f1ee4a24a4c920/data/Sleepproject_c038_2023-03-18T02-21-19%5B05-00%5D.zip>) · [文件 2 · zip](<https://raw.githubusercontent.com/meiyor/Sleep_EEG_data_denoising_Dreem/9a042b4978ddb9337e3e132053f1ee4a24a4c920/data/Sleepproject_c038_2023-03-19T00-09-10%5B05-00%5D.zip>) · [文件 3 · txt](<https://raw.githubusercontent.com/meiyor/Sleep_EEG_data_denoising_Dreem/9a042b4978ddb9337e3e132053f1ee4a24a4c920/data/Sleepproject_c038_2023-03-18T02-21-19%5B05-00%5D_hypnogram.txt>) · [文件 4 · mat](<https://raw.githubusercontent.com/meiyor/Sleep_EEG_data_denoising_Dreem/9a042b4978ddb9337e3e132053f1ee4a24a4c920/data/Sleepproject_c038_2023-03-19T00-09-10%5B05-00%5D_hypnogram.mat>) · [文件 5 · txt](<https://raw.githubusercontent.com/meiyor/Sleep_EEG_data_denoising_Dreem/9a042b4978ddb9337e3e132053f1ee4a24a4c920/data/Sleepproject_c038_2023-03-19T00-09-10%5B05-00%5D_hypnogram.txt>) · [文件 6 · m](<https://raw.githubusercontent.com/meiyor/Sleep_EEG_data_denoising_Dreem/9a042b4978ddb9337e3e132053f1ee4a24a4c920/mfiles/preprocessing/hypnogram_read.m>)

两个 ZIP 解出的 EDF 均为 10 路。脑电 5 路为 250 Hz，三轴 Respiration 与加速度模长均为 50 Hz，体位为 10 Hz。两个文件共有 59,309 秒，导出编号相同，不能推断为两名受试者。

按采集日期排序，EDF 各有 17,102 和 42,207 秒，文本为 570 和 1,406 个 30 秒分期。MAT 的第 1,407 行重复了最后的标签，不能补入额外 30 秒。EDF 与文本钟点按最近一日计算的绝对差分别为 29,876 和 18,347 秒。未假设时区，也未用固定差强制对齐。

[时长与分期核查](<../../catalog/two_tier/round095/headband_checks.json>) · [读取代码](<../../catalog/two_tier/round095/signals.py>)

## 判定与范围

Dreem 头带提供多轴传感和睡眠分期，缺独立气流、胸腹带及血氧。

目前未建立同夜实测气流、胸带、腹带、血氧与人工呼吸事件的完整配对。未生成监督窗口，未通过完整训练集去重，严格新增 0 条。请按上游许可使用。

[来源核查](<../../catalog/two_tier/round095/repository_checks.json>) · [文件摘要](<../../catalog/two_tier/round095/receipts.json>)

[历史来源登记](metadata.json) · [本批复核](../../catalog/two_tier/round095/README.md) · [返回部分符合目录](../README.md)
