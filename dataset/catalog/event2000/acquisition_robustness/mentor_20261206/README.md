# 不同采集条件下的睡眠呼吸事件识别

**2026-12-05 汇报补充：** SHHS 75.09% 为选模开发结果；MESA/MrOS 与新中心的 AHI 参考定义不同。逐项原因、固定名单对照和未解决问题见 [AHI 核查补充](../overnight_20261205/ahi_by_night/attribution_20261205/mentor_update.md) 与 [Excel 表](../overnight_20261205/ahi_by_night/attribution_20261205/AHI_ACC差距核查.xlsx)。以下原实验结果保留。

印度能与至少 4 个百分点血氧下降唯一匹配的可评分低通气窗中，鼻压比热敏多检出 256/2,017 个窗。雅典按源事件血氧值分组后方向一致。[两个中心的分母和匹配方法](../overnight_20261205/india_oxygen/README.md)

印度扩展 95 个编号去重后为 94 夜，暂缓的 11 夜含 1,391 个已知阳性窗。按全部 31,696 个已知阳性窗计，鼻压检出 38.88%，热敏检出 30.84%。[完整分母与原始工作簿复核](../overnight_20261205/india_roster/README.md)

荷兰五夜的 12 位技师先手工评分，再复核软件预标。同一组冻结预测的可评分窗召回率分别为 87.50% 和 69.23%。[逐人、逐夜结果与整夜覆盖](../overnight_20261205/ipa_workflow/README.md)

雅典 270 夜按实际输入质量选择气流。鼻压优先、热敏备用时，整夜已知阳性窗检出率为 37.91%，另有 16,187 个阴性误报窗。[两种备用顺序与原始设备标记](../overnight_20261205/airflow_fallback/README.md)

在相同的 5% 阴性窗误报率下，鼻压召回在西班牙、雅典、印度分别高 8.06、2.42、4.65 个百分点。误报率为 1% 时，雅典热敏高 1.98 个百分点。[相同误报率与整夜分母](../overnight_20261205/paired_roc/README.md)

雅典血氧下降至少 4 个百分点的低通气窗中，鼻压召回 75.16%，热敏 58.96%。该组 12,143 个窗有 2,995 个能让两路同时出分。[逐夜分母与血氧分层](../overnight_20261205/athens_reference_support/README.md)

[冻结模型在都柏林热敏记录上的整夜验证](../overnight_20261205/ucddb/README.md)。25 夜均已与完整训练集及相关访视复核。6,196 个已知阳性窗均可出分，模型检出 4,631 个（74.74%）。

[逐人留出并与其余 11 位技师比较](../overnight_20261205/ipa_panel/README.md)。荷兰五夜的 994 个多数阳性窗中，56 个可出分，检出 49 个。模型和留出技师的阳性 F1 中位数分别为 0.520 和 0.601。

[按呼吸暂停与低通气分别复核的三中心结果](../overnight_20261205/event_families/README.md) · [最新一页导师汇报](../overnight_20261205/导师汇报.pdf) · [PSG-IPA 完整训练集去重及本轮数据检索](../overnight_20261205/recheck/README.md)

**2026 年 12 月 6 日导师汇报。** 同一批受试者、同一段信号、同一组人工标签上，分别把鼻压与热敏气流送入冻结模型。原研究目标中 2,000 个公开训练夜保留为会后扩库任务。本次按原始夜和可评分窗口报告外部验证。

[一页中文汇报](导师汇报.pdf) · [逐夜配对图](inference/paired_recall.png) · [当前工作清单](WORKLIST.json)

## 同夜双气流比较

APSAA 的 32 个公开原始夜均通过四通道、原始时钟和逐夜监督核对。去重范围包括 6,173 个 SHHS 实训夜及训练人群的 122 次额外访视。记录级复核均放行，跨匿名队列没有可证明人级独立的统一标识。模型为冻结的 TimeBase H64（seed 42），阳性概率阈值为 0.519871711730957。两个输入共用血氧、胸带、腹带和人工标注。原始鼻压为 50 Hz，口鼻热敏为 10 Hz，模型输入统一为 32 Hz。

| 模型输入 | 可评分窗 | 人工阳性窗 | 阳性 F1 | 阳性召回率 | 阳性精确率 | AP |
|---|---:|---:|---:|---:|---:|---:|
| 鼻压 | 74,260 | 18,341 | 0.736 | 86.58% | 63.94% | 0.837 |
| 口鼻热敏 | 74,260 | 18,341 | 0.724 | 80.84% | 65.57% | 0.795 |

鼻压减热敏的阳性召回率差为 **5.74 个百分点**，按 32 位受试者配对重抽样的 95% 区间为 4.15 至 7.89 个百分点。31 夜的鼻压召回率更高，1 夜持平。鼻压净多检出 1,053 个阳性窗口，也多报了 1,169 个假阳性。两次完整运行的逐夜概率及汇总结果一致。[逐夜结果和区间](inference/paired_results.json) · [复算记录](inference/replay_verification.json)

按每夜首尾各裁去 15 分钟后的时轴，78,582 个候选窗中有 75,443 个共同通过四通道质控（96.01%）。两路各自通过的窗口集合相同。已知阳性中心共有 18,812 个，其中 18,341 个具备合格输入。标签来自以鼻压参与判读的人工评分。本队列的结论覆盖实际传感器、原生带宽和同一判读规则的组合。[逐夜质量核查](pairs/paired_qc_summary.json) · [官方数据及许可](https://zenodo.org/records/14096541)

## 采样率敏感性分析

主分析完成后，针对两种气流原生采样率不同这个问题，固定了额外的降采样和比较方案。把同一鼻压信号由 50 Hz 抗混叠降至 10 Hz，再按原管线转换到 32 Hz。32 夜全部 74,260 个共同窗口及其标签均可保留。

鼻压的召回率从 86.582% 变为 86.587%。50 Hz 鼻压减 10 Hz 鼻压的差为 −0.005 个百分点，配对 95% 区间为 −0.033 至 +0.018 个百分点。两路同为 10 Hz 时，鼻压仍比热敏高 5.75 个百分点。这个结果把同一鼻压波形的数字降采样影响与真实传感器差异分开；原设备的模拟滤波、传感器响应与鼻压参与评分的影响仍需考虑。[额外分析方案](bandwidth/protocol.json) · [三种输入的结果](bandwidth/results.json)

## 第二个采集中心的两夜复核

PSG-Audio 既有 17 夜外部名单中的两夜同时采到鼻压和热敏，两路原生采样率均为 100 Hz。共同窗口比较固定其余三路和同夜人工参考。第一夜有 1,526 个共同可评分窗口，其中 379 个阳性。鼻压检出 323 个（85.22%），热敏检出 285 个（75.20%）。鼻压同时多报 69 个假阳性，阳性 F1 分别为 0.747、0.752。

第二夜鼻压可评分 1,511 个窗口，热敏仅 81 个，共同的 78 个全是阴性。鼻压原可评分的 43 个阳性窗口全部被热敏有效性筛查排除，且全部与原始热敏通道故障告警相交。两夜只有第一夜贡献配对阳性，故按夜展示，不推断该中心总体性能。设备告警的物理成因未知。[分夜推理](second_site/second_site_results.json) · [设备告警与时间窗复核](paired_failure_exposure.json)

## 中等覆盖率与真实血氧缺失

另一个预先固定的 17 夜名单来自四个来源，四通道覆盖率范围为 71.3% 至 79.7%。32,486 个可评分窗上的阳性 F1 为 0.506，召回率为 48.45%。人群、设备和评分规则在这些来源间同时变化。[分来源报告及复现代码](../README.md)

OSASUD 全部 30 夜中，90,513 个候选窗有 13,828 个因血氧缺失无法输出（15.28%）。14,385 个人工标记的阳性中心中有 1,515 个落在这些缺口内（10.53%）。这是对标记事件可观测性的核查。原因可能包括发布方的伪迹剔除。30 夜包含上述 17 夜名单中的两个 OSASUD 夜，不能把两个样本数相加。[逐夜复核](oxygen/osasud_oxygen_30.json) · [原始来源](https://doi.org/10.6084/m9.figshare.19214289.v1)

## 定向检索

本轮核查了 4 项此前未登记的论文项目和 6 条已有来源线索。柏林多传感器研究未找到开放原件，维也纳研究和一项新气流传感器研究限制访问，另一项开放附件未能核实同夜血氧及人工呼吸事件。新增可用原始夜为 0。后续检索优先寻找能复现同夜双气流对照或含原始质量告警的新中心。[逐来源依据和重查条件](updated_search.json)

## 复现

使用私有数据盘处理 APSAA 的原始和转换信号。仓库仅提供审核证据、实验代码及汇总。先取得官方 v2 压缩包并按项目既有 APSAA 流程准备鼻压适配缓存，把 [输入构建脚本](pairs/build_pairs.py) 复制到私有工作目录后运行。构建器会校验整包及各成员，在脚本同目录的 `inputs` 下写入双流输入。私有工作目录保留在公开仓库之外。

PSG-Audio 需要官方 V3 发布中对应两夜的 EDF 与 RML，以及仓库批次 b006（1611）、b005（1693）的原始鼻压适配信号与计划 NPZ。先通过 Git LFS 取回对应载荷。以下 `REPO_ROOT` 为仓库根目录，`DATASET_ROOT` 为其 `dataset` 目录，`NEW_PRIVATE_SITE_ROOT` 为将要创建的私有重建目录。新目录接收四份逐传感器质控缓存和两夜共同窗输入。

```text
python PRIVATE_WORKDIR/build_pairs.py --base PRIVATE_ACQUISITION_ROOT --code DATASET_CODE_ROOT
python inference/evaluate_apsaa_pairs.py --inputs PRIVATE_WORKDIR/inputs --roster inference/roster.json --gate dedup/public_gate.json --model-root FROZEN_RELEASE --frozen-reader ../evaluate_medium.py --output private_replay.json
python inference/plot_apsaa_pairs.py private_replay.json paired_recall.png
python bandwidth/compare_bandwidth.py --archive APSAA.zip --inputs PRIVATE_WORKDIR/inputs --gate dedup/public_gate.json --prior inference/paired_results.json --roster inference/roster.json --paired-runner inference/evaluate_apsaa_pairs.py --frozen-reader ../evaluate_medium.py --model-root FROZEN_RELEASE --dataset-code DATASET_CODE_ROOT --protocol bandwidth/protocol.json --out bandwidth_replay.json
python pairs/rebuild_psgaudio_pairs.py --checkout REPO_ROOT --publisher-root SCIENCEDB_V3_EXPORT_ROOT --output NEW_PRIVATE_SITE_ROOT
python pairs/psgaudio_fault_attribution.py NEW_PRIVATE_SITE_ROOT
python second_site/evaluate_psg_audio_pairs.py --inputs NEW_PRIVATE_SITE_ROOT/teacher_briefing_20261206/psg_audio_pair/inputs --source-root DATASET_ROOT --model-root FROZEN_RELEASE --roster ../candidate_manifest.json --prior ../inference_result.json --gate ../public_gate.json --frozen-reader ../evaluate_medium.py --apsaa-reader inference/evaluate_apsaa_pairs.py --output second_site_replay.json
python oxygen/measure_oxygen_gaps.py --dataset-root DATASET_CODE_ROOT --native-dir OSASUD_PUBLISHED_H5 --output oxygen_replay.json
```

解读时以每位受试者为配对单位。窗口级阳性召回率、F1 和 AP 衡量中心 10 秒的分类表现。整夜 AHI 需要另外核对睡眠时长和事件合并规则。
