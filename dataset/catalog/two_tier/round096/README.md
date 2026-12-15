# 第 96 批 | 夜间心电、间歇采样和模体噪声

**本批 30 个 DOI 全部来自历史线索，3 项补入公开文件，新增来源 0 项，修复 0 条，严格准入 0 条。** 没有一项同时提供成人同夜实测气流、胸腹双带、连续血氧和人工逐事件评分。未重新计算模型性能。

## 有哪些材料可以做对照

| 研究 | 可以复核的内容 | 使用边界 |
|---|---|---|
| [自然睡眠床载信号](../../../partially_compatible/DC-0edbd6d9504f/README.md) | 46 组文件。编号 01 的 BCG 和心电首时刻相同，采样步长分别为 8 和 5 毫秒。两张心搏表共 70,130 行 | 仅核对波形开头以及两张完整心搏表，不能确认全夜时钟漂移或呼吸事件 |
| [Biostrap 可穿戴设备](../../../partially_compatible/DC-d3296ce1ac3b/README.md) | 两张光电表各分为 265 段。264 次相邻段首间隔中分别有 259 和 253 次接近 120 秒。第二表有 4,397 行缺红光或红外值 | 规律间隔和表内缺值分开报告，不能直接断定设备故障。汇总血氧有 6 个零值 |
| [Abches 呼吸记录](../../../partially_compatible/DC-9f45c8a0fef4/README.md) | 10 条实测呼吸曲线各有 10,000 点，名义间隔 0.03 秒。模体的两个版本仅在 13.68 秒处不同 | 志愿者数据约五分钟，模体噪声为人工加入，均不计作原始睡眠夜 |

编号 01 和 46 的心搏表各有一次跨午夜换日。排除首行和缺失的 RR 值后，69,693 个可比较的 RR 间隔全部与时间戳差相符，允许误差 1 毫秒。Biostrap 两张表有 495,165 个完全一致的时间戳，但没有任何一对的红光和红外两列同时相等。对齐的时钟不足以证明文件重复，也不能据此判断参与者人数。

## 逐项结果

核查了[第 95 批待查表](../round095/datacite_queue.json)的前 30 项。全部读取 DataCite 注册信息，12 项另查到版本目录响应，其中包括空目录。优先使用可匿名下载的发布方链接。版本目录受限或未响应时保留说明，不以单次请求推断全站访问状态。

| 来源说明与入口 | 筛选结果 |
|---|---|
| [1 · 10.13026/c2c30j](../../../partially_compatible/DC-745c091ccf24/README.md) | Sleep-EDF 旧版本，发布者标为过时，按上游队列归并。 |
| [2 · 10.13026/nmwb-6h34](../../../partially_compatible/DC-1bc7dce3223f/README.md) | MIMIC-III 重症监护的 PPG 片段，未确认睡眠呼吸逐事件标签。 |
| [3 · 10.13140/rg.2.2.16848.84485](../../../partially_compatible/DC-9bc872962675/README.md) | 题名指向 Sleep-EDF 1.0.0，不能作为独立新增采集。 |
| [4 · 10.14457/mu.the.2012.165](../../../partially_compatible/DC-8943bad0d63b/README.md) | 早产儿的音乐干预、血氧和睡眠时长研究，人群不符合成人要求。 |
| [5 · 10.15154/1519256](../../../partially_compatible/DC-cf49bbea1dd4/README.md) | 习惯性打鼾与儿童认知研究，人群和标签粒度不符。 |
| [6 · 10.18130/v3/sasyhe](../../../partially_compatible/DC-f7944f772a94/README.md) | 极早产婴儿血氧与心率预测，仓库列出建模表。 |
| [7 · 10.18742/rdm01-23](../../../partially_compatible/DC-6f04706f51cb/README.md) | 呼吸调制的模拟 ECG 和 PPG，可用于算法演示，不计真实病例。 |
| [8 · 10.18745/uhra.herts.ac.uk.00026351](../../../partially_compatible/DC-9a6c1b63bb20/README.md) | 游泳运动员睡眠与上呼吸道症状随访，未发现逐夜呼吸事件标注。 |
| [9 · 10.21227/6d4b-st27](../../../partially_compatible/DC-0e5ecc4203f7/README.md) | 实验室和户外活动时潮气量、分钟通气量等可穿戴指标，缺夜间 PSG。 |
| [10 · 10.21227/70mp-7d49](../../../partially_compatible/DC-e5e86cfab132/README.md) | 雷达和 RGB 视频配合 ECG 与呼吸带，任务为休息、运动后及引导呼吸。 |
| [11 · 10.21227/77fw-b567](../../../partially_compatible/DC-1959c0044f1b/README.md) | 自然睡眠时的枕式 BCG 和心电，人工标记为心搏 J 峰。 |
| [12 · 10.21227/s3p1-xe43](../../../partially_compatible/DC-1dc13c931b1d/README.md) | 床上 BCG、心电、光电与血压研究，未明确同步气流和呼吸事件。 |
| [13 · 10.21227/v3qn-0956](../../../partially_compatible/DC-1277b5eebb88/README.md) | 眨眼检测输出取自 Sleep-EDF 和 GazeBase，原始数据不随附。 |
| [14 · 10.21979/n9/titsxu](../../../partially_compatible/DC-8a32fac74f3a/README.md) | Sleep-EDF 预处理文件，发布用于时序学习，未新增采集。 |
| [15 · 10.48577/jpl.enrk25](../../../partially_compatible/DC-6d2fdb954809/README.md) | 欧亚大陆生态系统呼吸观测，检索词命中非人体研究。 |
| [16 · 10.5281/zenodo.10559512](../../../partially_compatible/DC-03ab15584149/README.md) | 体位性心动过速的心血管和脑血管调节研究，未见可配对原件。 |
| [17 · 10.5281/zenodo.18772019](../../../partially_compatible/DC-d2f9bff73ae1/README.md) | 新冠康复者的仰卧与站立对照，可研究呼吸与心血管调节，未见睡眠事件。 |
| [18 · 10.5281/zenodo.20095661](../../../partially_compatible/DC-5218d39ccd41/README.md) | 白噪声设备评测，未确认提供可分析的信号。 |
| [19 · 10.5281/zenodo.22851211](../../../partially_compatible/DC-cb8bd142f66b/README.md) | 化痰和打鼾的科普资料，未确认提供实测波形。 |
| [20 · 10.5281/zenodo.5047418](../../../partially_compatible/DC-d3296ce1ac3b/README.md) | 间歇 PPG、加速度和汇总血氧可以用于检验缺值与时钟，未见人工呼吸事件。 |
| [21 · 10.5281/zenodo.5747200](../../../partially_compatible/DC-7aa604a3089b/README.md) | 帕金森病患者的运动不耐受和血氧下降，任务不符合整夜呼吸事件研究。 |
| [22 · 10.6084/m9.figshare.19823473.v2](../../../partially_compatible/DC-8ae2b60b0d01/README.md) | NHANES 打鼾和胰岛素分析，附件为统计表。 |
| [23 · 10.6084/m9.figshare.20021868.v1](../../../partially_compatible/DC-1c7f5f624985/README.md) | 儿童口呼吸的多专业评估，未达到成人要求。 |
| [24 · 10.6084/m9.figshare.25633857.v1](../../../partially_compatible/DC-6029b03c66b6/README.md) | Sleep-EDFx 分期汇总，不能据此恢复呼吸标注。 |
| [25 · 10.6084/m9.figshare.28643153.v1](../../../partially_compatible/DC-0edbd6d9504f/README.md) | 自然睡眠中的 BCG、心电和心搏表可复核跨午夜对齐，未见独立呼吸信号和事件。 |
| [26 · 10.6084/m9.figshare.34618728.v2](../../../partially_compatible/DC-d9b6dfd64a39/README.md) | 神经肌肉疾病呼吸模式的范围综述，未见连续采集资料。 |
| [27 · 10.6084/m9.figshare.6290924.v1](../../../partially_compatible/DC-9f45c8a0fef4/README.md) | 呼吸监测含十名健康志愿者和动态模体，适合单通道短时验证。 |
| [28 · 10.6084/m9.figshare.7304480.v1](../../../partially_compatible/DC-3af5eb7d1d20/README.md) | 呼吸相位用于电刺激同步，附件为六幅插图和两份表格，未见人工暂停或低通气标注。 |
| [29 · 10.7910/dvn/znajkt](../../../partially_compatible/DC-ec15b93be681/README.md) | 眨眼检测派生与复现文件，作者说明不附 Sleep-EDF 或 GazeBase 原件。 |
| [30 · 10.7924/r4h41tp1v](../../../partially_compatible/DC-1cbd3ffa6279/README.md) | 全脸浮潜面罩测试，设备实验与目标睡眠条件不同。 |

## 复核

在此目录运行下方命令，需安装 numpy 和 requests。完整文件核对发布者 MD5、文件长度和 SHA-256。两个大文件仅请求前 32 KiB 并核对片段 SHA-256。脚本只读取文件，不运行下载的程序。保留作者的外部入口，未重新发布含账号字段的设备文件。

    python read_samples.py WORK

[检索依据](sources.json) · [文件核对](receipts.json) · [统计](checks.json) · [BCG 目录](bcg_manifest.json) · [读取程序](read_samples.py) · [余下线索](datacite_queue.json) · [进度](SUMMARY.json) · [长期任务](../WORKLIST.md)
