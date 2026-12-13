# GUARDIAN phase 0 — measured thermal airflow, radar, ECG and heart sounds

## 原件下载

[11 人雷达生命体征及参考波形 ZIP](<https://ndownloader.figshare.com/files/17357702>)

265 段雷达与实测热敏气流等参考信号，另有心音及质量分级；缺整夜四通道和人工呼吸暂停时间。

[发布方原始记录（可能需要浏览器打开）](<https://figshare.com/articles/dataset/9691544>)

## 原件归档 · 2026-12-10 第二批

一个完整的原始 ZIP，含 11 名参与者的 265 段记录。本批收录 1 份不同内容，共 583,572,264 字节。此版本在出版方登记的 DOI 元数据中明确采用 CC BY 4.0，补全了早期 Figshare 接口缺失的许可字段。[版本许可记录](https://api.datacite.org/dois/10.6084/m9.figshare.9691544.v1)

署名为 Kilin Shi、Sven Schellenberger。原件保留来源许可。[原始发布](https://doi.org/10.6084/m9.figshare.9691544.v1) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

在仓库根目录运行 `python dataset/scripts/restore_release_originals.py --source FIGSHARE_RADAR_9691544 --output restored` 即可按原文件名下载并校验。[批次清单与恢复说明](../../catalog/cloud_archive/20261210/README.md)

<!-- public-original-files:start -->
### 逐文件下载

点击左列文件名即可单独下载。右列追溯到作者的原始发布；若标有 ZIP 名称，可在该包中按列出的路径找到同一文件。每件的完整 SHA-256 见[逐文件清单](../../catalog/cloud_archive/20261210/direct_files.json)。

1 个作者压缩包均能从 GitHub 单独下载，已匿名回读并核验大小和 SHA-256。[归档回执](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/originals-20261210-02/PUBLIC_READBACK.json)

| 原始文件名和下载链接 | 字节 | 作者发布 |
| --- | ---: | --- |
| [datasets_scidata_vsmdb.zip](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/originals-20261210-02/FIGSHARE_RADAR_9691544--datasets_scidata_vsmdb.zip) | 583,572,264 | [作者原文件](https://ndownloader.figshare.com/files/17357702) |
<!-- public-original-files:end -->

<!-- task-usability-current -->
**用途排查（2026-12-07）：其他模态/监护时序：辅助研究或读取诊断。**

按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：历史排除来源恢复：265段热敏气流与雷达已全点核查；500/2000Hz并存，16段心音长度不同，77段呼吸评级C

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

**部分符合：旧目录曾按缺完整PSG排除此来源。现已取得完整作者ZIP，11人的265段记录全部完成六路数值解码核对。包含77段作者评为低质量C的热敏气流，值得用于采集质量研究；不是265名受试者或265个睡眠夜。**

[官方Figshare](https://doi.org/10.6084/m9.figshare.9691544.v1) · [集合](https://doi.org/10.6084/m9.figshare.c.4633958.v1) · [论文](https://doi.org/10.1038/s41597-020-0390-1)。Kilin Shi、Sven Schellenberger等在德国FAU采集24GHz雷达、心电、电子听诊器心音与鼻部被动温敏气流，包含静息、改变位置、说话、运动后和主动屏气等条件。

| 项目 | 全库核查结果 |
|---|---|
| 原件完整性 | 583,572,264字节ZIP与官方MD5一致；265个MAT、265个配对ECG标注CSV及1个评级工作簿共531成员CRC全部通过，保存各成员SHA256；先试读的3段在完整包内哈希完全相同 |
| 数值解码 | 全265段×6路=1590个数组与独立MAT容器/数值解析逐点一致，全部数值有限；不等于没有噪声或故障 |
| 实际通道 | ecg_lead2、ecg_lead3、pcg_audio、radar_I、radar_Q、respiration；最后一项为温敏气流参考。没有SpO2或独立胸腹双带，不构成TimeBase四路 |
| 采样率 | 按文件Fs读取：36段500Hz、229段2000Hz。不能统一套用论文采集系统的2000Hz描述 |
| 时长 | 每段12.082–57.6秒，气流/心电/雷达名义时长合计3.72816小时；这是文件Fs计算的发布数组时长，没有独立逐点硬件时间戳 |
| 不等长 | 16段心音短于同段另外5路，最大相差11.314秒；保存全部原值，不截断其他通道、不补零、不推定缺失发生位置，心音同步需另核 |
| 人工质量评级 | 原表Breathing列有164个A、24个B、77个C，265行与MAT逐条匹配，保留工作表及单元格位置；不使用心音/雷达综合评级代替气流评级 |
| 标签边界 | 配对CSV是R峰和T波末端，不是呼吸事件。10种原始列头均保留；116个CSV共117个零位置值，含非首末行位置，其占位/索引定义未核清，不自动当作有效心搏 |
| 去重 | 六路整段联合哈希及同种信号完整值哈希均未发现精确重复；同人多条件仍按11人分组。跨库裁剪、人员和完整训练集去重未完成 |

作者已同步并裁去部分序列，因此这是作者发布的原件，不等于未处理ADC输出。物理电压/流量标定尚未独立核实，读取器保留原数值。A/B/C是整段主观可辨识质量，不是逐点掉线或削顶真值；主动屏气条件也不是人工睡眠apnea/hypopnea。

可用于热敏气流质量、真实活动条件及读取器稳健性研究。早期 Figshare 接口缺少许可，当时在研究缓存保留完整 ZIP，本目录记录证据和读取代码。该版本现已核对出版方登记的 CC BY 4.0 许可。严格准入、临床监督窗口和新模型推理为0。

```python
import zipfile
from dataset.scripts.guardian_native_reader import read_guardian_bytes
with zipfile.ZipFile('datasets_scidata_vsmdb.zip') as z:
    r = read_guardian_bytes(z.read(member_name), member_name)
# sampling_hz来自该MAT；pcg_alignment_requires_review保留不等长问题。
```

[原件位置与身份](ORIGINALS_LOCAL_ONLY.json) · [265段审计](../../catalog/two_tier/round022/GUARDIAN_full_release_audit.json) · [评级原单元格映射](../../catalog/two_tier/round022/GUARDIAN_quality_table_audit.json) · [ECG零位置复核](../../catalog/two_tier/round022/GUARDIAN_ECG_zero_position_review.json) · [读取器](../../scripts/guardian_native_reader.py) · [来源身份](metadata.json)

跨期去重补充：后续[phase1研究](../CLINICAL_RADAR_12186516/README.md)论文明确有2人与本期重叠，ID映射尚未解决；两期来源和记录可分别保留，但不能按11+30统计独立受试者。见[论文核对证据](../../catalog/two_tier/round023/CLINICAL_RADAR_paper_checks.json)。
