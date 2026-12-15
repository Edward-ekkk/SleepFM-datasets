# INSPEC 相机与 CGX 额贴的双时钟对照

## 原件下载

[发布页](<https://doi.org/10.5281/zenodo.23573704>) · [登记信息](<https://api.datacite.org/dois/10.5281/zenodo.23573704>) · [文件目录响应](<https://zenodo.org/api/records/23573704/files>)

[README.md](<https://zenodo.org/records/23573704/files/README.md?download=1>)

[发布者 ZIP · 含相机影像，约 94 MB](<https://zenodo.org/api/records/23573704/files/inspec-cgx-dataset.zip/content>)。读取程序仅请求目录、信号头、时钟对齐文本与自动分期片段，未读取相机影像或相机日志，未验证整包哈希。

一个人两次居家监测。两份 EDF 头均列 500 Hz 的 AFz、Fp2、两路阻抗和三轴加速度。按头部声明时长分别为 26,794 和 25,786 秒，三套 30 秒自动分期各有 893 和 859 段，尾部各剩 4 秒、16 秒。

作者以 EEG 加速度和图像变化量估计漂移，每小时分别为 −6.39 和 −6.68 秒。此为作者拟合，未独立拟合时钟。对照三套分期时，Dreamento 用 0 标清醒，另两套用 5。[各区段内容摘要](<../../catalog/two_tier/round097/ranges.json>)

发布页标示 CC BY 4.0。请遵守原许可，引用原作者。[读取代码](<../../catalog/two_tier/round097/read_devices.py>) · [核查结果](<../../catalog/two_tier/round097/devices.json>) · [校验清单](<../../catalog/two_tier/round097/receipts.json>)

## 适用范围

同一个人两夜同步床旁相机和额头 EEG，有设备时钟漂移和三种自动分期，没有人工呼吸评分。

未确认同一成人睡眠记录提供气流、胸腹双带、血氧和人工呼吸事件。未计算模型监督时长、窗口或完整训练集重叠，严格新增 0 条。[核查记录](<../../catalog/two_tier/round097/sources.json>)

[历史来源登记](metadata.json) · [本批复核](../../catalog/two_tier/round097/README.md) · [返回部分符合目录](../README.md)
