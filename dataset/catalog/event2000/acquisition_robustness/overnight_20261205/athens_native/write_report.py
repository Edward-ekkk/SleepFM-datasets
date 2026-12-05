"""Write the performance and coverage report from the independently verified aggregate."""
import argparse
import json
from pathlib import Path


def n(value):
    return f"{value:,}"


def pct(value):
    return "无定义" if value is None else f"{100*value:.2f}%"


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--result",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    d=json.loads(a.result.read_bytes())
    pop=d["populations"]["same_nights_both_released_assessed"]
    keys=("Pressure","Thermistor")
    names={"Pressure":"鼻压","Thermistor":"热敏"}
    count=pop["Pressure"].get("nights",0)
    if not count or pop["Thermistor"]["nights"]!=count or pop["Pressure"]["known_positive"]!=pop["Thermistor"]["known_positive"]:
        raise ValueError("Require one common released night list and equal reference denominator")
    table=[]
    for k in keys:
        v=pop[k]
        table.append(f"| {names[k]} | {n(v['known_positive'])} | {n(v['able_to_output_known_positive'])} | "
                     f"{n(v['known_positive_no_output'])} | {n(v['detected'])} | {n(v['on_output_false_negative'])} | "
                     f"{pct(v['conditional_recall'])} | {pct(v['detected_over_all_known_positive'])} |")
    flow=d["same_released_nights_availability"]
    states=[]
    for k in keys:
        v=d["view_states"][k]
        e=d["populations"]["all_rebuilt_view_exposure"][k]
        states.append(f"| {names[k]} | {n(e.get('nights',0))} | {n(e.get('able_to_output_known_positive',0))}/{n(e.get('known_positive',0))} | {n(v.get('SCORED',0))} | "
                      f"{n(v.get('RELEASED_ZERO_KNOWN_OUTPUT',0))} | {n(270-v.get('SCORED',0)-v.get('RELEASED_ZERO_KNOWN_OUTPUT',0))} |")
    notes=d["native_companion_verification"]
    case_text="、".join(f"{k} 为 {v} 夜" for k,v in d["gate_states"].items())
    mode_rows="\n".join(table)
    status_rows="\n".join(states)
    text=f"""# 雅典两种原生气流输入的可用性与检出结果

冻结的 270 夜名单含 266 个原注册鼻压输入、4 个原注册热敏输入。直接检查 1,461 个原始 EDF 分段，每段都存在鼻压和热敏两个测量导联。每一路都使用自己的气流、血氧、胸带、腹带及原生归一化。每夜各自保留该传感器能够完整输入、且有人工呼吸参考的所有窗口。临床人员评分时能查看两路气流，公开人工事件表没有逐事件指定采用何种气流。独立人工评分覆盖未确立的 5 个其他 V3 原始 RML 未纳入这 270 夜。[雅典原论文](https://doi.org/10.1038/s41597-021-00977-w) · [ScienceDB 发布](https://doi.org/10.11922/sciencedb.00345)

## 同一批放行夜，各路实际能检出多少

两路都完成原始核验且通过训练波形去重的 {n(count)} 夜共有 {n(pop['Pressure']['known_positive'])} 个几何已知阳性中心。每个中心长 10 秒，位于 80 秒输入的第 40 至 50 秒。计数从每夜首尾各去除 15 分钟后开始。同一原始事件可能跨过多个中心。

| 输入 | 几何已知阳性 | 有有效输入的阳性 | 无有效输入的阳性 | 被检出的阳性 | 已出分但漏检 | 有效窗条件召回 | 检出占全部已知阳性 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
{mode_rows}

每路“几何已知阳性”都等于“无有效输入的阳性＋被检出的阳性＋已出分但漏检”。两路条件召回各用本路能出分的阳性作分母，最后一列采用同一批夜上全部已知阳性作分母。缺失输入没有生成预测。这里衡量原生输入质量、归一化、覆盖时间与模型共同作用下的实际表现。

![模型在雅典相同夜晚的已知阳性中心能否出分，以及出分后是否检出](native_views.png)

这 {n(count)} 夜中，{n(flow.get('shared_known',0))} 夜有两路共同的已知窗口，{n(flow.get('separate_nonoverlapping_known',0))} 夜两路均有已知窗口但时间不重叠，{n(flow.get('only_pressure_known',0))} 夜只有鼻压有可评分窗口，{n(flow.get('only_thermal_known',0))} 夜只有热敏有可评分窗口，{n(flow.get('neither_known',0))} 夜两路均无可评分窗口。共同窗固定其余三个输入不变的配对实验回答更换气流测量后同一时刻预测如何变化。

## 完整名单与质量核对

已验证原始 RML 标签几何的记录为 {n(d['reference_verified_nights'])}/270，覆盖 {n(d['verified_reference_geometric_centers'])} 个几何中心，其中有 {n(d['known_positive_across_all_verified_references'])} 个已知阳性。该全名单标签数与上表两路均完成的分母分别列出。冻结闸门快照中，{case_text}。实际性能只取完成独立训练重叠检查并放行的夜，保留每个来源夜及匿名分组键。

| 输入 | 原生输入及标签已复核的夜 | 已复核夜能出分阳性/全部已知阳性 | 通过闸门并实际出分的夜 | 已放行但零可评分窗的夜 | 其余名单夜 |
| --- | ---: | ---: | ---: | ---: | ---: |
{status_rows}

对已同时建好两路的 {n(notes.get('both_physical_companion_headers_identical',0))} 夜，检查了同一原始血氧、胸带和腹带分段的数字样本指纹。各传感器独立筛选质量合格的样本来计算原生归一化参数，胸带归一化结果在 {n(notes.get('Thor_normalized_differs',0))} 夜发生变化，腹带在 {n(notes.get('Abdo_normalized_differs',0))} 夜发生变化。

在上表两路均评估的 {n(count)} 夜中，鼻压 {n(pop['Pressure']['constant_flow_eligible'])}/{n(pop['Pressure']['strict_known_windows'])} 个已知有效窗的气流在 80 秒内精确恒定，热敏为 {n(pop['Thermistor']['constant_flow_eligible'])}/{n(pop['Thermistor']['strict_known_windows'])}。这些窗按冻结规则保留；结果文件另列恒定与变化窗口的混淆矩阵。通过原有样本级质量条件只能证明窗口具备可输入的四路数据，无法单凭恒定或端值确定传感器物理故障原因。

## 复现

模型使用 TimeBase H64，原权重 SHA-256 为 `7907cf40748054549bbf998f80537aa9ba7a3eb1058c232768feb3381e1ad8da`，阈值固定为 0.519871711730957。逐夜计划、归一化输入和概率串均用摘要绑定，独立核对程序按冻结阈值由私有概率重新计数。公开数据含汇总及校验和。[冻结协议](protocol.json) · [逐夜结果和原始分母]({a.result.name})

同一临床来源分组键的两种传感器结果配对，按分组键有放回抽取 5,000 次，给出阳性覆盖、条件召回和全已知阳性检出比例的描述性百分位区间。该附加分析在首批 48 夜后明确，只描述本队列内的重采样不确定性。呼吸参考有原始病历判读作用域，以上几何分母不能用于计算临床睡眠时间或 AHI。[按来源分组键的重采样](cluster_summary.json)

使用主配对任务的来源注册表、原始数据校验通过的源缓存和同一去重回执。除配对程序重建的热敏物理数据，少数原注册热敏或分段时钟有间隙的夜使用双分支来源缓存。原注册模态取真实注册四通道，另一路从经过原始 SHA 校验的四通道物理信号和掩码重新完成原生归一化。每夜的全几何标签依据两路原始参考掩码严格对齐。

```sh
python evaluate_views.py --protocol protocol.json --roster "$ATHENS_ROSTER" --dataset-root "$DATASET_ROOT" --source-code "$DATASET_CODE" --qc-root "$NATIVE_QC_ROOT" --paired "$PAIRED_WORK" --gate "$TRAINING_GATE" --frozen-runtime "$FROZEN_READER" --model "$FROZEN_RELEASE" --output "$PRIVATE_WORK"
python summarize_views.py --root "$PRIVATE_WORK" --roster "$ATHENS_ROSTER" --gate "$TRAINING_GATE" --protocol protocol.json --output results.json
python cluster_summary.py --results results.json --output cluster_summary.json
python plot_views.py --results results.json --output native_views.png
python write_report.py --result results.json --output README.md
```
"""
    a.output.write_bytes(text.encode("utf-8"))


if __name__=="__main__":
    main()
