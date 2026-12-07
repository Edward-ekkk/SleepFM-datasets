# Respiration shapes response speed and accuracy with a systematic time lag

**部分符合、仅元数据已核；本轮文件下载被站点拒绝，不能写成已取得热敏原始波形。**

[Dryad 数据页](https://datadryad.org/dataset/doi:10.5061/dryad.4mw6m90mz) · [论文](https://doi.org/10.1098/rspb.2024.2566)。官方元数据为 CC0，最新核对版本 346505（v6），20 个文件约 424.8 MB。

论文采用面罩内热敏电阻与 BioSemi 采集，属于清醒行为实验。来源 README 描述的是复现实验的处理后 trial/phase 数据，不能根据论文设备清单推断 MAT 包里含连续原始热敏波形。12 个实验的参与人数不可直接累计为独立睡眠夜。

计划固定读取 README、代码及 Dataset_1/7/12 三个小 MAT。实际官方 API 文件路由返回 401，公开页面文件下载路由返回 403，因此没有取得这些文件；约 374 MB 的 Alignment_data 是对齐及替代统计材料，未盲目下载。保留访问回执后切换来源，不重复耗时尝试同一路由。

缺四通道、人工睡眠呼吸事件及原始文件验证。当前可用于追溯热敏采集文献，尚不能用于波形实验。新增原始记录、有效事件时长、监督窗口和严格准入均为 0；未做训练集波形去重。只有公开下载路径恢复或有新原始发布证据时再打开下载任务。

[官方元数据](../../catalog/two_tier/round008/DRYAD_THERMISTOR_primary.json) · [版本/文件清单](../../catalog/two_tier/round008/DRYAD_THERMISTOR_files.json) · [下载回执](../../catalog/two_tier/round008/DRYAD_download_manifest.json) · [来源身份](metadata.json)
