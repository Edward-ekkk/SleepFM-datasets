# PAAWS 居家睡眠队列

作者的两个官方集合分别对应第一批 29 夜和第二批新增 253 夜。本次两个入口均返回 HTTP 403。作者解释机构库会限流，并禁止公开镜像原始文件。后续若原入口恢复，优先读取第一批 v1.4、第二批 v1.3 或作者后续修订版本，早期 EDF 的时长和事件对时均有过修正。[版本与许可](https://www.paawsstudy.org/data.html) · [两处入口实测](../../catalog/two_tier/round054/source_checks.json)

**官方发布 156 人、282 夜。** 代码本确认 Nox A1 记录鼻压、胸部 RIP、腹部 RIP 和 SpO₂。“Cannula Flow”由鼻压计算，“RIP Flow”由胸腹带计算。研究这批数据中的气流采集条件时，应将气流归为鼻压来源。作者未列出独立热敏通道。[研究发布](https://www.paawsstudy.org/data.html) · [代码本表 13–15](https://docs.google.com/document/d/1oJIXT5HGtopxDnHx2rU654WnPld_AC2BDyzJ8nILFDs/edit)

每夜 EDF 配同一人同一夜的 scored_events.csv。代码本表 15 将中枢、混合、阻塞性呼吸暂停和中枢、阻塞性低通气五类标为人工评分。表 14 给出事件名、秒数、起止时间和首末 30 秒 epoch。低氧和 SpO₂ 伪差采用软件标注后人工编辑。这些信息来自代码本，逐夜有效时长、标签覆盖和时钟偏移仍需文件验证。

第一批 15 人、29 夜，第二批新增 141 人、253 夜。作者先后修订时长和 PSG 对齐，当前对应第一批 v1.4、第二批 v1.3。经 Handle 注册库确认，论文中的第一批永久标识符指向同一个 Northeastern DRS 集合。作者要求原始数据通过 DRS 下载，禁止公开托管。此前普通请求返回 403，此次核对了代码本和 Handle 解析信息。当前已取得 0 夜，可计入事件监督 0 夜。[官方第一批 Handle](https://hdl.handle.net/2047/D20806901) · [本轮核查](../../catalog/two_tier/round034/CLINICAL_SOURCE_FOLLOWUP.json) · [以前的访问核查](../../catalog/event2000/evidence/paaws_official_source_review.json) · [来源记录](metadata.json)

## 公开说明复核

R1 v1.3／R2 v1.2 修正了旧 EDF 时长缩短 10 倍的问题和 PSG 与事件的对时。R2 v1.2 还补入一份遗漏的第二夜。R1 v1.4／R2 v1.3 又修正了 PSG 偏移方向，作者说明此次未更改人工事件。应用当前版本配对波形和评分，避免把历史版本、补档和时钟错误当作新夜或真实信号脱落。[作者版本说明](https://www.paawsstudy.org/data.html) [跨仓储核查与读取方式](../../catalog/two_tier/round074/README.md)

## 2026-12-15 官方下载状态

[第一批 v1.4](<https://repository.library.northeastern.edu/collections/neu%3Acn69m462g>) · [第二批 v1.3](<https://repository.library.northeastern.edu/collections/neu%3Agb19f5810>) · [发布方故障说明和许可](https://www.paawsstudy.org/data.html)

两个大学馆藏入口本次匿名访问都返回 HTTP 403。282 夜为发布方报告规模，本次未取得原件。需保留官方入口，不镜像原始数据。[检查记录](../../catalog/two_tier/round086/evidence.json)
