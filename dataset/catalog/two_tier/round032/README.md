# 第 32 轮　Sentec LuMon 分段采集

在已有的 EITprocessing 来源中补齐 Sentec 设备读取。四个原件对应两次健康志愿者采集，共 18,064 帧。按设备时钟计算的采样率约为 50.86 Hz。两次采集的分段间隔分别为 29.864757 秒和 12.602574 秒，读取时保留时间间隔。Dräger 和 Sentec 共核验十个原件。Sentec 的四份原件已在本地保存。GitHub LFS 配额已满，公开获取路径与 SHA-256 见[作者原件下载清单](../../../partially_compatible/EITPROCESSING_TEST_17423608/ORIGINALS_SOURCE_DOWNLOAD.json)。缺少 TimeBase 的四个同步通道和人工睡眠呼吸事件，本轮新增事件监督记录为 0。

原件采自 Erasmus MC 软件测试数据，由 Peter Somhorst 发布，许可为 CC BY 4.0。文件校验值、原始时间轴及读取示例见[数据集 README](../../../partially_compatible/EITPROCESSING_TEST_17423608/README.md)、[下载清单](SENTEC_download_manifest.json)和[全帧核验](SENTEC_native_audit.json)。

后续公开成人 PSG 检索、训练集去重复核、RespDB 原数据库及 Timpel 设备核查已列入[工作清单](../round033/WORKLIST.json)。

针对历史 1,108 条质量候选，本轮逐条核对了记录编号和信号哈希。可核实的分批回执覆盖 SHHS 主库 896 条候选、追加 SHHS 1,108 条、MESA/MrOS 128 条。各自比对的参照数量分别为 8,080、541、5,542。服务器当前连接未成功，归档后的完成量待核。详见[各批覆盖及缺项](../dedup_coverage_20261210.json)。
