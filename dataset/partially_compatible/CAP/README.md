# CAP Sleep Database

## 下载与恢复

本次归档包含SDB 亚组的 4 夜，共 4 个 EDF 和 4 个配对标注文件。文件名、字节数、SHA-256 和逐文件下载地址见[恢复清单](ORIGINALS_SOURCE_DOWNLOAD.json)。[GitHub Release](https://github.com/Edward-ekkk/SleepFM-datasets/releases/tag/originals-20261210-01)

在仓库根目录运行以下命令可将文件恢复到该来源的 `data/`。脚本逐文件核对大小和 SHA-256；GitHub 下载失败时会重试清单中的作者地址。

```shell
python dataset/scripts/fetch_source_originals.py dataset/partially_compatible/CAP --prefer-github
```

归档：**部分符合／待核查**。已取得并校验 SDB 亚组的 4 夜。完整模型训练准入仍待核实。

| 项目 | 当前记录 |
|---|---|
| 来源标识 | `CAP` |
| 条目类型 | `reviewed_source`；不是独立队列数量证明 |
| 尚缺条件 | 来源或模型适配证据未完成核查 |
| 历史质量候选 | 0 条；不等于最终准入数量 |
| 当前最终准入 | 未通过完整终审，不计入 2,000 条严格目标 |
| 目录整理日期 | 2026-12-06；不是重新验证日期 |

## 来源与访问

- [来源入口 1](https://physionet.org/content/capslpdb/1.0.0/)
- [来源入口 2](https://physionet.org/content/capslpdb/)

许可与访问依据保存在 [metadata.json](metadata.json)。有入口或许可证名称不等于已经满足下载、培训或再分发条件。受限来源只保留说明及已有合法材料。

## 通道、标签、时间轴和可用性

目前没有为本条目签发完整模型准入。四通道、事件起止、信号时钟、有效时长、读取代码和训练集去重分别按下面的已有核查记录判断；没有原文件证据的字段保持未核实。来源名称、论文样本量或元数据关键词不能代替验证。

可能用途需在取得并核查原件后确认；仅代码、论文、特征表或无关命中保留为搜索审计，不算已收集的原始数据。

## 已有逐项结论

- **HOLD_ALL108_ANNOTATIONS_SLEEP_STAGE_CAP_ONLY**：呼吸通道存在，完整暂停/低通气事件标注本轮未确认；临床亚型和旧分期规则需统一

原始记录、别名依据、检查日期及证据文件路径均在 [metadata.json](metadata.json)；同一来源的镜像/版本不额外计原始夜。目录合并仅用于导航，并未完成波形或受试者去重。

## 后续处理

先明确本来源能支持的具体实验，再核对访问条件与文件清单。合法公开且有明确用途的部分模态数据也可抽样、适配并保留；只因缺少完整四通道或标签不再丢弃目录条目。已证实为重复、纯代码或无关资料的来源不反复下载。晋升完整类别必须附逐记录通过清单和完整证据。

[返回部分符合目录](../README.md) · [分类标准](../../catalog/two_tier/POLICY.md)
