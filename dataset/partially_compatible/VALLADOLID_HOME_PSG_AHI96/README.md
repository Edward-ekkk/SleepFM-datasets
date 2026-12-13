# 巴利亚多利德居家双气流 PSG 与 96 人配对 AHI

## 原件下载

[下载补充工作簿 1（XLSX）](<https://pmc-oa-opendata.s3.amazonaws.com/PMC7093547.1/41598_2020_62223_MOESM1_ESM.xlsx>)

三个工作簿提供每人的参考 AHI 和作者估计。整夜双气流波形及逐事件评分未随表公开。

[补充工作簿 2](<https://pmc-oa-opendata.s3.amazonaws.com/PMC7093547.1/41598_2020_62223_MOESM2_ESM.xlsx>) · [补充工作簿 3](<https://pmc-oa-opendata.s3.amazonaws.com/PMC7093547.1/41598_2020_62223_MOESM3_ESM.xlsx>) · [发布方说明](<https://doi.org/10.1038/s41598-020-62223-4>)

**部分符合。** 同夜双气流、胸腹带和血氧有方法学证据，公开附件限于每人参考 AHI 和作者模型估计。

研究人员为成人在家安装 Embletta MPR 与 ST+。同一晚同步记录了鼻压、口部热敏气流、独立胸腹呼吸感应带和指脉氧。一位受训专家按 AASM 2012 规则人工评分。研究最终纳入 239 人，其中 143 人用于建模，96 人用于测试。[采集、评分和样本筛选](https://pmc.ncbi.nlm.nih.gov/articles/PMC7093547/)

三份附件含完全相同的 96 个测试 ID，按 ID 配对后每人的参考 AHI 均一致。三列估计值分别来自作者的血氧、鼻导管气流、血氧加鼻导管气流模型。可以比较这三种输入的整夜 AHI 估计误差。没有热敏单独估计列，也没有冻结 TimeBase 的输出。

论文报告 43 人因 PSG 信号质量不佳被排除，另有 17 人在自动预处理阶段被排除。公开表没有缺损的起止、传感器归属或人工事件时间戳。作者注明原始波形须申请，因此无法在这批表上运行四通道模型或验证热敏与鼻压的差异。

三张 XLSX 按 CC BY 4.0 原样保存。安装 openpyxl 后运行 `python read_ahi.py`；函数 `read_paired_ahi()` 返回一人一行，校验 ID 和参考值。[三个原表](data/) · [读取器](read_ahi.py) · [逐件下载、作者和校验值](ORIGINALS_SOURCE_DOWNLOAD.json)

可计入严格目标的新增原始夜为 0。公开材料无法用于与完整训练集的波形去重。[来源档案](metadata.json)
