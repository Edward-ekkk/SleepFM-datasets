# 嗅觉任务中的面罩气流记录（Zenodo 18791231）

## 原件下载

[图2A气流分析文件 data_fig2a.mat](<https://zenodo.org/records/18791231/files/data_fig2a.mat?download=1>)

作者针对清醒气味辨别任务发布的图源数据含两条面罩实测气流曲线，可研究吸气起点。缺整夜 PSG、胸腹、血氧和临床事件。

[发布方原始记录（可能需要浏览器打开）](<https://zenodo.org/records/18791231>) · [项目文件清单或核查记录](<ORIGINALS_SOURCE_DOWNLOAD.json>)

## 下载与恢复

本次归档包含含图 2A 两条面罩气流序列的 MAT 分析文件。文件名、字节数、SHA-256 和逐文件下载地址见[恢复清单](ORIGINALS_SOURCE_DOWNLOAD.json)。[GitHub Release](https://github.com/Edward-ekkk/SleepFM-datasets/releases/tag/originals-20261210-01)

在仓库根目录运行以下命令可将文件恢复到该来源的 `data/`。脚本逐文件核对大小和 SHA-256；GitHub 下载失败时会重试清单中的作者地址。

```shell
python dataset/scripts/fetch_source_originals.py dataset/partially_compatible/OLFACTORY_NASAL_AIRFLOW_18791231 --prefer-github
```

**部分符合。** 这份作者发布的图 2A 分析文件含两条连续气流波形，可用于检查吸气起点、任务内波形形态以及采样索引的读取。受试者清醒完成气味辨别任务。传感器是接在鼻口面罩上的 Hans Rudolph 气流计，信号直接进入 Neuralynx ATLAS。来源是 Northwestern 团队的论文及配套文件。[论文方法](https://pmc.ncbi.nlm.nih.gov/articles/PMC13330860/) · [作者发布](https://zenodo.org/records/18791231)

| 图 2A 中的任务记录 | 波形点数 | 按论文分析采样率换算的时长 | 空气 / 气味吸气起点 |
|---|---:|---:|---:|
| anosmic，无嗅觉组 | 432,640 | 865.280 秒 | 20 / 20 |
| normosmic，正常嗅觉组 | 445,824 | 891.648 秒 | 20 / 20 |

论文报告设备采样率为 2,000 Hz，分析采样率为 500 Hz。作者对气流序列去均值，并作 10 Hz 低通。图表 MAT 中保存的是分析波形，两条记录分别从各自的第一个样本计时。MAT 没有原始时间戳、采样率字段或物理标度。上表时长取自样本数除以论文分析采样率。作者脚本将空气和气味的吸气起点保存成 MATLAB 从 1 开始的样本索引。80 个起点逐个位于相应波形内，两种任务条件的起点互不重合。

本次核对一个完整 MAT（13,393,712 字节）和两份作者脚本。波形点均为有限值，两条完整向量的哈希不同。NEMAR nm001054 收录了同一研究。参与者跨来源身份和训练集去重待核。完整研究有 7 名参与者，当前读取范围限图 2A 的两条任务记录。文件缺胸腹双带、血氧、人工睡眠呼吸事件和分期，可用于临床事件监督的窗口为 0，当前 TimeBase 适配及训练准入为 0。面罩气流适合单独作为采集方式研究，同夜鼻压与热敏对照仍需其他来源。

可从 Zenodo 或 GitHub Release 下载此 MAT，按下方示例放到该来源文件夹的 `data/` 目录。文件体积为 13,393,712 字节，SHA256 为 `fe30def46c22e7b9862d41e7aea8b8c133e3bde8c4304ea470c687b147690f68`。[直接下载图 2A 的 MAT](https://zenodo.org/records/18791231/files/data_fig2a.mat?download=1) · [文件校验与预期位置](ORIGINALS_SOURCE_DOWNLOAD.json)

```python
from dataset.scripts.olfactory_airflow_reader import read_figure2a

records = read_figure2a("data/data_fig2a.mat")
flow = records["anosmic"].samples
odor_onsets = records["anosmic"].sniff_indices("odor")  # Python 的零基索引
```

来源许可为 CC BY 4.0。作者、版本 DOI、文件校验值及脚本依据见下载清单。[读取代码](../../scripts/olfactory_airflow_reader.py) · [原生读取核查](../../catalog/two_tier/round033/OLFACTORY_native_audit.json) · [下载清单](../../catalog/two_tier/round033/OLFACTORY_download_manifest.json)
