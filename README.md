# SleepFM公开数据与实验清单

原1,475条逐条复筛后，**1,093条通过，382条未入选**；2,587,309个监督窗口，对应7,186.97小时不重复目标时间。目标2,000条，仍缺907条。

新标准同时要求：至少4小时有效监督（1,440个10秒窗）、有效四通道窗口覆盖率≥80%、有效输入中的已知标签比例≥80%，且保留原始完整性、人工时轴、去重及读取验证。新生儿不计成人目标，各传感器/人群/治疗域显式分开。

查看 [当前训练清单与逐记录时长](dataset/experiment_ready/training_ready_v2/README.md)、[新读取代码](dataset/experiment_ready/training_ready_v2/reader.py)、[逐数据集说明](dataset/experiment_ready/datasets/README.md)、[持久化搜索清单](dataset/catalog/event2000/README.md)。

全部1,093条均通过新读取器逐记录构造、窗口/类别核对及首中尾/类别样例读取；全部1,475条窗口计划已逐件校验，382条排除记录不能通过新入口读取。[验证范围](dataset/experiment_ready/training_ready_v2/READER_VERIFICATION.json)。这不是新模型训练或泛化验证；978条MGH诊断/CPAP混合域需单独实验，不能把所有来源无条件合并进MESA/MrOS。

这是独立公开仓库，不含原训练仓库的其他目录或历史。可再分发波形保存在Git LFS；APSAA的31条入选记录遵照作者条款从官方源重建私有缓存，GitHub不再分发其波形。数据分别适用[来源许可与归属](dataset/ATTRIBUTION.md)。

原1,475条技术池和1,613条信号推理池保留作审计，不能当作当前训练质量准入数。旧批次证据与载荷字节保持不变；[首次公开发布验证](PUBLICATION.json)的载荷回读证据仍适用，新筛选只改变清单和读取入口。
