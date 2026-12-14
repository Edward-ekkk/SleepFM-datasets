# DREAMS Apnea · 比利时睡眠呼吸暂停子集

## 原件下载

[DatabaseApnea.rar：12 夜 EDF 和专家呼吸事件](<https://zenodo.org/records/2650142/files/DatabaseApnea.rar?download=1>)

DREAMS 的 Apnea 子库含 12 夜四路实测信号及 4,058 条专家事件，鼻气流传感器类型未证实。作者列出 CC BY-NC-ND 3.0 条款。

[原发布许可](<https://zenodo.org/records/2650142/files/Dreams%20License.txt?download=1>) · [发布方原始记录（可能需要浏览器打开）](<https://zenodo.org/records/2650142>) · [项目文件清单或核查记录](<../../catalog/event2000/evidence/dreams_apnea_archive_inventory.json>)

**分类为部分符合。** 比利时沙勒罗瓦睡眠实验室以 MEDATEC Brainnet 设备整夜采集，由专家判读呼吸事件。以下数据只涵盖 Apnea 子集。[采集手册](https://zenodo.org/records/2650142/files/The%20DREAMS%20Databases%20and%20Assessment%20Algorithm.pdf?download=1#page=29)

**原始文件确认 12 夜均有四个实测通道和人工呼吸事件。** EDF 中的 `NAF1` 为鼻气流，`SAO2` 为血氧，`VTH`、`VAB` 分别为胸腹努力。作者手册的简表漏列血氧，气流传感器原理仍未核实。12 份不同 EDF 共记录 104.025 小时，包含 4,058 条专家事件，其中阻塞性暂停 2,079 条、混合性暂停 405 条、中枢性暂停 134 条、低通气 1,440 条。这是原始记录时长，尚未扣除低质量和未监督时段。[原始文件核查](../../catalog/event2000/evidence/dreams_all12_unmodified_native_QC.json) · [作者下载页](https://zenodo.org/records/2650142)

事件以每份 EDF 开头为零点，起始和持续时间均为秒，已核事件均在相应记录范围内。人工分期每 5 秒一项，其中 9 夜在末尾多一个分期值，不能据此将记录延长 5 秒。[时钟核查](../../catalog/event2000/evidence/dreams_native_time_definition_review.json)

**可用于定位呼吸带量程问题。** 胸带有 4 夜出现达到数字量程端点的采样，腹带有 3 夜，其中一夜腹带 55.02% 的采样处于端点；12 夜鼻气流均未观测到数字量程端点。此指标没有给出连续时段，也没有人工确认掉线原因。最终准入仍缺 TimeBase 窗口质控、训练库去重及项目现有处理与发布范围的核查。原件为 CC BY-NC-ND 3.0，当前公开提供证据、统计和作者原件入口。[汇总数据](../../catalog/two_tier/round058/dreams.json) · [许可记录](../../catalog/event2000/evidence/dreams_license_version_recheck.json)

[历史核查和来源证据](metadata.json) · [部分符合目录](../README.md)

## 胸腹带触顶影响多少个 80 秒区间

12 夜共有 35,205 个几何上完整的 80 秒窗口，其中 4,614 个至少在一条呼吸带出现量程端点，30,591 个两条带都未到端点。腹带端点比例最高的一夜为 55.02%。这一夜的 3,085 个窗口里，2,301 个至少有一半腹带采样在端点，其中 0 个整窗都在端点。

这些统计直接在 EDF 原始整数读数上计算，每 10 秒开始一个窗口，剔除首尾各 15 分钟。窗口互相重叠，数量不能换算为掉线时长。一次短促触顶与持续饱和的影响不同，设备端点本身也不能判定探头脱落。该分析没有生成训练波形或指定可用夜。[逐夜结果与复算代码](../../catalog/two_tier/round061/README.md)

## 12 夜专家事件与人工睡眠时长

12 份分期和 12 份专家事件表的 SHA-256 均与归档一致。按 5 秒人工分期裁至各自 EDF 末尾，累计睡眠 87.14 小时。4,058 条事件中有 3,978 条起于睡眠、69 条起于清醒、11 条起于体动或未知。17 条短于 10 秒，按原样保留。

按现行模型的时间范围，4,007 条事件完整落在目标时间内，49 条完全在外，2 条跨界。这里只核对标注和时间轴，波形质量筛选与最终准入仍待完成。[逐夜核对结果](../../catalog/two_tier/round084/dreams_annotation_audit.json) · [复算方法](../../catalog/two_tier/round084/README.md)
