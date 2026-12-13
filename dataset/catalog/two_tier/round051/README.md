# MGH 官方训练分区的 994 条记录分别去了哪里

官方的训练分区公开 994 条 PSG，另有 989 条测试分区记录。项目的历史质量清单里有 978 条 MGH 候选。逐一对照官方索引、年龄表、原件 SHA-256 和历史质量登记后，994 条均有去向。[PhysioNet 数据说明](https://physionet.org/content/challenge-2018/1.0.0/) · [官方文件索引](https://physionet.org/files/challenge-2018/1.0.0/RECORDS) · [来源校验结果](source_audit.json)

| 官方训练分区 | 条数 | 本次核实的情况 |
|---|---:|---|
| 历史质量候选 | 978 | 年龄登记 18–90 岁。每条的波形、记录头、WFDB 事件文件和配套 MAT 标注的历史下载哈希均与本版官方 SHA-256 一致。978 份原始波形文件的哈希各不相同。 |
| 历史质量表暂缓 | 15 | 10 条仅因有效信号窗口比例不足，3 条仅因有效信号窗口中标签覆盖不足。另 2 条不足 4 小时且不足 1,440 个监督窗口，并分别在信号或标签覆盖上未达标。 |
| 两张历史质量表均未收录 | 1 | `tr07-0709` 的记录头列有 AIRFLOW，但从官方波形读出的 4,844,000 个气流值全部为零。约 6 小时 44 分钟整夜都缺有效气流。可用于测试模型输入质控，保留为真实缺损样本。 |

**训练监督。** 这 978 条夜的适配输入是 AIRFLOW、SaO2、CHEST、ABD。事件参考来自 WFDB 呼吸事件。962 条使用原有分期覆盖规则，16 条使用排除非目标呼吸事件的修订规则。历史清单中的有效监督时间为每夜 4.16–8.61 小时，中位数 6.58 小时，每夜有 1,497–3,101 个监督窗口。时长按不重复的 10 秒目标片段计。AIRFLOW 的传感器型号仍待确认，不能据此做鼻压与热敏的同夜比较。[逐条候选及监督时长](mgh_candidates.jsonl) · [冻结规则](../../../experiment_ready/training_ready_v2/POLICY.json)

**与训练集的去重。** 73 条 MGH 候选在已核验的 MESA/MrOS 两个批次中，每条对比 5,542 个参考视图，已核验回执中匹配峰为零。其余 905 条仍缺该范围的完成回执。清单按原计划的记录键排序映射回执，所覆盖的 128 条由 APSAA 31 条、OSASUD 24 条和 MGH 73 条组成。SHHS 主参考和公开库仍有未结项，本轮新增独立准入 0 条。[去重范围及原回执](../dedup_coverage_20261210.json) · [公开库未决项](../round033/PUBLIC_DEDUP_RECEIPT_FOLLOWUP.json)

**原件复核方式。** 978 条使用此前实际取得的文件哈希与官方总表交叉核对。只有两张历史表以外的这 1 条重新流式读取了完整波形，共 125,944,024 字节，SHA-256 与官方清单一致。数据支持“发布的原件中整路气流为零”，具体设备或采集环节的原因未知。[官方记录头](https://physionet.org/files/challenge-2018/1.0.0/training/tr07-0709/tr07-0709.hea) · [原始波形](https://physionet-open.s3.amazonaws.com/challenge-2018/1.0.0/training/tr07-0709/tr07-0709.mat) · [缺损复核结果](flat_airflow.json)

### 复现

下载 PhysioNet 的[年龄表](https://physionet.org/files/challenge-2018/1.0.0/age-sex.csv)和[文件校验表](https://physionet.org/files/challenge-2018/1.0.0/SHA256SUMS.txt)。从本目录运行以下命令。第一条只依赖 Python 标准库及本仓库公开登记表。第二条使用 NumPy 和 requests，并以流式方式读取原波形。

```sh
python audit_physionet.py ../../.. age-sex.csv SHA256SUMS.txt --rows mgh_reproduced.jsonl
python check_flat_airflow.py tr07-0709.hea SHA256SUMS.txt
```

### 欧洲机构库检索

在 EUDAT B2FIND、奥地利、克罗地亚、匈牙利、波兰和捷克的公开目录尝试本地语言与英文学术词，共 5 个目录通过对照查询。捷克接口未取得有效回执。B2FIND 的组合式漏掉了实际存在的条目，改用独立检索词并取完 `polysomnography` 与 `polysomnographie` 的命中，合并得到 8 个条目。高相关的瑞典女性 SHE 和男性 SHM 均有整夜检查，但发布方要求联系获取。波兰 RepOD 的两项睡眠呼吸暂停研究各只公开一份临床/生化 TAB 表。巴西唐氏综合征成人鼻压研究在 Mendeley 和 Figshare 已按同一队列登记。[逐查询结果与附件](catalogue_search.json) · [瑞典 SHE](https://researchdata.se/en/catalogue/dataset/ext0174-1) · [瑞典 SHM](https://researchdata.se/en/catalogue/dataset/ext0173-1) · [巴西来源与版本去重](../../../partially_compatible/FIGSHARE_9788903/README.md)
