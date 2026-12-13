# MARSH — respiratory signal repository

## 原件下载

[MARSH.rar 呼吸信号完整原包](<https://zenodo.org/records/3673924/files/MARSH.rar?download=1>)

29 条记录含鼻部热敏气流、阻抗呼吸、PPG、ECG 及配套材料；缺模型的胸腹双带和 SpO₂，峰值标志不是临床呼吸事件。

[发布方原始记录（可能需要浏览器打开）](<https://zenodo.org/records/3673924>) · [项目文件清单或核查记录](<PAYLOADS.json>)

## 原件归档 · 2026-12-10 第二批

一个作者发布的 MARSH.rar 原始压缩包，保留原成员结构。本批收录 1 份不同内容，共 142,835,384 字节。

署名为 Mikko Pirhonen、Antti Vehkaoja。原件保留来源许可。[原始发布](https://doi.org/10.5281/zenodo.3673924) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

在仓库根目录运行 `python dataset/scripts/restore_release_originals.py --source DC-f010c851ca7e --output restored` 即可按原文件名下载并校验。[批次清单与恢复说明](../../catalog/cloud_archive/20261210/README.md)

<!-- public-original-files:start -->
### 逐文件下载

点击左列文件名即可单独下载。右列追溯到作者的原始发布；若标有 ZIP 名称，可在该包中按列出的路径找到同一文件。每件的完整 SHA-256 见[逐文件清单](../../catalog/cloud_archive/20261210/direct_files.json)。

1 个作者压缩包均能从 GitHub 单独下载，已匿名回读并核验大小和 SHA-256。[归档回执](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/originals-20261210-02/PUBLIC_READBACK.json)

| 原始文件名和下载链接 | 字节 | 作者发布 |
| --- | ---: | --- |
| [MARSH.rar](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/originals-20261210-02/DC-f010c851ca7e--MARSH.rar) | 142,835,384 | [作者原文件](https://zenodo.org/api/records/3673924/files/MARSH.rar/content) |
<!-- public-original-files:end -->

<!-- task-usability-current -->
**用途排查（2026-12-07）：其他模态/监护时序：辅助研究或读取诊断。**

29条热敏/阻抗等波形可用于单模态读取；峰值标记的时间基准HOLD，不直接计算受监督呼吸率性能。

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

**部分符合：29 个来源记录、233 个波形及配套原件全部下载核验；有真实热敏气流，缺模型要求的 SpO2/胸腹带及人工呼吸事件，峰值标注的时钟存在待核问题。**

[Zenodo 原件](https://zenodo.org/records/3673924) · DOI 10.5281/zenodo.3673924 · [Tampere University 论文入口](https://researchportal.tuni.fi/en/publications/fusion-enhancement-for-tracking-of-respiratory-rate-through-intri/)。Mikko Pirhonen、Antti Vehkaoja，CC-BY-4.0，无需申请。

| 项目 | 实际核查 |
|---|---|
| 采集用途 | 健康年轻成人的呼吸率研究，包含不同呼吸频率；不是整夜睡眠呼吸暂停队列 |
| 下载完整性 | 官方 MARSH.rar 142,835,384 字节，发布者 MD5 和本地 SHA256 核验；233 个数据/说明文件均已提取并逐文件记录 SHA256 |
| 原生模态 | ECG、阻抗呼吸 IP、面罩热敏 NASAL、PPG；四种信号不等于模型所需的气流、SpO2、胸带、腹带 |
| 记录单位 | 29 个四位来源 ID，全部四路数组可读且值有限；同一来源的模态和标注不增加记录数 |
| 采样说明 | 论文报告 IP 250 Hz、PPG 500 Hz；MAT 本身没有频率或时间向量，本轮没有充分证据为 ECG/NASAL 的原生率和标注时基赋值 |
| 参考时长 | 按论文 PPG 频率计算，记录名义时长 448.762–1011.148 秒；不是睡眠时长或有效事件监督时长 |
| 标签 | ECG R 峰、IP/NASAL 呼吸峰位置；IP 参考峰在论文中描述为算法识别后人工修正，不是 apnea/hypopnea 起止 |

## 标注与时钟限制

20/29 个 ECG 标记表存在超过对应 ECG 数组长度的值，按 0 或 1 起始索引检查均不能全部落在波形内。0005、2655、5757 的 IP 标记以及 0048 的 NASAL 标记有不递增项，读取器原样保留，不静默排序、去重或截断。

27 个记录的 NASAL 标记最大位置接近 IP 数组长度，8000 和 8722 则接近约四倍长度；这提示不同标注时基，但仅凭比值不能证明正确转换。所有标注到秒的换算保持 HOLD，不统一除以某个频率，也不通过改标签来凑有效监督。

29 个完整四路数值组合没有精确重复；不代表已排除同人、裁剪/时移或完整训练集重叠。当前用途为原生热敏/阻抗/PPG 信号研究；事件监督窗口、严格训练夜新增均为 0，没有运行 TimeBase 或 AHI 评估。

## 文件与读取

所有原件在 data/，Git LFS 保存内容；[逐文件清单](PAYLOADS.json)。

```python
from dataset.scripts.marsh_native_reader import read_marsh_native
r = read_marsh_native('dataset/partially_compatible/DC-f010c851ca7e/data', '0005')
thermal = r['signals']['NASAL']
# source_peak_positions 原样返回；annotation_time_seconds 为 None。
# 不拼成模型四通道，不自动对齐不同长度的通道。
```

[29 条逐条核查](../../catalog/two_tier/round009/MARSH_native_audit.json) · [读取异常保留验证](../../catalog/two_tier/round009/MARSH_reader_checks.json) · [官方获取回执](../../catalog/two_tier/round009/MARSH_download_manifest.json) · [来源身份](metadata.json)
