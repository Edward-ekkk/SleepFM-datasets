# 安特卫普房颤研究的 NOX-T3s 与实验室 PSG

## 原件下载

[Datasheet1.pdf](<https://pmc-oa-opendata.s3.amazonaws.com/PMC13349795.1/Datasheet1.pdf>)

[发布页](<https://doi.org/10.3389/fcvm.2026.1873057>) · [文件核验](<../../catalog/two_tier/round110/downloads.json>) · [读取程序](<../../catalog/two_tier/round110/check_materials.py>) · [统计结果](<../../catalog/two_tier/round110/checked.json>)

## 采集与标注

研究包含设备验证和房颤居家试点。补充表 S1 明列 NOX-T3s 的鼻压、胸带和腹带两路 RIP、指夹血氧。实验室 PSG 由睡眠中心人工判读，便携端用 Nox BodySleep 计算 AHI，人员再检查质量并去除伪迹和清醒期。不能把便携端的质控当作逐事件人工金标准。

## 已公开的文件

试点的 30 次首次检查有 26 次成功。其余 4 次分别为提早终止、血氧质量差、鼻气流质量差、血氧和鼻气流质量都差，各 1 次。3 人同意复测并成功。9 页附件包含设备、AHI 比较和诊断性能。原文没有给出故障的逐秒起止，不能据此标记掉线或削顶。

[论文全文与附件说明](<https://pmc.ncbi.nlm.nih.gov/articles/PMC13349795/>)。上方为出版附件的官方公开链接。文件编号 95-1 可在清单中查到完整字节数和 SHA-256。

## 实验范围

没有同时满足当前四通道和人工事件要求的可验证配对。有效监督时长和窗口数未成立，未进行训练集去重，未计入独立原始夜。

## 实验用途

**部分符合。** 四路传感器有明确依据。实际失败原因可作采集质量参考，未取得与事件配对的原始波形。 本次新增严格准入 0 夜。

[发布方说明](<https://doi.org/10.3389/fcvm.2026.1873057>) · [核查证据与开放范围](<../../catalog/two_tier/round110/checked.json>) · [本批汇总](../../catalog/two_tier/round110/README.md) · [返回来源目录](../README.md)
