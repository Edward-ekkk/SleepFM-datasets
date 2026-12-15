# 四部位可穿戴 PPG 与参考心电

## 原件下载

[项目主页](<https://github.com/jiayimaggieshao/wearable-ppg-dataset>) · [作者说明](<https://raw.githubusercontent.com/jiayimaggieshao/wearable-ppg-dataset/HEAD/README.md>)

[Earring · 版本 69](<https://huggingface.co/datasets/snowballlab/Multisite-PPG/resolve/126068a2b550a935d3503d15169f79c3dd02c368/raw_data/P16/P16_Earring_raw.npz>) · [Necklace · 版本 48](<https://huggingface.co/datasets/anonymous-ppg-dataset/multisite-ppg-submission/resolve/783bb7d4a252830c957143306ea3c90610bf395c/raw_data/P16/P16_Necklace_raw.npz>) · [Ring · 版本 69](<https://huggingface.co/datasets/snowballlab/Multisite-PPG/resolve/126068a2b550a935d3503d15169f79c3dd02c368/raw_data/P16/P16_Ring_raw.npz>) · [Watch · 版本 69](<https://huggingface.co/datasets/snowballlab/Multisite-PPG/resolve/126068a2b550a935d3503d15169f79c3dd02c368/raw_data/P16/P16_Watch_raw.npz>) · [polar · 版本 69](<https://huggingface.co/datasets/snowballlab/Multisite-PPG/resolve/126068a2b550a935d3503d15169f79c3dd02c368/raw_data/P16/P16_polar_ecg_raw.npz>) · [polar · 版本 48](<https://huggingface.co/datasets/anonymous-ppg-dataset/multisite-ppg-submission/resolve/783bb7d4a252830c957143306ea3c90610bf395c/raw_data/P16/P16_polar_ecg_raw.npz>)

[作者发布页与许可](<https://huggingface.co/datasets/snowballlab/Multisite-PPG>) · CC BY-NC 4.0。作者介绍 20 人。选择一组文件体积较小且四部位齐全的记录复核。项链取早期版本，两个版本的该文件哈希一致。

100 Hz 绿光和红外 PPG，参考心电 130 Hz。按时间排序仅用于统计间隔，保留原始回跳。耳饰、项链、戒指、手表分别有 156、114、308、49 处超过 1 秒且不超过 60 秒的间隔。其间另两部位和心电均达到预期采样数 80% 的分别有 127、69、160、13 处。这里的 80% 只检验其他设备是否仍在采样，不能据此判定故障原因。

两个版本各有 218 条 NPZ 路径、198 个不同文件哈希。207 条同路径哈希相同，其余 11 条均为参考心电。抽查的现版心电 3,553,348 个点在旧版有对应的时间戳和振幅。

[版本比较](<../../catalog/two_tier/round095/version_compare.json>) · [时间缺口](<../../catalog/two_tier/round095/wear_checks.json>) · [读取代码](<../../catalog/two_tier/round095/check_devices.py>)

## 判定与范围

多部位 PPG 与心电可以分析采样缺口，缺少目标呼吸传感器与评分。

目前未建立同夜实测气流、胸带、腹带、血氧与人工呼吸事件的完整配对。未生成监督窗口，未通过完整训练集去重，严格新增 0 条。请按上游许可使用。

[来源核查](<../../catalog/two_tier/round095/repository_checks.json>) · [文件摘要](<../../catalog/two_tier/round095/receipts.json>)

[历史来源登记](metadata.json) · [本批复核](../../catalog/two_tier/round095/README.md) · [返回部分符合目录](../README.md)
