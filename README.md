# SleepFM 数据集与实验读取器

公开的睡眠呼吸数据整理、逐记录验收证据和 TimeBase 四通道读取代码。本快照依据截至 2026-12-01 的验收结果。

**正式事件监督清单为 1,475 条原始采集记录；信号推理清单为 1,613 条，其中包含前述事件记录。** 窗口、评分者、镜像和同一原件的不同格式不增加记录数。数据搜集当前暂停，目标 2,000 条尚未完成。

从[每个数据集的独立说明](dataset/experiment_ready/datasets/README.md)开始：8 个来源支持事件监督，另外 4 个来源目前仅支持信号推理。每份说明列出通道、时间轴、标签、去重、许可、读取方法和限制。

| 入口 | 内容 |
|---|---|
| [按数据集浏览](dataset/experiment_ready/datasets/README.md) | 12 份独立 README，事件与推理用途分别标明 |
| [正式实验记录清单](dataset/experiment_ready/ALL_READY_RECORDS.md) | 已准入事件记录及对应批次 |
| [机器可读总索引](dataset/experiment_ready/EXPERIMENT_INDEX.json) | 各批次的清单、读取器和校验依据 |
| [数据目录说明](dataset/README.md) | 所有来源、历史派生版本及未通过原因 |
| [数据归属与许可](dataset/ATTRIBUTION.md) | 各来源独立的许可和引用要求 |

## 获取和读取

```bash
git lfs install
git clone https://github.com/Edward-ekkk/SleepFM-datasets.git
cd SleepFM-datasets
python -m pip install numpy
```

完整 LFS 数据约 23 GB。只需查看说明时，可先跳过大文件下载：

```bash
git -c filter.lfs.process= -c filter.lfs.smudge= -c filter.lfs.required=false clone https://github.com/Edward-ekkk/SleepFM-datasets.git
cd SleepFM-datasets
git lfs pull --include="dataset/experiment_ready/event2000_physionet_b000/**"
```

请按所选数据集 README 下载其实际依赖；早期批次的波形可能位于 `dataset/derived/`。LFS 指针不是数值数据，读取器会检查真实文件。APSAA 根据来源条款从官方源重建至用户私有缓存，不通过本仓库再分发波形。

读取器的主要输出是 `float32 [4,2560]`：Flow、SpO2、Thor、Abdo，32 Hz，80 秒上下文；事件监督使用中心 10 秒的明确标签。读取器本身使用 NumPy 和标准库，可独立于原训练仓库使用。历史文档中的 `timebase_window_current_v1.train` 调用是原项目集成示例，需要另备对应训练项目；逐数据集 README 提供独立读取入口。

## 实验范围

四通道齐全不代表完整 PSG，也不保证整夜全部可用。热敏气流、鼻压力、卒中人群、新生儿及诊断/CPAP 等实验域必须明确区分；Robin 新生儿数据不自动并入成人实验。未知标签和质量不合格区间不作为可靠监督。

已执行的检查包括原始文件完整性、原生通道和时间轴、事件来源、质量掩码、重复筛查，以及当前 TimeBase 读取和 CPU 接口验证。尚无新训练模型的准确率或泛化收益结论。去重范围及未覆盖情况以每批证据为准，SHHS 全量波形尚未比较。

## 公开快照说明

本仓库独立发布数据目录，不含原训练仓库的其他目录或 Git 历史。正式清单截至 1,475 条；尚未完成总索引登记的旧版 PSG-Audio b008 未纳入本次公开快照。

原批次的信号、标签、读取器及哈希绑定证据保留原字节。历史执行源码中的运行路径用于解释当时的验证环境，不是可访问的服务地址；复现应使用公开读取入口和本地数据路径。旧发布证明记录的是当时的原仓库验收，本仓库的迁移与公开下载验证另见 [公开发布清单](PUBLICATION.json)及[逐对象 SHA256 清单](LFS_OBJECTS.jsonl)。

数据权利属于各来源作者，适用各自许可；不存在覆盖所有数据的统一再许可。请遵守[逐源归属说明](dataset/ATTRIBUTION.md)和对应数据集 README。
