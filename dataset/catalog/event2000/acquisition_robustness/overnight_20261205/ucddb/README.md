# 都柏林 UCDDB 的 25 夜热敏气流验证

冻结 TimeBase H64 在 25 夜原始人工标注的 6,196 个阳性窗中检出 **4,631 个（74.74%）**。这批阳性窗都有完整四通道输入，另外 1,565 个模型漏检。按每夜分别计算，召回率中位数为 **64.79%**，范围为 **0–92.75%**。其中 ucddb008 的 21 个阳性窗全部漏检。计数单位是 10 秒中心窗，一次呼吸事件可贡献多个窗。[逐夜结果](results.json)

都柏林 St. Vincent’s University Hospital 使用 Jaeger-Toennies 系统记录成人临床 PSG。发布方列出的气流为口鼻热敏，另有指夹血氧及胸腹努力带。四路 EDF 存储率均为 8 Hz。技师标记事件发生的钟表时间和时长。各事件主要依据的导联没有逐条登记。只有一路同步气流可用于这批外部试验，因此该结果回答热敏输入在另一家医院的表现。三个中心的同夜双气流比较另行报告。[PhysioNet 原始发布与仪器说明](https://physionet.org/content/ucddb/1.0.0/) · [三中心配对验证](../event_families/README.md)

| 指标 | 已验证结果 |
|---|---:|
| 注册夜 / 通过全训练波形复核 / 完成推理 | 25 / 25 / 25 |
| 首尾各裁 15 分钟后的候选窗 | 57,726 |
| 标签未知 / 标签已知 | 246 / 57,480 |
| 标签已知但输入不完整 / 输入完整可评价 | 387 / 57,093 |
| 已标阳性 / 输入完整阳性 / 实际检出 | 6,196 / 6,196 / 4,631 |
| 真阴性 / 假阳性 / 假阴性 | 47,616 / 3,281 / 1,565 |
| 精确率 / 阳性 F1 / AP | 58.53% / 0.657 / 0.731 |
| 呼吸暂停窗 | 1,198 / 1,336（89.67%） |
| 低通气窗 | 3,433 / 4,860（70.64%） |

387 个输入不完整且标签已知的中心都没有人工阳性标记。记录外或难以判读时段是否另有真实事件无法从该发布确定。所有计算沿用原始呼吸事件定义，首尾裁剪、原资料的评分方式和这 25 夜的患者构成共同限定结果。旧版睡眠分期缺少独立的起始钟表时间证据，本实验使用呼吸事件时钟，未估算临床 AHI。暂停与低通气同时达标及跨类别相邻才达标的窗口计数均为 0。[冻结方案](protocol.json) · [逐夜覆盖与标签核对](roster.json)

## 数据、时间轴与去重复核

50 份原始 EDF 和事件表逐份匹配 PhysioNet SHA-256，四条 EDF 导联也逐通道重新解码核对。独立程序用 EDF 开始时刻解析原始事件文本中的 3,428 行，按整数秒重建呼吸事件时间。3,318 行为暂停或低通气，另将 91 行周期性呼吸和 19 行不确定事件覆盖的中心保留为未知。由此产生的有效窗口与训练仓库正式读取器完全一致。每窗输入 80 秒，中心 10 秒需有连续至少 5 秒标注阳性。固定阈值为 0.519871711730957。[官方校验回执](official_checksums.json) · [独立复算](verification.json)

逐夜将模型输入的四导联数值和有效掩码绑定到已有波形筛查缓存，重建模板并比对正式筛查使用的模板。25 夜都完成与模型实际拟合的 6,173 个 SHHS 夜（4,316 人）、训练人员另外 122 次访视的筛查。MESA/MrOS 的 5,542 份比较记录另有逐夜绑定的核查收据。筛查规则下无未决重合；匿名来源同一人不同夜仍无法排除。都柏林已有记录的本次复算计为 25 夜外部评价，本轮新增原件、原件修复及训练准入各为 0。[完整训练集收据](training_gate.json) · [MESA/MrOS 单列核查](../../../../../experiment_ready/evidence/mesa_mros_duplicate_screen.json)

## 复算

从当前目录运行。将 `DATASET_ROOT` 指向含 UCDDB 原件与 LFS 载荷的 `dataset` 目录，`FROZEN_READER` 指向 [H64 评价程序](../../evaluate_medium.py)，`MODEL_RELEASE` 指向冻结模型发布目录。准备及核对使用 NumPy、pyEDFlib 和 scikit-learn，推理使用冻结模型原运行环境。训练筛查原始收据在已有研究服务器，可用 `verify_training.py --help` 查看参数。公开结果不包含训练人员信息或逐窗预测向量。

```sh
python prepare.py --dataset "$DATASET_ROOT" --private private --output roster.json
python score.py --dataset "$DATASET_ROOT" --private private --runtime "$FROZEN_READER" --model "$MODEL_RELEASE" --output results.json
python verify.py --dataset "$DATASET_ROOT" --private private --output verification.json
```

## 查找分别人工评分的数据

巴塞罗那一项 27 人整夜研究明确报告鼻压与热敏分别盲评。已查论文和 DOI 关联的公开数据注册，尚未定位配对波形与两套事件时间。该中心早期另一篇研究选取八人的两小时片段，使用多导联联合参考。两篇文章各自登记，参与者是否重叠未知。[逐项追查](source_review.json) · [注册库查询](barcelona_registry.json) · [27 人研究](https://pubmed.ncbi.nlm.nih.gov/11171721/) · [8 人研究](https://pubmed.ncbi.nlm.nih.gov/9623691/)
