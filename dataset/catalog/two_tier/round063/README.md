# MGH 有多少人工事件能从公开论文附件对回原件

**994 夜全部对上。** 直接读取 PhysioNet 官方的全部 994 份 WFDB 人工标注（10,747,200 字节），逐份验证 SHA-256。与 Cui 等人发布的二次整理表按夜、事件类别、200 Hz 起止采样点和出现次数比较。114,905 个呼吸事件全部一致，未见多余、漏失或配对不完整的标记。因此这批附件可以独立检查格式转换，但新增独立原始夜为 0。[PhysioNet 原始标注](https://physionet.org/content/challenge-2018/1.0.0/) · [Mendeley 附件](https://doi.org/10.17632/tcsh9j9wgf.2) · [逐夜结果](annotation_comparison.json)

| 核查范围 | 发现 |
|---|---|
| 官方完整训练分区，994 夜 | 984 夜有呼吸事件，10 夜在原件和派生表中均无呼吸事件。这个结果只描述记录中的标记。 |
| 7 类呼吸事件 | 56,936 个低通气、32,547 个阻塞性暂停、22,763 个中枢性暂停、2,641 个混合性暂停。另有 18 个其他呼吸事件，不作模型的暂停／低通气阳性。 |
| 项目已产出事件区间文件的 993 夜 | 114,856 个阳性区间全部与原件同类别、同起止，无漏项或附加项。唯一缺适配文件的一夜有 31 个原始事件；该夜的气流整路为零，保留作质控。 |
| 其中 978 个既有质量候选 | 113,646 个阳性区间逐一相同；9 夜没有目标事件。负窗仍依赖已知标签范围与信号质量。 |
| PhysioNet 发布的修订 ZIP | 内含 994 份 `-arousal.mat`，全部与当前官方训练目录中的同名文件字节相同。这些 MAT 保存觉醒任务目标和分期；本次呼吸事件的依据是独立的 `.arousal` 文件。 |

这是对标签转录和格式的核查，不能用于推断原评者间的一致性、未标注事件、整夜 AHI 准确率或受试者独立性。历史质量候选仍有 1,108 条，严格准入仍为 0 条。[项目阳性区间核查](adapted_intervals.jsonl) · [全零气流核查](../round051/README.md) · [训练集去重范围](../round058/README.md)

## 新核查的临床研究

- [土耳其 Trakya](../../../partially_compatible/TRAKYA_44E_ADULT_PSG151/README.md)的 151 名成人有热敏、血氧、胸带、腹带和人工评分，未找到免申请波形和配对事件的公开入口。
- [南佛罗里达大学](../../../partially_compatible/USF_APNEALINK_EPIGLOTTIS18/README.md)的 18 人由两名采用盲法的观察者标记居家鼻压突变，并有另次内镜参照。个体数据需索取。这项研究提醒我们，生理性气流中断也会出现在波形上。
- [波士顿口鼻气流临床试验](../../../partially_compatible/BOSTON_DISE_ORONASAL_CLOSURE/README.md)有分开的口鼻气流计，66 人入组、54 人进入分析；登记不共享个体数据。

重新检索到澳大利亚 NeuRA 的 S2 附件时，重新验证 277,925 字节的 ZIP 和三路 MAT 字段；它已在库中，未重复存放或计为新增。[既有原件与读取代码](../../../partially_compatible/NEURA_VARIABLE_MASK_PRESSURE/README.md)

### 复算

依赖 Python、NumPy、requests 和 wfdb（本次为 5.6.0）。第一条从公开源读取校验表、WFDB 标注、修订 ZIP 和二次事件表，第二条读取项目已公开适配的 `event2000_physionet_b*/source_intervals/PHYSIONET_2018/*.jsonl`。如使用稀疏检出，需要先取回这些 JSONL 的实际内容。

```sh
python compare_annotations.py annotation_comparison.json
python check_adapted.py /path/to/dataset/experiment_ready adapted_intervals.jsonl
```
