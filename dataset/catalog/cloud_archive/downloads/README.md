# 睡眠与呼吸数据原件下载

[181 个来源逐项核对结果](source_links.md)提供每个数据集的 README 与实际可取的材料。下面的常用入口可以直接选文件。大体积波形由作者站点提供，已有 GitHub 镜像、项目适配文件和需遵循的访问条件分别标出。部分研究公开的只有论文附件或汇总表。

| 来源 | 原件从哪里下载 | 范围与校验 |
|---|---|---|
| MGH / PhysioNet 2018 | [按夜选择官方波形和标注](mgh/README.md) | 994 夜，3,976 件，143.96 GB。每件有大小、SHA-256 和两个官方下载地址。 |
| 雅典 PSG-Audio | [V3 分组下载](athens_isleeps/athens_v3.md) · [旧版已登记子集](athens_isleeps/athens_legacy.md) | 共 2,132 个去重文件入口，包括分段 EDF、人工评分及评分版本。同夜多个文件应配套取得。[MD5 与已取得的 SHA-256](athens_isleeps/athens_files.csv) |
| 印度 iSLEEPS | [100 份 EDF 的 GitHub 下载说明](../../../partially_compatible/isleeps_combined/README.md) · [101 份作者工作簿](athens_isleeps/isleeps_scores.md) | 工作簿含 100 份人工评分和 1 份临床描述。[工作簿校验表](athens_isleeps/isleeps_files.csv) |
| 西班牙 APSAA | [从 Zenodo 下载作者完整 ZIP](https://zenodo.org/records/14096541/files/APSAA.zip?download=1) | 3.93 GB，MD5 为 `44420c64647f6b7d898d3e84ff48e910`。作者要求第三方公开转发前取得书面同意。[使用条件](https://zenodo.org/records/14096541) · [原包校验](../../../experiment_ready/event2000_apsaa_b001/official_archive_validation.json) |
| 意大利 OSASUD | [作者原始数据，3.28 GB](https://ndownloader.figshare.com/files/34135113) · [作者笔记本](https://ndownloader.figshare.com/files/34135110) | 原始临床文件在 Figshare。仓库已有[适配材料](../../../partially_compatible/OSASUD/PAYLOADS.json)。[两个原件各自的大小与哈希](osasud.json) |
| 都柏林 UCDDB | [GitHub 原件与实验读取说明](../../../partially_compatible/UCDDB/README.md) · [PhysioNet 完整目录](https://physionet.org/content/ucddb/1.0.0/) | 早期下载的 103 个文件可从 GitHub 恢复。[迁移对账](../20261210/chat_review.md) |
| PSG-IPA | [GitHub 原件及分批下载入口](../../../partially_compatible/PSG_IPA/README.md) · [PhysioNet 文件目录](https://physionet.org/content/psg-ipa/1.0.0/) | 早期下载的 1,026 个文件均已归档。[迁移对账](../20261210/chat_review.md) |
| 韩国 PSG–雷达 | [60 个原始 MAT 的下载表](radar.md) | 共 38.59 GB。60 份都有 ScienceDB 入口，34 份另有对应 Figshare 镜像，1 份另有 GitHub 镜像。 |
| 伯明翰午睡 | [按 40 次实验选择信号和标记](birmingham.md) | 作者公开处理后信号及配套标记各 40 份，其中 41 份有 GitHub 镜像。[公开范围](../../../partially_compatible/BIRMINGHAM_NAP_THERMISTOR/README.md) |
| FOSTER 清醒呼吸 | [下载作者完整 ZIP，2.42 GB](https://osf.io/download/yz5ch/) · [GitHub 样例和附件](foster/README.md) | OSF 整包含 40 份 CSV，完整 ZIP 和每份成员均已校验。[逐文件校验值](foster/members.json) |

鼻端压力与温度实验的原始数值工作簿、蔚山传感器研究的临床补充文档均可[直接从 GitHub Releases 下载](https://github.com/Edward-ekkk/SleepFM-datasets/releases/tag/respiratory-sensor-publisher-originals-20261214)。这两份出版方附件已完整匿名回读。[原文件 SHA-256 与作者链接](sensor_supplements.json)

APSAA 二次分析的代码及汇总表另有[独立 GitHub 下载](https://github.com/Edward-ekkk/SleepFM-datasets/releases/tag/apsaa-temporal-compaction-software-v1.0.0)。其中不含西班牙 32 夜的临床波形，整套采集数据从上表的作者 ZIP 取得。

**统计口径。** 外部链接的文件大小不计入 GitHub 托管量。模型样本数以[记录质量清单](../../../experiment_ready/training_ready_v2/README.md)和[完整训练集去重复核](../../two_tier/round082/README.md)为准。
