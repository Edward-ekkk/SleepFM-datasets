# Polysomnography Dataset for Sleep Analysis in Ischemic Stroke Patients

## [第 118 批核对](../../catalog/two_tier/round118/README.md)

重读 31 份既有窗口计划，确认 72,272 个监督窗口，其中 13,122 个阳性，按互不重叠的目标段计 200.76 小时。有 2 条涉及公开参考连续性缺口。另有 2 条只涉及此前的数值告警，详见[精度复核](../../catalog/two_tier/round115/README.md)。[逐条监督与缺口清单](../../catalog/two_tier/round118/candidates.csv)按公开序号列出。窗口核对不替代完整的去重和来源质控。 本批未新增严格准入记录。

## [第 116 批核对](../../catalog/two_tier/round116/README.md)

本来源 31 条历史候选对应 31 组同键对照。用原时钟核对 186 个片段，原检索与双精度检索均找回，每段至少两路呼吸信号绝对相关大于 0.995。这项对照只验证相同记录能否被识别。 本批未新增严格准入记录。

## [第 115 批核对](../../catalog/two_tier/round115/README.md)

作为查询端有 3 对告警，作为参考端有 8 对。其中 2 对是本研究不同记录键间的比较，两个方向的统计有交集。参考导联在告警片段中间 594 秒均为常值。这些位置需要原始采集和记录对应关系的进一步证据。 本批未新增严格准入记录。

## [第 114 批核对](../../catalog/two_tier/round114/README.md)

31 条历史候选合并核对后 27 条暂未见异常，4 条待核。序号 1095 触发反向胸带告警，1079 新增一对不同键告警。对既有全部告警另做全时移复核，尚未确认重复。 本批未新增严格准入记录。

## [第 113 批核对](../../catalog/two_tier/round113/README.md)

31 条历史候选的首轮比对完成。28 条暂未见异常，2 条参考侧连续性不足，1 条胸带长平段附近触发单路告警，尚未认定为重复。 本批未新增严格准入记录。

## [第 112 批核对](../../catalog/two_tier/round112/README.md)

31 条候选中先完成第 17 组的 20 条首轮核验。19 条暂未发现异常，1 条在 PSG-IPA 的参考端缺少可比信号。前 11 条仍在第 16 组等待核对。原窗口计划不变。 本批未新增严格准入记录。

## [第 111 批核对](../../catalog/two_tier/round111/README.md)

复查 31 份 EDF、93 路原生采样值、31 份四路输入和 31 份计划。原计划有 72,272 个有标签窗口。试算排除任何触及数字上下限的输入会损失 13,140 个，仅排除持续至少 1 秒的触顶段会损失 201 个。尚无证据把所有短触顶都归为设备削顶。模型和原计划不变。[逐条对照](../../catalog/two_tier/round111/impact.csv) · [读取程序](../../catalog/two_tier/round111/endpoint_audit.py) 本批未新增严格准入记录。

## [第 109 批复核](../../catalog/two_tier/round109/README.md)

在 24 条补充方法试验中，192,116 个时移原位置的参考端存在平直信号。固定时移并改用其他可比较起点后，均未触发告警。此项仅为方法试验。31 条作为正式查询的原始记录仍未纳入首轮已核计数。本批未新增严格准入记录。

## [第 108 批复核](../../catalog/two_tier/round108/README.md)

作为参考时与 MGH 的单路告警累计 2 对，包括 1 对新发现的反向相关。该片段双方腹带几乎全平。未按重复剔除。31 条 iSLEEPS 候选作为查询时仍待核对。本批没有新增严格准入记录。

## [第 107 批复核](../../catalog/two_tier/round107/README.md)

31 条候选作为查询时仍待核对。作为参考时，1 对与 MGH 比较出现腹带单路告警。对应片段几乎全平，避开原片段后未复现。保留复核标记。本次未新增严格准入记录。

## [第 105 批候选与去重复核](../../catalog/two_tier/round105/README.md)

原有技术清单登记 88 条，其中 31 条进入历史质量候选。按每窗中央 10 秒计，共 72,272 个已知监督窗口，含 13,122 个阳性窗口，合计 200.8 小时。最短一条有 17,980 秒有效监督。按历史登记取同夜热敏输入，同一记录其他气流版本没有增加例数。原始文件数与这一轮历史技术登记数分开统计。

这 31 条在三个历史训练参考范围均有完整批次回执。实际换用气流的复核结果见下方第 106 批。[历史批次覆盖](../../catalog/two_tier/round103/coverage.json) · [第 105 批分项进度](../../catalog/two_tier/round105/comparison_status.json) 本次严格新增 0 条。

## 原件下载

[iSLEEPS 原作者录制的整夜 EDF 示例](<https://ndownloader.figshare.com/files/55164521>)

100 个来源编号对应 100 份 EDF、100 份评分表，另有一份临床表；含鼻压和热敏，模型实验须按同一原夜去除别名。工作簿原件从作者取得。

[与此 EDF 同一编号的人工评分原表](<https://ndownloader.figshare.com/files/55164131>) · [v2 全部文件的作者索引（JSON 内的 download_url）](<https://api.figshare.com/v2/articles/29253068/versions/2>) · [发布方原始记录（可能需要浏览器打开）](<https://doi.org/10.6084/m9.figshare.29253068.v2>)

[逐个下载 100 份人工评分和 1 份临床描述工作簿](../../catalog/cloud_archive/downloads/athens_isleeps/isleeps_scores.md)。

[Figshare v2 逐文件入口](https://doi.org/10.6084/m9.figshare.29253068.v2) · [Zenodo 原发布](https://zenodo.org/records/14873844)。100 份 EDF 波形有 GitHub 镜像；评分和临床原表从作者处取得。

<!-- verified-originals-wave-3 -->
## 原件逐文件下载 · 第 3 批

100 个原始路径，对应 100 份不同内容，共 18,466,252,282 字节。所有下列 GitHub 地址都已完成匿名整件下载与 SHA-256 核验。

[逐文件校验回执](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/DIRECT_READBACK.json) · [带 SHA-256 的清单](../../catalog/cloud_archive/20261210/final_originals.json)

本批开放 100 份 EDF 波形。已核对所有 EDF 头及内嵌标注的去标识情况。每夜评分工作簿和临床总表在本库保留作者入口。

| 原文件 | 字节 | 作者发布 |
| --- | ---: | --- |
| [SN1.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN1.edf) | 244,803,814 | [来源](https://ndownloader.figshare.com/files/55164521) |
| [SN10.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN10.edf) | 156,948,832 | [来源](https://ndownloader.figshare.com/files/55164254) |
| [SN100.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN100.edf) | 162,081,216 | [来源](https://ndownloader.figshare.com/files/55164242) |
| [SN11.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN11.edf) | 157,659,904 | [来源](https://ndownloader.figshare.com/files/55164266) |
| [SN12.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN12.edf) | 179,466,912 | [来源](https://ndownloader.figshare.com/files/55164434) |
| [SN13.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN13.edf) | 272,702,528 | [来源](https://zenodo.org/api/records/14873844/files/SN13.edf/content) |
| [SN14.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN14.edf) | 161,554,048 | [来源](https://ndownloader.figshare.com/files/55164284) |
| [SN15.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN15.edf) | 169,844,640 | [来源](https://ndownloader.figshare.com/files/55164374) |
| [SN16.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN16.edf) | 169,791,616 | [来源](https://ndownloader.figshare.com/files/55164371) |
| [SN17.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN17.edf) | 346,456,128 | [来源](https://zenodo.org/api/records/14873844/files/SN17.edf/content) |
| [SN18.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN18.edf) | 115,883,104 | [来源](https://ndownloader.figshare.com/files/55164218) |
| [SN19.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN19.edf) | 165,166,208 | [来源](https://ndownloader.figshare.com/files/55164299) |
| [SN2.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN2.edf) | 381,510,484 | [来源](https://zenodo.org/api/records/14873844/files/SN2.edf/content) |
| [SN20.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN20.edf) | 148,606,912 | [来源](https://ndownloader.figshare.com/files/55164236) |
| [SN21.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN21.edf) | 177,003,456 | [来源](https://ndownloader.figshare.com/files/55164305) |
| [SN22.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN22.edf) | 192,260,160 | [来源](https://ndownloader.figshare.com/files/55164419) |
| [SN23.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN23.edf) | 182,271,264 | [来源](https://ndownloader.figshare.com/files/55164347) |
| [SN24.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN24.edf) | 168,281,664 | [来源](https://ndownloader.figshare.com/files/55164257) |
| [SN25.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN25.edf) | 199,521,888 | [来源](https://ndownloader.figshare.com/files/55164437) |
| [SN26.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN26.edf) | 174,205,536 | [来源](https://ndownloader.figshare.com/files/55164281) |
| [SN27.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN27.edf) | 173,851,456 | [来源](https://ndownloader.figshare.com/files/55164278) |
| [SN28.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN28.edf) | 169,844,640 | [来源](https://ndownloader.figshare.com/files/55164275) |
| [SN29.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN29.edf) | 186,104,736 | [来源](https://ndownloader.figshare.com/files/55164383) |
| [SN3.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN3.edf) | 161,757,248 | [来源](https://ndownloader.figshare.com/files/55164290) |
| [SN30.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN30.edf) | 192,002,880 | [来源](https://ndownloader.figshare.com/files/55164380) |
| [SN31.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN31.edf) | 201,168,480 | [来源](https://ndownloader.figshare.com/files/55164443) |
| [SN32.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN32.edf) | 195,476,160 | [来源](https://ndownloader.figshare.com/files/55164416) |
| [SN33.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN33.edf) | 179,235,360 | [来源](https://ndownloader.figshare.com/files/55164308) |
| [SN34.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN34.edf) | 183,930,720 | [来源](https://ndownloader.figshare.com/files/55164362) |
| [SN35.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN35.edf) | 175,041,696 | [来源](https://ndownloader.figshare.com/files/55164296) |
| [SN36.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN36.edf) | 151,822,176 | [来源](https://ndownloader.figshare.com/files/55164230) |
| [SN37.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN37.edf) | 91,039,776 | [来源](https://ndownloader.figshare.com/files/55164206) |
| [SN38.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN38.edf) | 184,644,672 | [来源](https://ndownloader.figshare.com/files/55164368) |
| [SN39.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN39.edf) | 190,793,664 | [来源](https://ndownloader.figshare.com/files/55164392) |
| [SN4.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN4.edf) | 154,639,840 | [来源](https://ndownloader.figshare.com/files/55164239) |
| [SN40.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN40.edf) | 196,961,952 | [来源](https://ndownloader.figshare.com/files/55164413) |
| [SN41.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN41.edf) | 170,468,544 | [来源](https://ndownloader.figshare.com/files/55164338) |
| [SN42.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN42.edf) | 179,402,592 | [来源](https://ndownloader.figshare.com/files/55164386) |
| [SN43.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN43.edf) | 198,814,368 | [来源](https://ndownloader.figshare.com/files/55164497) |
| [SN44.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN44.edf) | 183,332,544 | [来源](https://ndownloader.figshare.com/files/55164428) |
| [SN45.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN45.edf) | 204,474,528 | [来源](https://ndownloader.figshare.com/files/55164506) |
| [SN46.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN46.edf) | 169,960,416 | [来源](https://ndownloader.figshare.com/files/55164314) |
| [SN47.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN47.edf) | 195,881,376 | [来源](https://ndownloader.figshare.com/files/55164470) |
| [SN48.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN48.edf) | 178,592,160 | [来源](https://ndownloader.figshare.com/files/55164404) |
| [SN49.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN49.edf) | 220,586,688 | [来源](https://ndownloader.figshare.com/files/55164518) |
| [SN5.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN5.edf) | 124,998,240 | [来源](https://ndownloader.figshare.com/files/55164221) |
| [SN50.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN50.edf) | 186,902,304 | [来源](https://ndownloader.figshare.com/files/55164455) |
| [SN51.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN51.edf) | 206,166,144 | [来源](https://ndownloader.figshare.com/files/55164509) |
| [SN52.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN52.edf) | 158,762,304 | [来源](https://ndownloader.figshare.com/files/55164248) |
| [SN53.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN53.edf) | 173,864,640 | [来源](https://ndownloader.figshare.com/files/55164365) |
| [SN54.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN54.edf) | 170,938,080 | [来源](https://ndownloader.figshare.com/files/55164353) |
| [SN55.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN55.edf) | 165,914,688 | [来源](https://ndownloader.figshare.com/files/55164287) |
| [SN56.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN56.edf) | 183,859,968 | [来源](https://ndownloader.figshare.com/files/55164431) |
| [SN57.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN57.edf) | 199,779,168 | [来源](https://ndownloader.figshare.com/files/55164500) |
| [SN58.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN58.edf) | 167,953,632 | [来源](https://ndownloader.figshare.com/files/55164320) |
| [SN59.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN59.edf) | 185,757,408 | [来源](https://ndownloader.figshare.com/files/55164452) |
| [SN6.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN6.edf) | 168,478,784 | [来源](https://ndownloader.figshare.com/files/55164356) |
| [SN60.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN60.edf) | 190,266,240 | [来源](https://ndownloader.figshare.com/files/55164485) |
| [SN61.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN61.edf) | 227,346,720 | [来源](https://ndownloader.figshare.com/files/55164515) |
| [SN62.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN62.edf) | 160,904,160 | [来源](https://ndownloader.figshare.com/files/55164263) |
| [SN63.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN63.edf) | 202,216,896 | [来源](https://ndownloader.figshare.com/files/55164494) |
| [SN64.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN64.edf) | 196,859,040 | [来源](https://ndownloader.figshare.com/files/55164473) |
| [SN65.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN65.edf) | 181,370,784 | [来源](https://ndownloader.figshare.com/files/55164395) |
| [SN66.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN66.edf) | 180,528,192 | [来源](https://ndownloader.figshare.com/files/55164389) |
| [SN67.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN67.edf) | 183,467,616 | [来源](https://ndownloader.figshare.com/files/55164410) |
| [SN68.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN68.edf) | 185,815,296 | [来源](https://ndownloader.figshare.com/files/55164407) |
| [SN69.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN69.edf) | 194,530,656 | [来源](https://ndownloader.figshare.com/files/55164458) |
| [SN7.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN7.edf) | 164,644,512 | [来源](https://ndownloader.figshare.com/files/55164302) |
| [SN70.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN70.edf) | 160,833,408 | [来源](https://ndownloader.figshare.com/files/55164251) |
| [SN71.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN71.edf) | 189,848,160 | [来源](https://ndownloader.figshare.com/files/55164446) |
| [SN72.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN72.edf) | 208,996,224 | [来源](https://ndownloader.figshare.com/files/55164503) |
| [SN73.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN73.edf) | 163,766,400 | [来源](https://ndownloader.figshare.com/files/55164272) |
| [SN74.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN74.edf) | 198,113,280 | [来源](https://ndownloader.figshare.com/files/55164482) |
| [SN75.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN75.edf) | 225,095,520 | [来源](https://ndownloader.figshare.com/files/55164512) |
| [SN76.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN76.edf) | 160,775,520 | [来源](https://ndownloader.figshare.com/files/55164260) |
| [SN77.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN77.edf) | 173,928,960 | [来源](https://ndownloader.figshare.com/files/55164359) |
| [SN78.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN78.edf) | 206,809,344 | [来源](https://ndownloader.figshare.com/files/55164491) |
| [SN79.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN79.edf) | 168,924,864 | [来源](https://ndownloader.figshare.com/files/55164293) |
| [SN8.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN8.edf) | 179,433,280 | [来源](https://ndownloader.figshare.com/files/55164425) |
| [SN80.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN80.edf) | 192,035,040 | [来源](https://ndownloader.figshare.com/files/55164461) |
| [SN81.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN81.edf) | 197,322,144 | [来源](https://ndownloader.figshare.com/files/55164449) |
| [SN82.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN82.edf) | 192,260,160 | [来源](https://ndownloader.figshare.com/files/55164440) |
| [SN83.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN83.edf) | 214,238,304 | [来源](https://ndownloader.figshare.com/files/55164488) |
| [SN84.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN84.edf) | 207,857,760 | [来源](https://ndownloader.figshare.com/files/55164467) |
| [SN85.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN85.edf) | 166,313,472 | [来源](https://ndownloader.figshare.com/files/55164269) |
| [SN86.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN86.edf) | 186,574,272 | [来源](https://ndownloader.figshare.com/files/55164398) |
| [SN87.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN87.edf) | 212,315,136 | [来源](https://ndownloader.figshare.com/files/55164479) |
| [SN88.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN88.edf) | 174,777,984 | [来源](https://ndownloader.figshare.com/files/55164341) |
| [SN89.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN89.edf) | 146,054,336 | [来源](https://ndownloader.figshare.com/files/55164227) |
| [SN9.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN9.edf) | 129,620,320 | [来源](https://ndownloader.figshare.com/files/55164224) |
| [SN90.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN90.edf) | 190,092,576 | [来源](https://ndownloader.figshare.com/files/55164401) |
| [SN91.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN91.edf) | 175,247,520 | [来源](https://ndownloader.figshare.com/files/55164311) |
| [SN92.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN92.edf) | 175,916,448 | [来源](https://ndownloader.figshare.com/files/55164317) |
| [SN93.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN93.edf) | 200,255,136 | [来源](https://ndownloader.figshare.com/files/55164464) |
| [SN94.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN94.edf) | 208,571,712 | [来源](https://ndownloader.figshare.com/files/55164476) |
| [SN95.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN95.edf) | 180,341,664 | [来源](https://ndownloader.figshare.com/files/55164377) |
| [SN96.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN96.edf) | 162,422,112 | [来源](https://ndownloader.figshare.com/files/55164245) |
| [SN97.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN97.edf) | 177,543,744 | [来源](https://ndownloader.figshare.com/files/55164350) |
| [SN98.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN98.edf) | 187,326,816 | [来源](https://ndownloader.figshare.com/files/55164422) |
| [SN99.edf](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/verified-original-files-20261210-03/SN99.edf) | 175,466,208 | [来源](https://ndownloader.figshare.com/files/55164344) |

<!-- end-verified-originals-wave-3 -->

<!-- task-usability-current -->
**用途排查（2026-12-07）：成人四通道及人工事件对照：已有限定条件模型实验。**

卒中成人双气流事件比较；88条有双路输出，83条可按ID匹配官方AHI，镜像与SN28/SN15不新增夜。

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

归档：**部分符合／待核查**。本页保留此前的排除理由，不代表已经下载或能直接训练。

| 项目 | 当前记录 |
|---|---|
| 来源标识 | `isleeps_combined` |
| 条目类型 | `adapted_or_downloaded_dataset`；不是独立队列数量证明 |
| 尚缺条件 | 已有数据/适配材料，最终完整准入未通过；包含别名/重复发布，不能计新增记录 |
| 历史质量候选 | 31 条；不等于最终准入数量 |
| 当前最终准入 | 未通过完整终审，不计入 2,000 条严格目标 |
| 目录整理日期 | 2026-12-06；不是重新验证日期 |

## 来源与访问

- [来源入口 1](https://figshare.com/articles/dataset/iSLEEPS_Polysomnography_Dataset_for_Sleep_Analysis_in_Indian_Ischemic_Stroke_Patients/29253068/2)
- [来源入口 2](https://zenodo.org/doi/10.5281/zenodo.14873844)

许可与访问依据保存在 [metadata.json](metadata.json)。有入口或许可证名称不等于已经满足下载、培训或再分发条件。受限来源只保留说明及已有合法材料。

## 采集内容与目前用途

印度缺血性卒中患者 PSG；EDF 配专家 Excel 事件及分期。

**未完全符合的原因：**跨平台镜像不重复计；SN28 是 SN15 的别名。来源内各记录的时长和信号质量不同，历史 31 条质量候选仍待终审。

**可以研究的方向：**卒中人群外部评估、同夜气流传感器比较；按已核参考子集报告 AHI。

## 已有通道证据

| 模型输入 | 已核实的原始名称/类型 | 原生 Hz |
|---|---|---:|
| Flow | Flow Th（热敏） | 32 |
| SpO2 | SPO2 | 4 |
| Thor | Thorax / RIP Thorax | 32 |
| Abdo | Abdomen / RIP Abdomen | 32 |

这里只描述历史已核子集，不能推广到整个发布。模型始终是气流、SpO2、胸带、腹带四路；来源原生存储频率与统一重采样率不是一回事。

## 读取、时间轴、标签及去重

[逐来源详细说明与读取代码](../../experiment_ready/datasets/isleeps_combined/README.md)。旧文档中的历史准入数字须结合当前暂停状态解读。

训练完整门槛：32 Hz、80 秒四通道上下文、10 秒目标；至少 4 小时不重复有效监督、1,440 窗、输入覆盖 ≥80%、已知标签比例 ≥80%，并完成原件、时钟、模型读取和完整去重审查。专项外部评估可使用另外明确核验的子集，不能替代全库训练准入。

## 已有逐项结论

- **ALIAS_EXISTING_SOURCE_NOT_ADDITIONAL_RECORDS**：Primary DOI/source identifies an already reviewed cohort or existing baseline; alternate landing page or subset is not a new acquisition.
- **ALIAS_EXISTING_SOURCE_NOT_ADDITIONAL_RECORDS**：Primary DOI/source identifies an already reviewed cohort or existing baseline; alternate landing page or subset is not a new acquisition.

原始记录、别名依据、检查日期及证据文件路径均在 [metadata.json](metadata.json)；同一来源的镜像/版本不额外计原始夜。目录合并仅用于导航，并未完成波形或受试者去重。

## 后续处理

先明确本来源能支持的具体实验，再核对访问条件与文件清单。合法公开且有明确用途的部分模态数据也可抽样、适配并保留；只因缺少完整四通道或标签不再丢弃目录条目。已证实为重复、纯代码或无关资料的来源不反复下载。晋升完整类别必须附逐记录通过清单和完整证据。

[返回部分符合目录](../README.md) · [分类标准](../../catalog/two_tier/POLICY.md)

## 仓库中的实际文件

历史已发布文件现已按来源归入本目录的 `data/previous_publication/`，由 Git LFS 保存。原始文件与处理后的信号在路径和 [PAYLOADS.json](PAYLOADS.json) 中分别标明；同一内容继续复用原 LFS SHA256，不重复增加 sample。此次是归档位置整理，不代表重新通过波形质控或训练准入。旧路径保留以兼容历史读取器。

## 哪些质量候选有可追溯的 MESA/MrOS 历史去重结果

该来源的 31 夜都有历史去重回执。历史运行检查了 5,542 份 MESA/MrOS 参考，没有检出已确认的波形复用。我们逐份核对旧参考与当前计划的通道哈希、长度，并将候选的原始 EDF 身份对回现有登记。

进一步用当前公开的模型输入复查旧筛查选用的十分钟片段。同一夜同一起点只计一次，共 184 段，其中 161 段满足至少 99% 共同有效，四条通道的同位置波形均高度一致；每夜至少 2 段可核。另 23 段受现有质量掩码影响，未用于判断。旧筛查与当前统一模板流程使用不同规则，保留独立证据栏，当前严格准入没有增加。[比对方法、各库边界和逐记录结果](../../catalog/two_tier/round065/README.md)

## 2026-12-15 版本身份核对

[DataCite 关联记录](https://api.datacite.org/dois/10.5281/zenodo.14873844)将所登记的版本 10.5281/zenodo.14873844 标为 10.5281/zenodo.14873843 的一个版本。父 DOI 不单独计入新数据集或原始夜。[核查记录](../../catalog/two_tier/round087/discovery.json)

## [第 106 批复核](../../catalog/two_tier/round106/README.md)

训练实际换用热敏气流的 472 条均已复查，对 1,108 条历史候选共 522,976 对，未检出整段相同或达到复核阈值的峰。该范围含本来源进入历史候选的记录。公开来源之间仍有待核对照，继续保留在部分符合。 [不同记录键的单通道复核](<../../catalog/two_tier/round106/alerts.json>)
