# GUARDIAN phase 1 — clinical-setting radar and reference sensors

## 原件下载

[GUARDIAN 01 至 10 号被试原始雷达 ZIP](<https://ndownloader.figshare.com/files/22515785>)

作者发布清醒雷达与临床监测波形，项目核过 3 份原始 MAT，含胸阻抗等辅助测量，缺目标四通道和睡眠呼吸事件。

[Figshare 作者发布元数据](<https://api.figshare.com/v2/articles/12186516/versions/2>) · [发布方原始记录（可能需要浏览器打开）](<https://doi.org/10.6084/m9.figshare.12186516.v2>) · [项目文件清单或核查记录](<../../catalog/cloud_archive/20261210/direct_files.json>)

## 原件归档 · 2026-12-10 第二批

3 份原始 MAT 及 1 份配套工作表，来自清醒实验。本批收录 4 份不同内容，共 132,474,865 字节。此版本在出版方登记的 DOI 元数据中明确采用 CC BY 4.0，补全了早期 Figshare 接口缺失的许可字段。[版本许可记录](https://api.datacite.org/dois/10.6084/m9.figshare.12186516.v2)

署名为 Sven Schellenberger、Kilin Shi、Tobias Steigleder 等。原件保留来源许可。[原始发布](https://doi.org/10.6084/m9.figshare.12186516.v2) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

在仓库根目录运行 `python dataset/scripts/restore_release_originals.py --source CLINICAL_RADAR_12186516 --output restored` 即可按原文件名下载并校验。[批次清单与恢复说明](../../catalog/cloud_archive/20261210/README.md)

<!-- public-original-files:start -->
### 逐文件下载

点击左列文件名即可单独下载。右列追溯到作者的原始发布；若标有 ZIP 名称，可在该包中按列出的路径找到同一文件。每件的完整 SHA-256 见[逐文件清单](../../catalog/cloud_archive/20261210/direct_files.json)。

本来源 4 个原始路径已通过 GitHub 匿名整件回读和 SHA-256 核验。[逐文件回执](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/original-files-20261210-02/DIRECT_READBACK.json)

| 原始文件名和下载链接 | 字节 | 作者发布 |
| --- | ---: | --- |
| [additional_data.xlsx](https://raw.githubusercontent.com/Edward-ekkk/SleepFM-datasets/original-files-20261210-02/CLINICAL_RADAR_12186516/additional_data.xlsx) | 21,363 | [作者原文件](https://ndownloader.figshare.com/files/22515782) |
| [GDN0001_1_Resting.mat](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/original-files-20261210-02/GDN0001_1_Resting.mat) | 42,020,805 | [作者 ZIP · datasets_subject_01_to_10_scidata.zip](https://ndownloader.figshare.com/files/22515785) 内的 `GDN0001/GDN0001_1_Resting.mat` |
| [GDN0015_1_Resting.mat](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/original-files-20261210-02/GDN0015_1_Resting.mat) | 44,976,465 | [作者 ZIP · datasets_subject_11_to_20_scidata.zip](https://ndownloader.figshare.com/files/22516136) 内的 `GDN0015/GDN0015_1_Resting.mat` |
| [GDN0030_5_TiltDown.mat](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/original-files-20261210-02/GDN0030_5_TiltDown.mat) | 45,456,232 | [作者 ZIP · datasets_subject_21_to_30_scidata.zip](https://ndownloader.figshare.com/files/22521941) 内的 `GDN0030/GDN0030_5_TiltDown.mat` |
<!-- public-original-files:end -->

<!-- task-usability-current -->
**用途排查（2026-12-07）：其他模态/监护时序：辅助研究或读取诊断。**

按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：3条临床环境雷达/胸阻抗原件已核；缺TimeBase四路和睡眠事件；存在参数越界与ICG非有限值

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

**部分符合：已取得固定首／中／末3人的3条完整MAT，24路波形与独立数值解码逐点一致。记录为清醒实验，不是3个睡眠夜，不能直接输入TimeBase。**

[官方Figshare](https://doi.org/10.6084/m9.figshare.12186516.v2) · [论文](https://doi.org/10.1038/s41597-020-00629-5)。Sven Schellenberger等在Erlangen医院环境对30名健康成人进行静息、Valsalva、主动屏气及倾斜台实验，使用24GHz雷达和Task Force Monitor；医院环境不等于患者队列。

| 项目 | 实际核查结果 |
|---|---|
| 下载范围 | 三个ZIP目录合计135个MAT；全目录排序后选GDN0001静息、GDN0015静息、GDN0030倾斜下降。3个MAT合计132,453,502字节，均核成员CRC和SHA256；未下载其余132条，未核父ZIP全包MD5 |
| 通道 | radar_i、radar_q、ECG两路、血压、ICG、胸阻抗tfm_z0、模拟干预按钮；胸阻抗不是气流，也不是独立胸腹双带；没有SpO2 |
| 文件采样率 | 雷达／ECG／按钮2000Hz，ICG1000Hz，血压200Hz，胸阻抗100Hz；必须读取各文件fs字段 |
| 时长 | 三条雷达名义时长607.6、648.45、655.825秒，共0.53108小时；后两条不同通道名义时长最大相差0.020秒，保留各自长度 |
| 数值质量 | 24路完整解码一致；GDN0030的ICG含48个非有限值，其他23路全部有限。非有限值不填零，有限也不等于波形无伪影 |
| 参数 | GDN0001的参数为空，作者工作簿Measurement info!A3:B3明确说明；另外两条各33种参数，分别700和641个逐搏点，部分参数有NaN |
| 参数时间轴 | 最末参数分别650.825和657.422秒，超出相应雷达末端；3和2个越界点原样保留。不能按参数行号与波形相配或自动平移、截断 |
| 标注 | 干预通道是模拟按钮电压，未建立阈值/极性标注规则；主动屏气不是人工睡眠apnea/hypopnea，无临床监督窗口 |
| 去重 | 本次3条同名通道全值哈希没有精确重复；论文明确有2人与phase0重叠，但两期ID对应关系未解决。不能把30+11当作41名独立人；完整训练集去重未完成 |

作者在发布前已用同步序列估计重采样比例并校正延迟，因此发布的TFM采样率约为设备导出采样率的两倍。读取器不再重采样、不补齐末端，也不把规则生成的相对轴当作独立硬件时间戳；同步序列未随合并数据发布，无法在这里重新验证全部同步过程。作者给出雷达/ECG的mV、血压mmHg、阻抗ohm、ICG ohm/s和按钮V，物理标定未独立复核。

可用于阻抗／雷达跨设备读取、同步边界和原始缺值处理研究。缺少四个目标传感器与人工睡眠事件，严格准入0、新模型推理0。早期 Figshare 接口的许可字段为空，当时仅公布了定位清单、证据与读取器。精确版本的许可依据见本页第二批归档说明。

```python
from dataset.scripts.clinical_radar_native_reader import read_clinical_radar
r = read_clinical_radar('GDN0030_5_TiltDown.mat')
z0 = r['channels']['tfm_z0']  # values、sampling_hz、relative_seconds
# parameters和parameter_relative_seconds使用独立逐搏轴，不能直接拼到波形矩阵。
```

[原件位置](ORIGINALS_LOCAL_ONLY.json) · [逐记录审计](../../catalog/two_tier/round023/CLINICAL_RADAR_native_audit.json) · [三包目录](../../catalog/two_tier/round023/CLINICAL_RADAR_archive_inventory.json) · [跨期重叠与同步依据](../../catalog/two_tier/round023/CLINICAL_RADAR_paper_checks.json) · [辅助表核对](../../catalog/two_tier/round023/CLINICAL_RADAR_auxiliary_audit.json) · [读取器](../../scripts/clinical_radar_native_reader.py) · [来源身份](metadata.json)
