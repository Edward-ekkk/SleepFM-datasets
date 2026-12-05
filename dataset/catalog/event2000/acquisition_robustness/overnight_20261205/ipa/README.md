# PSG-IPA 五夜人工呼吸评分对照

[逐人留出并与其余 11 位技师比较](../ipa_panel/README.md)。荷兰五夜的 994 个多数阳性窗中，56 个可出分，检出 49 个。模型和留出技师的阳性 F1 中位数分别为 0.520 和 0.601。

冻结 TimeBase H64 在 5 个呼吸评分夜上各生成一套预测。每夜让同一模型、同一组预测、同一组窗口分别对照 12 位技师的独立手工标注。共验证 5 条原始记录、60 份人工评分。五夜来自荷兰 Haaglanden Medisch Centrum 的日常临床采集，均使用 SOMNOscreen plus 和鼻压气流信号，12 位技师来自同一中心。原研究为每夜提供相同的关灯、开灯和临床睡眠分期，技师独立重评呼吸事件。半自动和全自动评分未进入计算。[PhysioNet 数据和采集说明](https://physionet.org/content/psg-ipa/1.0.0/) · [原始研究](https://doi.org/10.1371/journal.pone.0275530)

## 五夜能覆盖多少

先前的 600 秒方法在 5 个已知同源遮罩副本中仅直接识别 1 个。补充的 80 秒方法已找回全部 5 个，每夜均命中六段，并已与完整训练集和相关访视核对。5 夜均未发现符合双导联判据的训练记录重复。2,436 次单导联提示均来自同一胸带片段，已逐项复核。匿名数据无法排除同一人不同夜。[完整训练集与 MESA/MrOS 的复核结果](../recheck/README.md)

去掉每夜首尾各 15 分钟后，共有 11,517 个候选窗，其中 4,026 个满足四路信号的 80 秒完整性要求。进一步要求中心 10 秒在关灯至开灯期间且全程处于已知临床睡眠，剩 3,836 个共同评价窗，合计 10.66 小时。各技师在这些共同窗口的时间范围完全一致。保留前满足同一睡眠条件的共有 10,291 窗，睡眠中心覆盖率为 37.3%。

| 评价中心的原始人工标注 | 过滤前 | 信号完整，模型可出分 | 保留比例 | 在保留窗中模型报阳性 |
| --- | ---: | ---: | ---: | ---: |
| 12 人一致阴性 | 8,520 | 3,615 | 42.4% | 42 |
| 1–11 人判断阳性 | 1,175 | 211 | 18.0% | 88 |
| 12 人一致阳性 | 596 | 10 | 1.7% | 10 |

模型在留下的 10 个一致阳性中心均报阳性，另外 586 个没有质量合格的输入。596 个中心中有 562 个集中在 SN3，该夜仅保留其中 8 个。10 秒中心彼此不重叠，一次呼吸事件可以跨多个中心。上述数字描述的是窗口覆盖，不能转述为事件级召回率。

在 6,455 个睡眠已知但信号不合格的中心中，6,303 个涉及气流通道、3,220 个涉及腹带、1,375 个涉及胸带、59 个涉及血氧。一个中心可能涉及多个通道。该版本对气流和呼吸带原始 ADC 精确端值、血氧缺失或越界、以及鼻压下采样滤波器所需的上下文实施掩码。这些计数揭示严格质量规则如何改变评价样本，无法单凭端值判定传感器脱落或具体故障。

![四通道筛选前后的一致标注覆盖率，以及相同输入与预测面对不同专家时各夜 F1](reference_variation.png)

左图分母取每组过滤前的全部共同睡眠中心。右图每点对应一位专家在该夜的阳性 F1，竖线表示中位数。SN1 的保留窗中，专家和模型的阳性数均为零。

## 同样预测，逐专家评价

范围取各夜具备相应指标定义的专家最小值至最大值。AP 使用按不同分数阈值求和的平均精确率。每夜专家逐人的 TP、FP、FN、TN、AP 及两两人工一致性在 [results.json](results.json)。

| 夜 | 候选窗 | 四路完整窗 | 共同睡眠评价窗 | 每人标阳性窗数 | 模型报阳性 | 阳性 F1 | 召回 | AP |
| --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| SN1 | 2,141 | 181 | 181 | 0 | 0 | 无定义 | 无定义 | 无定义 |
| SN2 | 1,885 | 1,377 | 1,373 | 5–38 | 82 | 0.115–0.533 | 0.727–1.000 | 0.293–0.619 |
| SN3 | 2,177 | 206 | 206 | 13–21 | 23 | 0.545–0.810 | 0.571–1.000 | 0.482–0.937 |
| SN4 | 2,840 | 1,875 | 1,689 | 4–60 | 27 | 0.258–0.638 | 0.254–1.000 | 0.403–0.737 |
| SN5 | 2,474 | 387 | 387 | 0–10 | 8 | 0.000–0.714 | 0.400–1.000 | 0.167–0.950 |

SN1 在筛选前每位专家标有 42–66 个阳性中心，筛选后全部消失。SN5 有一位专家的保留窗中没有阳性，模型仍报了 8 个阳性，因此该专家 F1 为 0，召回及 AP 无定义，其余 11 位的召回和 AP 进入范围。SN2、SN3、SN4 三项指标都覆盖 12 位。

同一夜的 F1 范围衡量更换人工参考后评价的变化。5 个临床夜来自同一中心和设备，记录之间阳性负担及筛选覆盖相差很大。比较 APSAA 的鼻压与热敏输入时，需要同时考虑参与者、设备和人工参考的差异。本实验没有操纵气流传感器，也没有验证整夜 AHI。

## 数据核验与复算

原始 5 份 PSG EDF、60 份纯人工注释 EDF 和 60 份配套 TXT 都按 PhysioNet 发布的 SHA-256 复核。按原标注时钟重新解析呼吸事件，对照 TXT 时间戳和发布精度，检查关灯、开灯与分期，再逐点复现已注册的四通道输入和逐窗标签。每夜使用原器械四个导联，分别为 Resp nasal 256 Hz、SaO2 4 Hz、Resp chest 32 Hz、Resp abdomen 32 Hz，最后全部对齐到 32 Hz。独立的训练波形筛查覆盖五夜各自与 6,173 个实际训练夜及训练人员另外 122 次访视的比较，五夜均通过当时的 600 秒波形规则。跨库匿名参与者在其他夜晚是否为同一人仍无法确认。

每个 80 秒输入只评价其中第 40 至 50 秒。一个阳性标签要求此中心连续至少 160 个 32 Hz 样本属于人工标记的呼吸暂停或低通气。RERA 保留为另一类标注。阈值固定为 0.519871711730957。完整分母、60 对人工文件校验和、各夜气流/胸腹带/血氧联合无效组合、以及各专家筛选前后的阳性数量均可按记录查看。[冻结协议](protocol.json) · [原始文件和时钟核验](source_audit.json)

质量计数的 4 位掩码从低位到高位依次表示 Flow、SpO2、Thor、Abdo，0 表示四路均有效。审核文件的原始 GPU 传输副本使用 CRLF，公开 JSON 使用 LF。校验程序按原传输换行重建并核验摘要，逐窗口标签、信号、模型结果保持字节级校验。

以下命令从本目录运行。设置 `DATASET_ROOT` 指向含已展开 LFS 数据的公开仓库 `dataset` 目录，`RAW_IPA` 指向 PhysioNet PSG-IPA 1.0.0 原始根目录，`GATE` 指向对应五夜的 `public_gate.json`，`H64` 指向指定冻结模型的完整发布目录。准备数据需 Python 3.11 以上、NumPy、SciPy、pyEDFlib，GPU 推理使用该模型发布时的 PyTorch 环境。私有目录存放逐窗标签与输入。

```sh
python prepare_manual.py --source-root "$RAW_IPA" --dataset-root "$DATASET_ROOT" --protocol protocol.json --private-dir private --output replay_audit.json
for n in 1 2 3 4 5
do
  ln -s "$DATASET_ROOT/experiment_ready/additional_v1/signals/PSG_IPA/SN${n}_Respiration.npz" "private/SN${n}_Respiration.npz"
done
python evaluate_manual.py --protocol protocol.json --audit replay_audit.json --gate "$GATE" --model-root "$H64" --frozen-reader "$DATASET_ROOT/catalog/event2000/acquisition_robustness/evaluate_medium.py" --inputs private --output replay_results.json
python verify_results.py --audit replay_audit.json --results replay_results.json --protocol protocol.json --gate "$GATE" --private-labels private
```

仅凭公开摘要即可核对放行身份、分母、投票、混淆矩阵和各夜指标。若提供已重建的私有标签，验证器还会独立核对 330 组同夜两两人工评分和共同中心的时间索引。绘图程序只需要公开汇总和 Matplotlib。

```sh
python verify_results.py --audit source_audit.json --results results.json --protocol protocol.json --gate "$GATE"
python plot_reference_variation.py --audit source_audit.json --results results.json --output reference_variation.png
```
