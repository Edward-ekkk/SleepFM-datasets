# 家庭 PSG 的真实掉线、同夜设备比较与雅典数据对账

本轮在 OpenAIRE Graph 获取三个检索式的全部返回页，按平台编号合并为 810 条索引；其中 386 条来自试验登记索引。Kaggle 四个检索式的首页合并为 23 个数据页。两个平台分别计数。下表列出与研究直接有关、已追到原始说明的结果。[检索式和翻页记录](portal_search.json)

| 来源 | 与实验的关系 | 归档决定 |
|---|---|---|
| [美国 MACS 家庭 PSG](../../../partially_compatible/MACS_SELF_APPLIED_HOME_PSG/README.md) | Nox A1 的鼻压、胸腹带和血氧齐全，有人工呼吸评分。作者实地记录鼻导管松脱。 | 新增部分符合。960 名参与者，851 人达到论文的记录质量标准。数据须申请。 |
| [加拿大 MATRx plus](../../../partially_compatible/CALGARY_MATRX_PLUS_PSG/README.md) | 家用设备与人工评分 PSG 同夜同步；设备的双路鼻导管都测压力。 | 新增部分符合。试验登记明确不共享个体数据。 |
| [雅典 PSG-Audio](../../../partially_compatible/PSG_AUDIO/README.md) | Kaggle 发布者声明其 286 条为加工副本。 | 来源已登记，回查 ScienceDB V3，无新增夜。 |
| [PSG-IPA](../../../partially_compatible/PSG_IPA/README.md) 和 [OSASUD](../../../partially_compatible/OSASUD/README.md) | 两个 ECG2PSG 卡分别标示 5 条和 30 条，并指明各自的上游发布。 | 镜像链接分别写回原卡。 |
| [ScienceDB 同步雷达与 PSG](../../../partially_compatible/RADAR_PSG60/README.md) | 摘要提到胸腹努力；逐字段表明确列出腹带、分期和事件，胸带字段待核，原生气流及连续血氧未列出。[版本与字段核查](../round069/radar_version_inventory.json) | 同一 60 人来源，保留现有用途。[ScienceDB](https://doi.org/10.57760/sciencedb.010gz) |
| [西班牙 HuGCDN2014-OXI](../../../partially_compatible/hugcdn2014_oxi/README.md) | 发布内容有 83 人的 ECG、血氧，以及专家每分钟有无暂停标签。缺气流、胸腹带与事件边界。 | 已登记，保留分钟级参考。[Mendeley Data](https://data.mendeley.com/datasets/cdxs63gdzc/1) |

### 雅典 V3 有没有漏收的新夜？

以原始 EDF 目录名与原始 RML 标注文件名完全一致为准，V3 有 287 个配对编号，其中 194 个还列有清理版 RML。287 个之中，270 个已在旧质量表，另外 5 个可在旧登记表找到。剩下 12 个全部有历史审核记录，其中 10 个未得到有效监督窗口，2 个曾未通过原件或读取核查。编号对账并未重新判定信号质量，镜像 286 条与原版 287 个编号的逐条映射仍未证实。[汇总及输入清单摘要](athens_identifier_audit.json) · [ScienceDB](https://doi.org/10.11922/sciencedb.00345)

本次新增 2 张部分符合卡，新增经验证原始夜 0，已有数据修复 0。按介绍进行筛查，本次未下载波形或创建 Release。[工作清单](../WORKLIST.md)
