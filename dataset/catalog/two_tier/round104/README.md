# 第 104 批 | 找到四通道配套短例，核查整夜记录是否重复

**新增 1 个来源，严格新增 0 条。** [两段官方演示数据](../../../partially_compatible/EDFPLUS_POLYMAN_SCORED_PSG/README.md)各 900 秒，均有连续分期和配对的阻塞性暂停评分，不能按整夜使用。208 个来源已登记原件或适配材料。

## 信号、配对和量程

[EDF+ 站点](https://www.edfplus.info/downloads/)的 Polyman 免费版演示资料与 [Polyman Report](https://zenodo.org/records/3903097) 是两个下载包。仅读取前者的两份 PSG 和两份评分。每对的文件名主体、EDF 受试者字段和起始时钟一致。分期完整覆盖各 900 秒。鼻压、血氧、胸带、腹带的采样率分别为 128、4、32、32 Hz。评分有 8 次和 2 次阻塞性暂停。没有从文件名推定人工评分。两段信号均短于现有流程的裁边要求。

第一段有 1 次事件与胸带量程端点重叠，第二段腹带最长连续 189 点达到量程端点，约 5.91 秒。具体掉线或削顶原因没有设备日志证明。报告包中另外两份纯评分的起始时钟与受试者组合以及评分文件散列都不匹配，也未找到同起点、时长和类别的呼吸事件。分开保存。[下载核验](downloads.json) · [匿名统计和相对事件](checked.json) · [读取程序](read_demo.py)

## 33 条土耳其记录与历史公开库的精确重复检查

把 33 条整段长度与 1,630 份 32 Hz 公开参考数组比对，53,790 对中只有 O10 与 PSG-IPA 一份参考等长，都是 854,432 点。按原哈希复原参考数组，核对 O10 的鼻导管和热敏两种配置，每次四路均与该参考不同。裁掉两端后同一时钟的各路相关系数绝对值都小于 0.01。将 33 条先裁边再与原参考长度比对，没有等长对。以上只核对精确相同的完整数组，仍需处理错位、裁剪和重新编码的情形。未把两种输入拆成两条记录。[参考长度分布](reference_sizes.json) · [等长结果和参考文件](same_length.json) · [复算代码](compare_ipa.py)

## 训练参考与额外检索

截至 13:51 UTC，训练侧已核验 173/472 条替换气流的回执。每条对照 1,108 份候选模板，共完成 191,684 对比较，复核 9,446,874 个粗筛峰。已完成部分未见整段相同或达到复核阈值的匹配。其余 299 条仍待汇总。 这是[上一批启动的同一个任务](../round103/README.md)，包含首夜。[截至本批的汇总](thermal_partial.json)

另查了 [SleepScienceViewer4](https://github.com/DennisDean/SleepScienceViewer4)、[SleepMaMi](https://github.com/KeondoPark/SleepMaMi) 和 [sleeplab-format](https://github.com/UEF-SmartSleepLab/sleeplab-format) 三个公开版本的 56、62、53 个文件。查看器的四份 XML 属于工程设置，另外两项为处理和格式转换项目。三个快照中均没有可成对读取的 EDF 与呼吸事件。已记下版本，不将工具算成新队列。[版本、文件数和类型](repositories.json)

## 复算

读取示例需要 Python、NumPy 和 [innoextract 1.9](https://constexpr.org/innoextract/)。命令只解包指定的演示数据，无须运行其中的软件。第二条复算按第 103 批的环境，使用原始 OSA RAR 与 same_length.json 中 file 指向的参考文件。只在持有对应授权的环境内生成参考长度分布。

~~~sh
python read_demo.py Polyman.zip PolymanReport.zip
python compare_ipa.py OSA.rar SN5_SleepStages.npz --unrar unrar
~~~

[统计](SUMMARY.json) · [下一步](next.json) · [工作清单](../WORKLIST.md) · [原件入口](../../cloud_archive/downloads/source_links.md)
