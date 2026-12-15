# 第 86 批 · 气流、传感器脱落和原件可用性

2026 年 12 月 15 日新增 4 项临床研究说明，另取得 1 份设备样例。5 项均列入部分符合。新增可配对的四通道和人工事件 0 夜，既有记录修复 0 夜，归档恢复 0 夜，严格准入仍为 0/2,000。历史质量候选 1,108 条。

[本批统计](SUMMARY.json) · [来源、附件校验及检索记录](evidence.json) · [原件入口](../../cloud_archive/downloads/source_links.md) · [上一批](../round085/README.md)

## 哪些数据可以验证真实采集条件

| 来源 | 论文或文件能确认的内容 | 能否直接检验冻结模型 |
|---|---|---|
| [巴塞罗那 Somté 和 Embletta](../../../partially_compatible/BARCELONA_SOMTE_EMBLETTA_EXERCISE/README.md) | 两套方案均有同一次采集的鼻压、热敏、胸腹带和血氧，PSG 有人工判读 | 期刊压缩包只含 DOCX、PDF，缺原始信号与事件表 |
| [越南 SOHEW](../../../partially_compatible/VIETNAM_SOHEW_HSAT/README.md) | 358 次检查中 27 次技术失败，7 次鼻导管脱落 | 数据需要联系作者，无法定位故障时段 |
| [Miniscreen 与 WatchPAT](../../../partially_compatible/MINISCREEN_WATCHPAT_HOME/README.md) | 两夜分别测试，问卷报告传感器脱落的比例为 11/55 和 3/54 | 问卷不提供通道和起止时间，不能用作逐段真值 |
| [麦吉尔 Embletta Gold](../../../partially_compatible/MCGILL_PD_EMBLETTA_GOLD/README.md) | 具备鼻压、胸腹带、血氧和人工评分。首次技术失败率 27.0% 指整次记录所有通道无可用信号 | 公开附表仅为相关性分析，实验室与居家分夜 |
| [CPAP 导出样例](../../../partially_compatible/CPAP_EXPORT_INVALID_OXIMETRY/README.md) | 有连续气流，血氧通道 17,640 个值中有效 0 个 | 可测试无效值识别。无双努力带、有效血氧或已确认的人工事件 |

三个研究分别统计技术失败的原因、受试者自报脱落和整次记录失效。分母和定义不同，不能合并成一个掉线率。单个设备文件里全程无效的血氧也不能证明传感器在睡眠中脱落。

## 已登记来源

- [PAAWS](../../../partially_compatible/PAAWS/README.md) 报告 156 人共 282 夜。两处官方馆藏入口本次匿名访问都返回 HTTP 403，无法取得原件。优先保留作者修正过时间轴的版本，不建立公开镜像。
- [Dryad d45gs](../../../partially_compatible/DRYAD_D45GS/README.md) 的 20 条 Apnea-ECG 与 10 条 UCDDB 记录来自已登记数据。按发布说明去重，没有将 30 条派生记录计入新夜。

## 检索与文件复核

Europe PMC 的 8 组成功检索共返回 132 条元数据，优先按 DOI、缺失时按 PMCID 或标题合并后为 128 项。另检查 31 个 GitHub 项目路径，29 个能读到文件树，2 个返回 404。目录条目可能只是软件、测试数据、论文或重复发布。原始请求地址和核查范围见[检索记录](evidence.json)。

[设备样例](cpap.json)的 5 个 EDF 和 5 个配套文件均核对了 Git 文件对象、长度和 SHA-256。与[第 84 批](../round084/airsense.json)的样例没有相同文件。未做跨人排重或整夜事件评估。在本目录执行 `python check_edf.py replay.json` 可重新从固定提交下载并解析，依赖 requests 和 NumPy。复核只输出导联、文件级校验值、相对时间和设备标记数。
