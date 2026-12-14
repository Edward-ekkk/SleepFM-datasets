# 外部数据核查与同次双气流对照

第 83 到 84 批共登记 7 个新来源。下载索引从 119 项增加到 125 项，其中 5 项为新来源，1 项为既有 Nox 设备演示包的登记更正。另 2 项临床研究只取得非目标附件，保留在已核查目录。原有 1,108 条质量候选中，本批修复 0 条。新增严格准入 0 夜。[第 83 批](../round083/README.md) · [本批计数](SUMMARY.json) · [下载索引](../../cloud_archive/downloads/source_links.md)

## 哪些记录可以比较同一次采集的鼻压与热敏

Nox A1s 的两份演示包都含鼻压、热敏、胸带、腹带、血氧及评分数据库。分别以鼻压或热敏作为气流输入，其他三路保持相同。按原始采样块和评分时钟检查，要求每个标记区间落在同一连续块内，所有样点有限，呼吸信号有变化，血氧在 (0, 100]。每个被读取的 ZIP 成员均核对大小及 CRC32。

| 厂商示例 | 标记所在表 | 人工键标记行 | 鼻压四路可读 | 热敏四路可读 | 同一区间两种选择均可读 |
|---|---|---:|---:|---:|---:|
| Mild | 常规表 | 152 | 152 | 152 | 152 |
| Severe | 临时表 | 245 | 245 | 245 | 245 |

这些数值衡量标记与原始信号的时间对应。临时表的最终采用情况、未标记时段的阴性含义、研究人群和临床评分者身份仍待核实。当前可用于检查读入与传感器切换，尚无模型性能或整夜 AHI 结论。[厂商原包](../../../partially_compatible/PRIMARY278_NOX_RESOURCE_DEMO/README.md) · [通道校验](nox_dual.json) · [复算代码](check_nox_dual.py)

## 支持站的另 5 组波形

6 个成人目录中有两个 PLM 目录四路波形相同。5 组中有 3 组带人工键呼吸标记。按数据库起点对齐，复用现有的 32 Hz 读取、80 秒输入和 10 秒目标规则。只在同一未删除评分版本中，目标区间 320 个采样时刻均被人工阳性覆盖才计入。未标记处保持未知。按各组的相同目标起点去重，跨版本不拼接标注。

| 波形组 | 至少一个版本为阳性的目标位置 | 全部未删除版本均为阳性 |
|---|---:|---:|
| PLM + Flow Limitation | 6 | 6 |
| Bruxism 1 | 42 | 0 |
| Apneic + Flow Limitation | 22 | 0 |
| 合计 | 70 | 6 |

仅适合核查阳性片段和版本差异。正式评分版本和全夜阴性覆盖仍不明确，无法计算特异度或整夜 AHI。[六个原始目录](../../../partially_compatible/NOX_PG_SUPPORT_EXAMPLES/README.md) · [各版本窗口统计](nox_positive_windows.json)

## DREAMS 的专家事件与睡眠分期

对照作者原始压缩包，12 份事件表和 12 份分期表均与归档 SHA-256 相符。分期按每 5 秒一项裁至 EDF 末端，12 夜合计 87.14 小时人工睡眠。4,058 条专家事件无精确重复或时间重叠，其中 17 条短于 10 秒。3,978 条起于睡眠，69 条起于清醒，11 条起于体动或未知。

沿用首尾各去 15 分钟、80 秒上下文、从第 40 秒起取 10 秒目标、步长 10 秒的规则，共有 35,205 个时间位置。4,007 条事件完整落在目标时段内，49 条完全落在外部，另有 2 条跨界。最终有效监督窗口还需要信号质量和标签覆盖检查。[来源与原件](../../../partially_compatible/DREAMS/README.md) · [逐夜核查](dreams_annotation_audit.json)

## 新来源的可用范围

| 来源及原件 | 本次结论 |
|---|---|
| [法国格勒诺布尔 HP2 肥胖成人双气流 PSG 临床表](../../../partially_compatible/GRENOBLE_HP2_OBESITY_PSG/README.md) | 可核对 AHI 和总睡眠时长分布。公开表缺四路原始波形和逐次人工标注。 |
| [深圳市人民医院 UMS 额贴与 Alice 6 同步 PSG](../../../partially_compatible/SHENZHEN_UMS_ALICE6/README.md) | 原始 UMS 数据需要申请。公开图表不能定位整夜波形与人工呼吸事件。 |
| [悉尼 Westmead 妇科肿瘤与乳腺肿瘤成人双气流 PSG](../../../partially_compatible/WESTMEAD_ONCOLOGY_PSG/README.md) | 作者明确记录同夜双气流，公开附件只说明治疗方案。 |
| [AirSense 10 治疗导出与无效血氧通道](../../../partially_compatible/AIRSENSE10_VIEWER_EXAMPLE/README.md) | 可用于测试无效血氧通道的识别。设备事件文件未证明经人工评分。 |
| [上海交大近红外与热成像呼吸监测](../../../partially_compatible/SHANGHAI_NIR_THERMAL_BREATHING/README.md) | 热成像观测口鼻区域，可作采集方法对照。未提供同夜鼻压、热敏气流导联、两条努力带、血氧和逐事件评分。 |
| [PulseOx 低频血氧仪读数样例](../../../partially_compatible/PULSEOX_LPOW_A340B_SAMPLE/README.md) | 可测试低采样率血氧解析。缺少气流、两条努力带和人工呼吸事件。 |

格勒诺布尔的两张表有 44 个相同的八字段组合，表内编号无法确认跨表身份。两张表的行数不能相加计算独立夜数。深圳 UMS 和 Westmead 的附件未提供目标研究的可用原始呼吸数据，列为已核查。已另行排除仅有论文 PDF 的 [SENSIPLUS](https://zenodo.org/records/18492031)。[三项研究的公开范围与附件哈希](clinical_attachments.json)

## 复算

在本目录执行，使用 Python 3.11 或更新版本。Nox 代码需要 requests、beautifulsoup4、NumPy 和项目读取器依赖。DREAMS 需要 requests、libarchive-c 和 libarchive。脚本输出汇总和校验值，厂商数据由其官网提供。

```sh
python check_nox_dual.py replay_dual.json
python read_legacy_nox_windows.py ../round083/nox_legacy_public.json ../../.. replay_positive.json
python audit_dreams_annotations.py ../../event2000/evidence/dreams_all12_unmodified_native_QC.json replay_dreams.json
```
