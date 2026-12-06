# 当前长期目标：广泛收集，分成两类

持续搜集与睡眠呼吸及真实采集条件研究有关的数据来源，不限于 GitHub，覆盖论文附件、机构仓库和公开数据平台。保留此前因通道、标签、时长、质量、人群、时间对齐或访问条件不满足而排除的来源；分为完全符合当前 TimeBase 模型标准和部分符合两个目录。每个数据集/候选来源单独提供 README，记录来源、采集条件、通道、标签、时钟、原始记录数、有效时长和监督窗口、去重、读取方式、许可、现有用途与缺项。可合法公开取得且有明确研究用途的部分模态数据也允许抽样、下载和适配，不再只因未达到完整训练门槛而从目录丢弃。访问受限或资质未满足的来源保留元数据与原因，不绕过条件或再分发受限原件。完全符合类须逐记录完成四个实测通道、人工事件时间轴、完整性、质量/时长、实际模型读取及完整训练集去重的核验；既有训练门槛不降低。来源不等于原始夜，镜像、评分者、传感器版本和窗口不重复计样本；保留每一原始夜的状态。继续服务于冻结 TimeBase 在不同设备、气流传感器及真实缺损条件下的验证，按条件、来源和可评范围报告结果。2,000 条无需新申请即可下载的独立成人事件监督原始记录仍为次要严格目标，部分符合和仅线索不计入；新增采集、既有修复、归档恢复与严格准入分开统计。

[完全符合](../../fully_compatible/README.md) · [部分符合](../../partially_compatible/README.md) · [机器工作清单](WORKLIST.json)

## 已完成的恢复批次

[批次 001 下载与逐源结论](round001/README.md)：4 个既有来源取得原件，19 个来源现有数据或适配材料；严格新增 0、旧池修复 0。来源条目和短段不计入 2,000 夜。

## 连续执行规则

每完成一个批次保存证据、发布到 GitHub，随即领取下一项，不因“本轮完成”结束任务。单来源缺项时转查其他来源。原件按许可放入两类目录各数据集的 data 子目录，README 和逐文件校验值随数据更新。

## 下一批执行顺序

1. **BOAS**：Check physical calibration of remaining 17 dual-flow headers; select at most 3 new nights for a bounded download. Use human disconnect code 8 as a separate condition. No event truth inferred.

2. **DCSM**：Reuse already downloaded 255 EDF records; inspect at most 3 for partial-signal utility and update README. Do not download the 153 GB again.

3. **paper_and_institutional_supplements**：Find at most 10 sources across PhysioNet/OpenNeuro/Zenodo/Figshare/Mendeley/OSF/Dataverse; check existing IDs and manifests first. Prioritize paired sensors or measured dropout, with at most 3 original pilots/source.

SIM_APNOEA 和 CPAP_CIRCUM 等待新的原始时钟依据，不反复下载；代码/衍生物也仅在载荷改变时复查。每个新来源先看用途、许可和原始文件，再最多抽样 3 条，确认有价值后才扩量。

## 运行与发布状态

用户已经要求恢复，以上恢复批次已在本次会话实际执行。应用目标工具仍返回 paused，当前没有恢复/改目标正文接口，因此这里不声称后台自动引擎已经恢复。持久化队列已写入，后续从下一批继续；原模型准入门槛保持不变。

初始目录发布证据见 [PUBLICATION.json](PUBLICATION.json)；本批发布后回读证据单独记录在 round001，不能用旧回执代替本次发布。
