# 20 个改名的 PSG 文件是否增加了新记录

**荷兰 PSG-IPA 的 NEMAR 版本新增 0 夜。** 20 个文件全部改名、整文件哈希全部改变。流式读取全部 2,685,212,136 字节并核对镜像 SHA-256。将每份镜像最初的 256 字节换回官方 EDF 的固定头后，20 个重建结果逐一命中 PhysioNet 的整文件 SHA-256。差别仅在身份、记录和起始日期时间字段。数据区与各导联的定义均原样保留。这种情况仅比较文件名或整文件哈希都会漏掉重复。四组任务各 5 夜，人工呼吸评分任务只占其中 5 夜。[逐文件结果](psgipa_mirror.json) · [复核代码](check_psgipa_mirror.py) · [NEMAR 发布说明](https://data.nemar.org/nm001152/v1.0.2/README.md)

**七对未决波形比较中的六对，新增了不同采集年份的证据。** 公开参考库第二批 64 份 MGH 输入的派生文件身份与已登记的原件均能对应，每夜的 4 个原始文件散列都与作者一致。官方目录将 64 个波形文件均列于 2018 年 2 月 14 日，此日期是公开目录上的文件日期，不作受试者检查日期。荷兰对应的 20 份参考均属于海牙 HMC 2019 年临床采集池。因此 6 对 MGH/荷兰比较的两端在研究设计上属于不同采集夜。另 1 对 MGH/伊朗缺少同类年份证据，伊朗论文的 2019 年是发表年份。原先 7 对在某些时移没有连续十分钟双导联，仍按同一波形规则保留未决；现有结果没有恢复这 7 对各自的记录键，也没有核实跨队列人员身份。[来源绑定结果](bound_sources.json) · [复核代码](bind_public_sources.py) · [历史波形回执](../round033/PUBLIC_DEDUP_RECEIPT_FOLLOWUP.json) · [MGH 发布](https://archive.physionet.org/challenge/2018/) · [荷兰选取方法](https://physionet.org/content/psg-ipa/1.0.0/)

**一处可复现的公开文件截断。** 带状疱疹神经痛数据的 66 名参与者中有 59 份 PSG 文件与分期表。逐份比对 EDF 头声明、每秒字节数与公开对象大小，58 份长度吻合。一份声明 29,940 秒，实际仅有 6,191 个完整的一秒数据记录和一个不完整记录。该夜 998 个分期中有 792 个结束于最后一个完整记录之后。59 份文件均缺模型需要的呼吸四路，可用于测试读取器处理截断的能力，证据不能定位故障发生在设备、导出还是传输环节。[文件及分期结果](zoster_inventory.json) · [核查代码](check_openneuro_headers.py) · [数据入口](https://nemar.org/dataset/on007181)

| 新核查来源 | 已公开内容与用途 |
|---|---|
| [悉尼 Westmead 成人整夜 PSG](../../../partially_compatible/WESTMEAD_ORONASAL_PSG41/README.md) | 41 名成人，同夜鼻压和独立口、鼻热电偶。论文提供方法与示例，未找到免申请的整夜波形和配对呼吸事件。 |
| [冰岛儿童居家 PSG](../../../partially_compatible/ICELAND_EUROPREVALL_ORONASAL111/README.md) | 111 名儿童，20 份经人工标记口呼吸。采集了独立口鼻压力，伦理条件限制个体数据公开。 |
| [米兰 BreathWISE](../../../partially_compatible/BREATHWISE_MILAN/README.md) | 已取得 12 人、四种呼吸条件的清醒运动指标原表和读取代码。 |
| [弗里堡成人清醒实验](../../../partially_compatible/FRIBOURG_ORAL_NASAL_EEG/README.md) | 同一组人两次口鼻呼吸任务；Zenodo 公开代码，原始信号需索取。 |

新增公开资料 1 份，新增独立成人事件监督夜 0，当前完全符合目录 0 夜。数目不包含镜像、运动条件、分期行或受限研究论文中的人数。

```sh
python check_psgipa_mirror.py psgipa_mirror.json
python check_openneuro_headers.py zoster_inventory.json
python bind_public_sources.py FROZEN_PUBLIC_COMPARISON_PLAN DATASET_DIRECTORY bound_sources.json
```

前两个脚本只需公开网络和 Python requests。第三个还需原有冻结比较计划。它只输出公开队列的记录编号与来源校验结果。
