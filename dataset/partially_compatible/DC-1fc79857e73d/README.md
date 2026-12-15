# PhysioNet 脉搏传导时间 PPG 1.1.0

## 原件下载

[发布入口与许可](<https://physionet.org/content/pulse-transit-time-ppg/1.1.0/>)

[s10_run.atr](<https://physionet.org/files/pulse-transit-time-ppg/1.1.0/s10_run.atr>) · [s10_run.dat](<https://physionet.org/files/pulse-transit-time-ppg/1.1.0/s10_run.dat>) · [s10_run.hea](<https://physionet.org/files/pulse-transit-time-ppg/1.1.0/s10_run.hea>) · [s10_sit.atr](<https://physionet.org/files/pulse-transit-time-ppg/1.1.0/s10_sit.atr>) · [s10_sit.dat](<https://physionet.org/files/pulse-transit-time-ppg/1.1.0/s10_sit.dat>) · [s10_sit.hea](<https://physionet.org/files/pulse-transit-time-ppg/1.1.0/s10_sit.hea>) · [s10_walk.atr](<https://physionet.org/files/pulse-transit-time-ppg/1.1.0/s10_walk.atr>) · [s10_walk.dat](<https://physionet.org/files/pulse-transit-time-ppg/1.1.0/s10_walk.dat>) · [s10_walk.hea](<https://physionet.org/files/pulse-transit-time-ppg/1.1.0/s10_walk.hea>)

[s1_run.atr](<https://physionet.org/files/pulse-transit-time-ppg/1.1.0/s1_run.atr>) · [s1_run.dat](<https://physionet.org/files/pulse-transit-time-ppg/1.1.0/s1_run.dat>) · [s1_run.hea](<https://physionet.org/files/pulse-transit-time-ppg/1.1.0/s1_run.hea>) · [s1_sit.atr](<https://physionet.org/files/pulse-transit-time-ppg/1.1.0/s1_sit.atr>) · [s1_sit.dat](<https://physionet.org/files/pulse-transit-time-ppg/1.1.0/s1_sit.dat>) · [s1_sit.hea](<https://physionet.org/files/pulse-transit-time-ppg/1.1.0/s1_sit.hea>) · [s1_walk.atr](<https://physionet.org/files/pulse-transit-time-ppg/1.1.0/s1_walk.atr>) · [s1_walk.dat](<https://physionet.org/files/pulse-transit-time-ppg/1.1.0/s1_walk.dat>) · [s1_walk.hea](<https://physionet.org/files/pulse-transit-time-ppg/1.1.0/s1_walk.hea>)

## 通道、标签和去重

两名参与者各取坐、走、跑三次，共 2,947.438 秒。每次为 500 Hz、18 路，含六路 PPG 和一路 ECG。4,180 个 N 标记用于心拍。边界血氧数值不能替代连续血氧。

活动期间的心电和 PPG，有心拍标记，缺连续血氧和人工呼吸事件。未生成监督窗口，未完成训练集比对，严格新增 0 条。

与 [来源 github_1335198576](<../github_1335198576/README.md>) 和 [来源 github_1269274462](<../github_1269274462/README.md>) 的六份波形 Git 对象逐字节一致。三份头文件只差换行。项目副本与发布方按同源处理。

[检查结果](<../../catalog/two_tier/round095/ptt_checks.json>) · [校验清单](<../../catalog/two_tier/round095/receipts.json>) · [读取程序](<../../catalog/two_tier/round095/check_devices.py>)

[历史来源登记](metadata.json) · [本批复核](../../catalog/two_tier/round095/README.md) · [返回部分符合目录](../README.md)
