# 第 33 轮　放疗胸壁位移、清醒面罩气流与去重覆盖

本轮把两个来源的原件读到样本级。两者均可研究采集条件，成人睡眠呼吸事件监督记录新增 0 条。

| 来源 | 实际读取 | 可复查的采集现象 |
|---|---:|---|
| [RespDB](../../../partially_compatible/DC-2cab17f231dd/README.md) | 2,511 条胸壁位移，418 个库内人员 ID | 251 条 CBCT 记录的原始时间轴均约 15 Hz，作者 README 写 66 Hz。389 条放疗递送记录存在重复时间戳 |
| [嗅觉任务面罩气流](../../../partially_compatible/OLFACTORY_NASAL_AIRFLOW_18791231/README.md) | 两条图表配套波形、80 个吸气起点 | 作者使用覆盖鼻口的流量计面罩，按发布版 500 Hz 计共 29.28 分钟。参考标记来自清醒嗅觉任务 |

检查了十个论文或数据发布来源族，六个在原目录中已有记录。新增的四个条目中，面罩气流已完成读取。另三个来源的公开页面只支持登记元数据，各自的访问条件见 [NoseMic](../../../partially_compatible/NOSEMIC_18670626/README.md)、[NEMO](../../../partially_compatible/NEMO_OLFACTION_7636722/README.md)、[北京同仁 TAS](../../../partially_compatible/TONGREN_TAS_PHASE_2026/README.md) 和[逐源筛查回执](../round032/PRIMARY_SOURCE_SCREEN_20261210.json)。

历史候选对公共参考库的第二批仍有七对缺少足够长的连续有效信号。补充的分段相关性诊断最高为 0.09471，低于预筛阈值 0.95。第一批可核对 1,626/1,630 个参考视图。逐批证据与核对方法见[公共比对复核](PUBLIC_DEDUP_RECEIPT_FOLLOWUP.json)和[完整训练集覆盖回执](../dedup_coverage_20261210.json)。

GitHub LFS 配额已满。两个来源的 README 提供作者的原件下载地址、完整文件 SHA-256 和读取代码。下一轮继续核对[公开成人 PSG 与 Timpel 设备数据](../round034/WORKLIST.json)。
