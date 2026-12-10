# 历史下载与公开迁移对账

这次复核针对自 2026 年 11 月 29 日起专项采集的额外来源，排除 MESA、MrOS、SHHS 三个基准队列。早期下载回执、历史试读和公开文件按 SHA-256 与长度核对。候选卡、实验使用记录及文件在旧电脑上出现的时间，只能作为不同类型的来源证据。

合并前五批、旧 Git LFS 和本次补归档，GitHub 可恢复 **8,508 份不同文件内容，共 67,120,886,239 字节**。本次补迁 **264 份不同内容**，保留 343 条作者路径。新增训练或评估夜数为 0。[逐件下载](chat_files.md) · [按批次核验](chat_verified_totals.json)

| 补归档批次 | 作者路径 | 不同内容 | 字节 | 公开验证 |
| --- | ---: | ---: | ---: | --- |
| 6 | 200 | 121 | 3,363,261 | [文件清单](https://raw.githubusercontent.com/Edward-ekkk/SleepFM-datasets/verified-original-files-20261210-06/ORIGINALS.json) · [逐件回读 SHA-256](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-06/DIRECT_READBACK.json) |
| 7 | 30 | 30 | 10,818,776 | [文件清单](https://raw.githubusercontent.com/Edward-ekkk/SleepFM-datasets/verified-original-files-20261210-07/ORIGINALS.json) · [逐件回读 SHA-256](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-07/DIRECT_READBACK.json) |
| 8 | 15 | 15 | 3,787,199 | [文件清单](https://raw.githubusercontent.com/Edward-ekkk/SleepFM-datasets/verified-original-files-20261210-08/ORIGINALS.json) · [逐件回读 SHA-256](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-08/DIRECT_READBACK.json) |
| 9 | 62 | 62 | 9,543,372 | [文件清单](https://raw.githubusercontent.com/Edward-ekkk/SleepFM-datasets/verified-original-files-20261210-09/ORIGINALS.json) · [逐件回读 SHA-256](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-09/DIRECT_READBACK.json) |
| 10 | 9 | 9 | 2,691,916,368 | [文件清单](https://raw.githubusercontent.com/Edward-ekkk/SleepFM-datasets/verified-original-files-20261210-10/ORIGINALS.json) · [逐件回读 SHA-256](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-10/DIRECT_READBACK.json) |
| 11 | 14 | 14 | 4,151,207 | [文件清单](https://raw.githubusercontent.com/Edward-ekkk/SleepFM-datasets/verified-original-files-20261210-11/ORIGINALS.json) · [逐件回读 SHA-256](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-11/DIRECT_READBACK.json) |
| 12 | 4 | 4 | 1,056,319 | [文件清单](https://raw.githubusercontent.com/Edward-ekkk/SleepFM-datasets/verified-original-files-20261210-12/ORIGINALS.json) · [逐件回读 SHA-256](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-12/DIRECT_READBACK.json) |
| 13 | 1 | 1 | 103,299 | [文件清单](https://raw.githubusercontent.com/Edward-ekkk/SleepFM-datasets/verified-original-files-20261210-13/ORIGINALS.json) · [逐件回读 SHA-256](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-13/DIRECT_READBACK.json) |
| 14 | 8 | 8 | 2,278,023 | [文件清单](https://raw.githubusercontent.com/Edward-ekkk/SleepFM-datasets/verified-original-files-20261210-14/ORIGINALS.json) · [逐件回读 SHA-256](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-14/DIRECT_READBACK.json) |

本次补迁涉及的 36 个来源全部可追溯至专项采集与评审记录。第十四批含为本次归档补取的两份作者 MIT 许可原文。两份合成数据和研究项目的派生结果均按文件统计，合成记录和特征窗口不计入独立受试者或实验夜数。

## 最初六份下载回执

1,963 条成功下载记录、14 个来源，其中 1,781 条可从公开库恢复完整原件。182 条仍保留原件，涉及 7 个来源。文件数包含说明、波形、标注及作者母包。

| 来源 | 下载回执 | GitHub 可恢复原件 | 原件留存 | 留存原因 |
| --- | ---: | ---: | ---: | --- |
| [APNEA_ECG](../../../partially_compatible/APNEA_ECG/README.md) | 421 | 421 | 0 | — |
| [APNIWAVE](../../../partially_compatible/APNIWAVE/README.md) | 2 | 2 | 0 | — |
| [MITBIH_PSG](../../../partially_compatible/MITBIH_PSG/README.md) | 115 | 115 | 0 | — |
| [OSASUD](../../../partially_compatible/OSASUD/README.md) | 2 | 0 | 2 | 原始 pickle 含临床日期。笔记本还保存有按秒的临床测量和按患者的呼吸事件结果。 |
| [PSG_IPA](../../../partially_compatible/PSG_IPA/README.md) | 1026 | 1026 | 0 | — |
| [RICHSLEEP](../../../partially_compatible/RICHSLEEP/README.md) | 1 | 0 | 1 | 34 份说明及评分已公开回读，24 份原始波形头含各异患者字段和采集期日期。整个 ZIP 留存。 |
| [UCDDB](../../../partially_compatible/UCDDB/README.md) | 103 | 103 | 0 | — |
| [GITHUB_peempat_homework-time-series-tutorial](../../../partially_compatible/GITHUB_peempat_homework-time-series-tutorial/README.md) | 46 | 0 | 46 | 作者提供下载，所核版本缺少数据再分发许可，设备记录含可识别字段。 |
| [github_1192794757](../../../partially_compatible/github_1192794757/README.md) | 32 | 2 | 30 | 临床文件含可识别字段。作者 README 和许可另行归档。 |
| [hugcdn2014_oxi](../../../partially_compatible/hugcdn2014_oxi/README.md) | 1 | 1 | 0 | — |
| [isleeps_combined](../../../partially_compatible/isleeps_combined/README.md) | 201 | 100 | 101 | 评分或临床工作簿含个人或临床时间信息。100 份 EDF 波形已在第三批归档。 |
| [neonatal_robin](../../../partially_compatible/neonatal_robin/README.md) | 1 | 1 | 0 | — |
| [pediatric_psg9](../../../partially_compatible/pediatric_psg9/README.md) | 1 | 0 | 1 | 作者 ZIP 中有 9 份 EDF 和 9 份 XDF。作者说明数据已经脱敏，XDF 仍有含义未明的内部字段，保留作者原包。9 份原始 EDF 已逐件公开回读。 |
| [respiration_insomnia](../../../partially_compatible/respiration_insomnia/README.md) | 11 | 10 | 1 | 保留含个体临床信息的工作簿。五个原始 RAR 已归档。 |

## 其他已下载但保留作者入口的材料

| 来源 | 核到的实物和保留原因 |
| --- | --- |
| Stanford/MNC | 旧下载中有 1,175 件。原发布提供研究下载，此次未查到允许第三方公开镜像这些原件的条款。 |
| ISRUC | 245 个原始评分工作簿。作者提供下载，镜像的许可栏标作 n/a，尚无足以重新托管这些工作簿的依据。[原站](https://sleeptight.isr.uc.pt/index.html%40page_id%3D48.html) · [NEMAR 记录](https://www.nemar.org/dataset/nm000111) |
| 雅典 PSG-Audio 历史评分导出 | 读取了 35 份原始 XML。出生日期、录制日各有 18 个不同值，另有患者及设备字段，保留作者入口和既有适配材料。 |
| CapnoBase、SAR20、WESAD、Nasal Holter、WestRo、BreathMetrics | 较早缓存中有 109 件。逐组查过作者条款、数据出处或下载条件，未找到足以公开镜像这些原件的依据。 |
| B(R)EAT(H) 和呼吸 ICU 项目 | 前者有 69 个呼吸设备测试 CSV，后者有 3 个临床采集或评估文件。作者材料未确认可转授底层数据，保留原发布入口。 |

## 历史来源目录与归属

专项整理中核对过的 79 个材料来源目录，加上从早期下载回执定位的两套 GitHub 教学或研究数据，共 81 个来源标识。在启动文件迁移之前的项目操作记录中均能定位。这些来源有的是本次下载，有的是从既有发布恢复，有的是使用了适配材料。旧数据目录里的 PSG-Audio 副本先于本项目存在，单列为旧材料。

下列 56 个有旧文件清单的来源共列出 6,754 条路径、6,670 份不同内容。所有清单项的字节数和 SHA-256 均对上既有 GitHub 匿名完整回读。没有旧清单的来源可查看随后归档的批次或作者入口。

| 来源 | 最初六份回执中的文件数 | 旧文件清单中已验证路径 | 既有来源记录 |
| --- | ---: | ---: | --- |
| [AERATION_2024](../../../partially_compatible/AERATION_2024/README.md) | 0 | 17 | 旧公开文件清单 |
| [APNEA_ECG](../../../partially_compatible/APNEA_ECG/README.md) | 421 | 437 | 早期下载 421 个文件路径，旧公开文件清单 |
| [APNIWAVE](../../../partially_compatible/APNIWAVE/README.md) | 2 | 2 | 早期下载 2 个文件路径，旧公开文件清单 |
| [APSAA](../../../partially_compatible/APSAA/README.md) | 0 | 0 | 索引已有下载或适配记录 |
| [ASPEN_7](../../../partially_compatible/ASPEN_7/README.md) | 0 | 0 | 公开第 4 批 |
| [BOAS](../../../partially_compatible/BOAS/README.md) | 0 | 100 | 旧公开文件清单 |
| [BREATHMETRICS_SAMPLE](../../../partially_compatible/BREATHMETRICS_SAMPLE/README.md) | 0 | 0 | 索引已有下载或适配记录 |
| [CAP](../../../partially_compatible/CAP/README.md) | 0 | 0 | 公开第 1、2、4 批 |
| [CARDIORESPIRATORY_DB_V3](../../../partially_compatible/CARDIORESPIRATORY_DB_V3/README.md) | 0 | 1 | 旧公开文件清单 |
| [CASE](../../../partially_compatible/CASE/README.md) | 0 | 11 | 旧公开文件清单 |
| [CLINICAL_RADAR_12186516](../../../partially_compatible/CLINICAL_RADAR_12186516/README.md) | 0 | 0 | 公开第 2 批 |
| [CONTROLLED_BREATHING_STATS](../../../partially_compatible/CONTROLLED_BREATHING_STATS/README.md) | 0 | 1 | 旧公开文件清单 |
| [COVISLEEP](../../../partially_compatible/COVISLEEP/README.md) | 0 | 0 | 公开第 4 批 |
| [CPAP_CIRCUMFERENCE30](../../../partially_compatible/CPAP_CIRCUMFERENCE30/README.md) | 0 | 6 | 旧公开文件清单 |
| [DC-2014db51eba6](../../../partially_compatible/DC-2014db51eba6/README.md) | 0 | 91 | 旧公开文件清单 |
| [DC-22a47cfe0368](../../../partially_compatible/DC-22a47cfe0368/README.md) | 0 | 6 | 旧公开文件清单 |
| [DC-2cab17f231dd](../../../partially_compatible/DC-2cab17f231dd/README.md) | 0 | 0 | 公开第 1 批 |
| [DC-2e72cab440c1](../../../partially_compatible/DC-2e72cab440c1/README.md) | 0 | 2 | 旧公开文件清单 |
| [DC-54391ebd3e79](../../../partially_compatible/DC-54391ebd3e79/README.md) | 0 | 0 | 公开第 2 批 |
| [DC-6058989292ce](../../../partially_compatible/DC-6058989292ce/README.md) | 0 | 92 | 旧公开文件清单 |
| [DC-6de02f22ce1c](../../../partially_compatible/DC-6de02f22ce1c/README.md) | 0 | 34 | 旧公开文件清单 |
| [DC-6ec1703b13bd](../../../partially_compatible/DC-6ec1703b13bd/README.md) | 0 | 327 | 旧公开文件清单 |
| [DC-77a9655da58b](../../../partially_compatible/DC-77a9655da58b/README.md) | 0 | 6 | 旧公开文件清单 |
| [DC-7a3f51a8413a](../../../partially_compatible/DC-7a3f51a8413a/README.md) | 0 | 0 | 索引已有下载或适配记录 |
| [DC-99f0ff27f77f](../../../partially_compatible/DC-99f0ff27f77f/README.md) | 0 | 98 | 旧公开文件清单 |
| [DC-a8b925363e18](../../../partially_compatible/DC-a8b925363e18/README.md) | 0 | 77 | 旧公开文件清单 |
| [DC-acb04cc12c51](../../../partially_compatible/DC-acb04cc12c51/README.md) | 0 | 1 | 旧公开文件清单 |
| [DC-d9b36b9171bd](../../../partially_compatible/DC-d9b36b9171bd/README.md) | 0 | 4 | 旧公开文件清单 |
| [DC-f010c851ca7e](../../../partially_compatible/DC-f010c851ca7e/README.md) | 0 | 233 | 旧公开文件清单，公开第 2 批 |
| [DC-f6e10cc88fb3](../../../partially_compatible/DC-f6e10cc88fb3/README.md) | 0 | 3 | 旧公开文件清单 |
| [DRIVEDB](../../../partially_compatible/DRIVEDB/README.md) | 0 | 38 | 旧公开文件清单 |
| [EITPROCESSING_TEST_17423608](../../../partially_compatible/EITPROCESSING_TEST_17423608/README.md) | 0 | 6 | 旧公开文件清单，公开第 1 批 |
| [EMOWEAR](../../../partially_compatible/EMOWEAR/README.md) | 0 | 6 | 旧公开文件清单 |
| [FIGSHARE_17113664](../../../partially_compatible/FIGSHARE_17113664/README.md) | 0 | 0 | 公开第 4 批 |
| [FIGSHARE_BCG32_212NIGHTS](../../../partially_compatible/FIGSHARE_BCG32_212NIGHTS/README.md) | 0 | 11 | 旧公开文件清单 |
| [FIGSHARE_RADAR_9691544](../../../partially_compatible/FIGSHARE_RADAR_9691544/README.md) | 0 | 0 | 公开第 2 批 |
| [GH_1112971838](../../../partially_compatible/GH_1112971838/README.md) | 0 | 4 | 旧公开文件清单 |
| [HAPP](../../../partially_compatible/HAPP/README.md) | 0 | 0 | 公开第 2 批 |
| [HARESPOD_6623344](../../../partially_compatible/HARESPOD_6623344/README.md) | 0 | 3 | 旧公开文件清单 |
| [HBVI](../../../partially_compatible/HBVI/README.md) | 0 | 0 | 公开第 4 批 |
| [INFIVISION_EIT_18363391](../../../partially_compatible/INFIVISION_EIT_18363391/README.md) | 0 | 2 | 旧公开文件清单 |
| [MITBIH_PSG](../../../partially_compatible/MITBIH_PSG/README.md) | 115 | 115 | 早期下载 115 个文件路径，旧公开文件清单 |
| [NASAL_HOLTER97](../../../partially_compatible/NASAL_HOLTER97/README.md) | 0 | 0 | 索引已有下载或适配记录 |
| [OLFACTORY_NASAL_AIRFLOW_18791231](../../../partially_compatible/OLFACTORY_NASAL_AIRFLOW_18791231/README.md) | 0 | 0 | 公开第 1 批 |
| [OSASUD](../../../partially_compatible/OSASUD/README.md) | 2 | 120 | 早期下载 2 个文件路径，旧公开文件清单 |
| [OSF_CARDIAC_RELAXATION_JN7AR](../../../partially_compatible/OSF_CARDIAC_RELAXATION_JN7AR/README.md) | 0 | 0 | 公开第 5 批 |
| [OSV](../../../partially_compatible/OSV/README.md) | 0 | 111 | 旧公开文件清单 |
| [PHYSIONET_2018](../../../partially_compatible/PHYSIONET_2018/README.md) | 0 | 2979 | 旧公开文件清单 |
| [PHYSIONET_PEEP_RESPIRATORY](../../../partially_compatible/PHYSIONET_PEEP_RESPIRATORY/README.md) | 0 | 14 | 旧公开文件清单 |
| [PPG_RAW](../../../partially_compatible/PPG_RAW/README.md) | 0 | 0 | 公开第 4 批 |
| [PSG_AUDIO](../../../partially_compatible/PSG_AUDIO/README.md) | 0 | 894 | 旧公开文件清单 |
| [PSG_IPA](../../../partially_compatible/PSG_IPA/README.md) | 1026 | 65 | 早期下载 1026 个文件路径，旧公开文件清单，公开第 2、3、4 批 |
| [PUPIL_RESP_OSF_NK7ZH](../../../partially_compatible/PUPIL_RESP_OSF_NK7ZH/README.md) | 0 | 2 | 旧公开文件清单 |
| [RESPIRATOR_TRAINING](../../../partially_compatible/RESPIRATOR_TRAINING/README.md) | 0 | 2 | 旧公开文件清单 |
| [RICHSLEEP](../../../partially_compatible/RICHSLEEP/README.md) | 1 | 48 | 早期下载 1 个文件路径，旧公开文件清单，公开第 2、4 批 |
| [RREST_MIMIC_SQI](../../../partially_compatible/RREST_MIMIC_SQI/README.md) | 0 | 7 | 旧公开文件清单 |
| [SAR20](../../../partially_compatible/SAR20/README.md) | 0 | 0 | 索引已有下载或适配记录 |
| [SIM_APNOEA](../../../partially_compatible/SIM_APNOEA/README.md) | 0 | 8 | 旧公开文件清单 |
| [SLEEP_EDF](../../../partially_compatible/SLEEP_EDF/README.md) | 0 | 9 | 旧公开文件清单，公开第 4 批 |
| [SLEEP_PPG43](../../../partially_compatible/SLEEP_PPG43/README.md) | 0 | 1 | 旧公开文件清单 |
| [SLEEP_TIME_SERIES](../../../partially_compatible/SLEEP_TIME_SERIES/README.md) | 0 | 0 | 公开第 4 批 |
| [SOURCE_psbrandt_edf-parser](../../../partially_compatible/SOURCE_psbrandt_edf-parser/README.md) | 0 | 0 | 公开第 4 批 |
| [STILLNESS2025](../../../partially_compatible/STILLNESS2025/README.md) | 0 | 32 | 旧公开文件清单 |
| [TEXHYPE](../../../partially_compatible/TEXHYPE/README.md) | 0 | 1 | 旧公开文件清单 |
| [THREE_BELT_RESPIRATION](../../../partially_compatible/THREE_BELT_RESPIRATION/README.md) | 0 | 1 | 旧公开文件清单 |
| [UCDDB](../../../partially_compatible/UCDDB/README.md) | 103 | 153 | 早期下载 103 个文件路径，旧公开文件清单 |
| [VITALDB](../../../partially_compatible/VITALDB/README.md) | 0 | 8 | 旧公开文件清单 |
| [VITASTRESS](../../../partially_compatible/VITASTRESS/README.md) | 0 | 16 | 旧公开文件清单 |
| [WESAD](../../../partially_compatible/WESAD/README.md) | 0 | 0 | 索引已有下载或适配记录 |
| [WESPER](../../../partially_compatible/WESPER/README.md) | 0 | 0 | 公开第 4 批 |
| [WESTRO_COPD_AUTHOR_SAMPLE](../../../partially_compatible/WESTRO_COPD_AUTHOR_SAMPLE/README.md) | 0 | 0 | 索引已有下载或适配记录 |
| [WOW_RESPIRATION](../../../partially_compatible/WOW_RESPIRATION/README.md) | 0 | 1 | 旧公开文件清单 |
| [github_1358907762](../../../partially_compatible/github_1358907762/README.md) | 0 | 9 | 旧公开文件清单 |
| [github_1359042545](../../../partially_compatible/github_1359042545/README.md) | 0 | 14 | 旧公开文件清单 |
| [GITHUB_peempat_homework-time-series-tutorial](../../../partially_compatible/GITHUB_peempat_homework-time-series-tutorial/README.md) | 46 | 0 | 早期文件下载回执 |
| [github_1192794757](../../../partially_compatible/github_1192794757/README.md) | 32 | 0 | 早期文件下载回执 |
| [hugcdn2014_oxi](../../../partially_compatible/hugcdn2014_oxi/README.md) | 1 | 1 | 早期下载 1 个文件路径，旧公开文件清单 |
| [isleeps_combined](../../../partially_compatible/isleeps_combined/README.md) | 201 | 187 | 早期下载 201 个文件路径，旧公开文件清单，公开第 3 批 |
| [neonatal_robin](../../../partially_compatible/neonatal_robin/README.md) | 1 | 76 | 早期下载 1 个文件路径，旧公开文件清单，公开第 2 批 |
| [pediatric_psg9](../../../partially_compatible/pediatric_psg9/README.md) | 1 | 27 | 早期下载 1 个文件路径，旧公开文件清单 |
| [respiration_insomnia](../../../partially_compatible/respiration_insomnia/README.md) | 11 | 234 | 早期下载 11 个文件路径，旧公开文件清单，公开第 2、3 批 |

完整作者母包、包内合格成员和项目生成的重采样、预测或适配材料分别计数。只有同一原件的字节数与 SHA-256 一致时才判为原件已迁。仅有作者入口、服务器回执或部分试读的来源保留其核查状态。
