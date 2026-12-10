# CPS · 德国埃斯林根成人诊断 PSG

**CPS 描述了 113 份成人诊断 PSG，适合研究同夜双气流。** Klinikum Esslingen 使用 SOMNOscreen 与 DOMINO 采集和评分，纳入常规诊断检查，排除正在接受正压治疗的患者。原始采样频率为鼻压气流 256 Hz、热敏气流 32 Hz、胸腹 RIP 各 32 Hz 和 SpO₂ 4 Hz。转成 WFDB 后统一上采样到 256 Hz。不同传感器的原始频率需分别保留。[PhysioNet 1.0.0 数据说明](https://physionet.org/content/cps-dataset-sleep/1.0.0/)

来源发布说明列出 Flow Events.txt 中的呼吸暂停和低通气事件。DOMINO 提供自动建议，专家手工评分觉醒及其他关键诊断信息。每夜呼吸事件的具体人工审核范围、起止与波形对齐、信号覆盖和训练集去重仍待原件核验。ALPEC 论文使用同一 CPS 来源。[ALPEC 论文](https://arxiv.org/abs/2409.13367)

PhysioNet 要求先完成用户资质审核、CITI 培训并签署数据使用协议，当前未取得受限文件。按无需申请的公开下载口径，新增可用夜为 0。[核查记录](../../catalog/two_tier/round034/CLINICAL_SOURCE_FOLLOWUP.json) · [既有来源及别名依据](metadata.json)
