# Bitbrain Open Access Sleep (BOAS)

**部分符合：本轮取得 3 个完整夜的原件，其中 2 夜可读取四通道；没有人工呼吸事件真值，不能用于当前事件监督或 AHI ACC。** 更新：2026-12-06。

来源：[OpenNeuro ds005555](https://openneuro.org/datasets/ds005555)；[作者说明](https://github.com/OpenNeuroDatasets/ds005555/blob/main/README)。许可 CC0，无需申请。当前作者元数据 DOI 为 10.18112/openneuro.ds005555.v1.1.3；具体下载体以本轮 SHA256/MD5 固定，不能仅靠版本名推定相同。

作者使用 Micromed Brain Quick Plus Evolution PSG 与 Bitbrain EEG 头带同步采集。全库 128 个夜来自 100 人；本轮只下载下列 3 夜 PSG，不把同步头带算第二个夜。三个作者 pid 不同，但完整训练集去重未完成。

| 记录 | 原始时长（小时） | 原生通道读取 | 尾部没有人工分期的时长 |
|---|---:|---|---:|
| sub-23 | 9.333 | 血氧无有效物理标定，拒绝四路读取 | 28 秒 |
| sub-103 | 7.151 | 鼻压、热敏均可读取四路 | 3 秒 |
| sub-125 | 8.148 | 鼻压、热敏均可读取四路 | 21 秒 |

选择在整文件信号检查前固定：一夜仅热敏、双气流候选中的首尾两夜；不能用这三个结果估计全库通过率。

## 信号、标签和时钟

- 当前模型始终是气流、SpO2、胸带、腹带四路。`PSG_CAN` 为鼻导管气流，`PSG_THER` 为热敏；同一夜替换气流，不增加夜数。存储频率均为 256 Hz，不能当作硬件有效带宽。
- 3 个 EDF 的完整字节长度、全文件 MD5/固定 HTTP ETag 和 SHA256 已核。有效导联原生定标与 MNE 首/中/末读数独立对照通过。sub-23 源头血氧物理量上下限均为 0，数字值恒定；不能改头部或填零假装有效血氧。
- `stage_hum` 是专家共识分期；`stage_ai` 是模型输出。sub-125 含人工 `8`（PSG 断开），不能改为清醒或呼吸事件阴性。尾部不足一个分期 epoch 的部分保持 unknown。
- 人工分期不等于人工呼吸事件。本轮可认定的事件监督时长、窗口和严格训练夜均为 0。表中为原始长度，不是通过模型质控的有效覆盖。
- EDF 数字端点占比只是诊断量，尚不能证明硬件削顶；需要结合连续波形和设备说明再判定。

## 下载、读取和用途

```bash
python dataset/scripts/download_partial_manifest.py --source BOAS
```

```python
from pathlib import Path
from dataset.scripts.partial_signal_readers import load_boa_native
record = load_boa_native(Path('private_cache/two_tier_round001'), 'sub-103', airflow='PSG_CAN')
# 改为 PSG_THER 可读取同夜热敏版本；sub-23 因血氧无效而报错。
```

读取器返回原生数组与独立分期表，不负责当前 TimeBase 的 32 Hz 重采样、窗口质控或模型推理。适合先分析同夜鼻压/热敏差异、人工标记的断开区段；模型适配和实验是后续工作。

去重范围：三夜原件及逐通道数字哈希已保存，作者 pid 已核，无三夜之间的完整文件重复；未完成训练全集波形、时移或局部重叠去重。后续先筛其余 17 个双气流候选的物理标定，再按缺损研究价值小批下载，不盲目下载 128 夜。

[逐夜完整信号审查](../../catalog/two_tier/round001/BOAS_pilot.json) · [来源、许可与作者 pid](../../catalog/two_tier/round001/BOAS_provenance.json) · [读取器](../../scripts/partial_signal_readers.py)。

[本轮汇总](../../catalog/two_tier/round001/README.md) · [历史审查及来源身份](metadata.json) · [返回目录](../README.md)

## 仓库中的实际文件

本页对应的原始文件已归入 `data/`，逐文件路径、来源和 SHA256 见 [PAYLOADS.json](PAYLOADS.json)。下载仓库时需启用 Git LFS；只有收到 LFS 文件内容才是原件，指针文本不是波形。发布及远端下载校验另有回执。
