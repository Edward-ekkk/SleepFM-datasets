# 开放午睡研究中的热敏气流，以及鼻压不可用时的替代测量

**新入库的伯明翰资料可用于分析热敏气流形态。** 20 人分别完成物体和场景两次实验，作者 OSF 公布 40 份处理后信号和 40 份配对标记。我们归档了全部 40 份标记以及最小的一份代表性信号文件：共 41 份，457,148,162 字节，每份的来源 SHA-256 和 GitHub 匿名下载结果一致。其余 39 份体积较大的多通道 MAT 逐一列有作者直链与哈希。[数据说明及读取器](../../../partially_compatible/BIRMINGHAM_NAP_THERMISTOR/README.md) · [下载这 41 份文件](https://github.com/Edward-ekkk/SleepFM-datasets/releases/tag/birmingham-nap-respiration-osf-d6yhb) · [原项目](https://doi.org/10.17605/OSF.IO/D6YHB)

40 次午睡共有 37,167 个算法吸气峰，适合作为呼吸相位参照；样例里包含的 397 个峰均能定位到真实的热敏数值。样例标称 200 Hz，原时间向量有 24 处跳变。逐采样点线性重建时间会累计相差 253.085 秒。读取器保留这些跳变，未将其标为设备掉线。该实验缺整夜四路和人工暂停、低通气标签，新增严格准入 0。[样例及全清单](../../../partially_compatible/BIRMINGHAM_NAP_THERMISTOR/sessions.json)

**另有一条旧线索已查清访问范围。** 西北大学的 6 人研究里 2 人因鼻气流不可用而换为呼吸带，作者确实描述了真实采集差异。该来源 Zenodo 仅开放元数据，无法匿名下载匹配原件。两项研究是不同人群、不同设备的记录，合并后也不构成同人同次的传感器对照。[西北大学来源卡](../../../partially_compatible/DC-44149f489ac3/README.md) · [发布方访问说明](https://zenodo.org/records/14207575)

检索中还核查了 ABOSA 的 Zenodo 文件清单，仅列一份软件安装程序，未列可独立下载的临床 EDF。未执行安装程序、未新增波形。临床试验和来源条目的数量均与严格夜数分开统计。[ABOSA 作者文件清单](https://zenodo.org/api/records/6198838)
