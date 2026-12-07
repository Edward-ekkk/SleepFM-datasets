# 当前长期目标：广泛收集，分成两类

持续搜集与睡眠呼吸及真实采集条件研究有关的数据来源，不限于 GitHub，覆盖论文附件、机构仓库和公开数据平台。保留此前因通道、标签、时长、质量、人群、时间对齐或访问条件不满足而排除的来源；分为完全符合当前 TimeBase 模型标准和部分符合两个目录。每个数据集/候选来源单独提供 README，记录来源、采集条件、通道、标签、时钟、原始记录数、有效时长和监督窗口、去重、读取方式、许可、现有用途与缺项。可合法公开取得且有明确研究用途的部分模态数据也允许抽样、下载和适配，不再只因未达到完整训练门槛而从目录丢弃。访问受限或资质未满足的来源保留元数据与原因，不绕过条件或再分发受限原件。完全符合类须逐记录完成四个实测通道、人工事件时间轴、完整性、质量/时长、实际模型读取及完整训练集去重的核验；既有训练门槛不降低。来源不等于原始夜，镜像、评分者、传感器版本和窗口不重复计样本；保留每一原始夜的状态。继续服务于冻结 TimeBase 在不同设备、气流传感器及真实缺损条件下的验证，按条件、来源和可评范围报告结果。2,000 条无需新申请即可下载的独立成人事件监督原始记录仍为次要严格目标，部分符合和仅线索不计入；新增采集、既有修复、归档恢复与严格准入分开统计。

[完全符合](../../fully_compatible/README.md) · [部分符合](../../partially_compatible/README.md) · [机器工作清单](WORKLIST.json)

## 已完成的恢复批次

[批次 001 下载与逐源结论](round001/README.md)：4 个既有来源取得原件，19 个来源现有数据或适配材料；严格新增 0、旧池修复 0。来源条目和短段不计入 2,000 夜。

## 连续执行规则

每完成一个批次保存证据、发布到 GitHub，随即领取下一项，不因“本轮完成”结束任务。单来源缺项时转查其他来源。原件按许可放入两类目录各数据集的 data 子目录，README 和逐文件校验值随数据更新。

## 当前执行顺序

最新已核批次：[round013](round013/README.md)。每个批次是检查点，不是停工点。

1. **WESTRO_COPD_AUTHOR_RELEASE**：Check actual author-linked EDF/NPY originals, anonymous access, channel and label semantics, and redistribution terms; paper alone says request but author README names downloads.
2. **DREEM_DOD**：Reuse prior 74-file schema audits and locate held originals for partial library restoration. No quartet/clinical-event claim from staging signals.
3. **VORTAL**：Retain partial relevance and official agreement evidence; no public files in institutional release, no bypass or repeated identical probe.
4. **SWALLOWING_THERMAL**：Inspect two small author supplements to distinguish protocols/summary tables from raw thermal respiration; do not count 95 described participants as downloaded waves.
5. **PRIMARY_REPOSITORY_SEARCH**：Continue paper attachments and institutional repositories; measured airway, effort and real acquisition limitations first.

## 运行与发布状态

2026-12-07 实查应用目标为空（get_goal 返回 null）。当前依照用户授权在本会话持续执行已接受的计划，持久化队列继续推进；没有创建新的应用长期目标或后台服务。

下载最多同时 2 项；每来源先按固定首/中/末抽样至多 3 条，再决定扩展。单来源失败合理重试一次后换源；预算包括原件、展开空间和 LFS 缓存，保留至少 1 GB 空闲。默认不新增模型推理。

新增采集、归档恢复、旧数据修复、严格准入和模型实验分别记录。每轮检查点发布后继续下一项；实际发布和匿名文件体回读见各轮回执，旧回执不代替新文件的验证。
