"""Render the complete fixed-roster nonpilot analysis in Chinese from its verified receipts."""
import argparse
from pathlib import Path

from prepare_extension import check, jsonread, sha


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('root',type=Path); a=p.parse_args(); d=a.root
    report=jsonread(d/'results.json'); adc=jsonread(d/'endpoint_results.json'); kinds=jsonread(d/'event_type_results.json')
    replay=jsonread(d/'replay_verification.json'); time=jsonread(d/'supervised_time.json'); admissions=jsonread(d/'admission_crosswalk.json')
    result_sha=sha(d/'results.json')
    check(result_sha==adc['frozen_report_sha256']==replay['published_result_sha256']==kinds['frozen_results_sha256']==admissions['paired_result_sha256'],'all summaries must refer to the same final result')
    check(report['status']=='complete' and report['canonical_denominator']==95,'complete registered release')
    g=report['groups']['all']; totals=time['source_verified_totals']; cov=g['source_coverage']; scored=g['scored_nights']
    check(scored==replay['scored_and_independently_replayed'] and replay['all_compared_probabilities_and_labels_exact'],'complete independent replay')
    n=report['disposition_counts']; pct=lambda x:f'{100*x:.2f}%'; num=lambda x:f'{x:,}'; lower,higher=g['leave_one_night_out_pooled_recall_diff_range']
    pooled=g['pooled']; pr=pooled['pressure']; th=pooled['thermal']; ci=g['paired_night_bootstrap_95_intervals']; dr=g['per_night_recall_direction']
    got=[r for r in report['records'] if r['status']=='scored']; fit=sum(r['nights'] for r in admissions['record_counts'] if r['strict_training_status']=='already_admitted' and r['validation_disposition']=='scored')
    lines=['# iSLEEPS 印度中心同夜双气流验证','',
        f"印度班加罗尔 NIMHANS 队列共有 100 份原始记录。5 夜已用于前期试验，这次在查看扩展推理结果前一次固定了其余 95 夜。{scored} 夜取得完整配对结果，{n.get('source_held',0)} 夜因原始数据或质量问题暂缓，{n.get('overlap_held',0)} 夜因未通过训练重叠审查而暂缓。原病例来自缺血性卒中患者，设备为 SOMNOscreen plus。原论文说明人工评分时可同时查看所有 PSG 通道。每夜只有一份呼吸事件表，未注明判读每个事件主要依赖哪一路气流。[原论文](https://doi.org/10.1038/s41597-026-06747-w) · [作者发布页面](https://india-data.org/dataset-details/0b801dfa-4e42-4ec6-9c56-c6892b907ed2)",'',
        f"推理在每夜的相同 80 秒上下文、相同 10 秒监督中心、相同参考标签、血氧、胸带和腹带上进行，仅替换鼻压（原始 256 Hz）或热敏（32 Hz）气流。冻结 TimeBase H64、seed 42，训练发布版 `7ccce9bf08a499c2`，阳性阈值 {report['threshold']}。两种采集条件都转换到 32 Hz；同一夜的两个输入视图仍计一条原始记录。[冻结名单](fixed95.json) · [预定分析](analysis_protocol.json)",'',
        '## 同一监督中心上的模型表现','',
        '| 指标 | 鼻压 | 热敏 |','|---|---:|---:|',
        f"| 检出阳性窗 / 人工阳性窗 | {num(pr['tp'])} / {num(pr['positive_windows'])} | {num(th['tp'])} / {num(th['positive_windows'])} |",
        f"| 误报窗 / 人工阴性窗 | {num(pr['fp'])} / {num(pr['tn']+pr['fp'])} | {num(th['fp'])} / {num(th['tn']+th['fp'])} |",
        f"| 阳性召回率 | {pct(pr['sensitivity'])} | {pct(th['sensitivity'])} |",
        f"| 阳性精确率 | {pct(pr['precision'])} | {pct(th['precision'])} |",
        f"| 阳性 F1 | {pr['positive_f1']:.3f} | {th['positive_f1']:.3f} |",
        f"| 平均精确率 AP | {pr['average_precision']:.3f} | {th['average_precision']:.3f} |",'',
        f"鼻压相对热敏的窗口召回率差为 {(pr['sensitivity']-th['sensitivity'])*100:+.2f} 个百分点。按夜成对重采样 10,000 次，95% 区间为 {100*ci['recall']['low']:+.2f} 至 {100*ci['recall']['high']:+.2f} 个百分点；依次去掉任一夜，召回率差为 {lower*100:+.2f} 至 {higher*100:+.2f} 个百分点。鼻压净多检出 {num(g['pressure_minus_thermal_true_positives'])} 个阳性窗，净增加 {num(g['pressure_minus_thermal_false_positives'])} 个误报窗。这些窗口可来自同一临床事件。",'',
        f"{g['with_positives']} 夜有人工阳性窗，鼻压召回率高于热敏的有 {dr['greater']} 夜，相同 {dr['same']} 夜，低于热敏 {dr['less']} 夜。对有阳性窗的每夜等权，鼻压的平均召回率为 {pct(g['equal_night_macro_recall_among_positive_nights']['pressure'])}，热敏为 {pct(g['equal_night_macro_recall_among_positive_nights']['thermal'])}。阳性率为零的夜保留在全体误报及精确率分母中。[逐夜结果及区间](results.json) · [逐夜召回率图](paired_recall.png)",'',
        '## 四通道覆盖率与可监督时长','',
        '| 原热敏四通道有效窗口覆盖率 | 评分夜 | 共同监督窗 | 阳性窗 | 鼻压召回率 | 热敏召回率 | 鼻压 F1 | 热敏 F1 |','|---|---:|---:|---:|---:|---:|---:|---:|']
    for key,label in [('lt70','<70%'),('70_to_lt80','70% 至 <80%'),('ge80','≥80%')]:
        h=report['groups'][key]; pm=h['pooled']['pressure']; tm=h['pooled']['thermal']
        lines.append(f"| {label} | {h['scored_nights']} | {num(pm['windows'])} | {num(pm['positive_windows'])} | {pct(pm['sensitivity'])} | {pct(tm['sensitivity'])} | {pm['positive_f1']:.3f} | {tm['positive_f1']:.3f} |")
    lines.extend(['',f"{scored} 个评分夜原有 {num(cov['all']['valid'])} 个几何中心，{num(cov['common']['valid'])} 个窗口同时通过两路输入质控，其中 {num(cov['common']['known'])} 个中心有确定标签。按整夜相加，{time['source_verified_nights']} 个通过源核查的夜共有 {totals['source_seconds']/3600:.2f} 小时原记录，原始热敏四通道按秒共同有效 {totals['native_thermal_four_channel_valid_seconds']/3600:.2f} 小时。已知标签对应的 80 秒上下文取并集为 {totals['common_known_input_union_seconds']/3600:.2f} 小时，互不重叠的 10 秒监督中心总计 {totals['common_known_center_seconds']/3600:.2f} 小时。[逐夜有效时长](supervised_time.json)",'',
        f"这一结果使用已登记的外部验证名单，保留中低覆盖率夜。{scored} 个评分夜中已有 {fit} 夜符合此前独立登记的严格训练准入，{scored-fit} 夜只在此次冻结验证中贡献对照。全批新增原始记录与新增训练记录均为 0。逐夜可查模型验证状态、原训练状态和准入失败原因。[原有训练清单交叉核对](admission_crosswalk.json)",'',
        '## 人工事件类型与源文件数字端点','',
        '| 支持原人工阳性中心的事件 | 评分夜有该类型 | 阳性窗 | 鼻压检出 | 热敏检出 | 鼻压召回率 | 热敏召回率 |','|---|---:|---:|---:|---:|---:|---:|'])
    for k,label in [('apnea_only','仅呼吸暂停'),('hypopnea_only','仅低通气'),('both','两类分别满足'),('cross_family_adjacent','相邻两类合并才满足')]:
        v=kinds['groups'][k]; rr=lambda x:'—' if x is None else pct(x)
        lines.append(f"| {label} | {v['nights_contributing']} | {num(v['common_known_positive'])} | {num(v['pressure_tp'])} | {num(v['thermal_tp'])} | {rr(v['pressure_recall'])} | {rr(v['thermal_recall'])} |")
    ex=adc['exposure_and_performance']['rail_1s_input']; native_rails=adc['native_endpoint_runs']
    lines.extend(['', '以上按原人工表的呼吸暂停、低通气进行分组，每个阳性中心需包含连续至少 5 秒标记；同一名二分类器对所有窗口输出同一种呼吸事件概率。此分解在首批 45 夜整体结果已知后登记。缺少逐传感器独立的人工重评分，无法分离传感器信息量和其对参考评分本身的影响。[分组规则](event_type_protocol.json) · [类别核对](event_type_results.json)','',
        f"从未重采样的原始 EDF 检查连续至少 1 秒等于通道数字上端或下端的区段。鼻压 {native_rails['pressure']['1']['records_any_run']} 夜、热敏 {native_rails['thermal']['1']['records_any_run']} 夜出现这种平台。已知标签的输入中，仅鼻压触及平台 {num(ex['pressure_only']['supervised_windows'])} 窗（阳性 {num(ex['pressure_only']['positive_windows'])}），仅热敏 {num(ex['thermal_only']['supervised_windows'])} 窗（阳性 {num(ex['thermal_only']['positive_windows'])}），两者同时 {num(ex['both']['supervised_windows'])} 窗。以连续 10 秒为阈值，鼻压和热敏分别有 {native_rails['pressure']['10']['records_any_run']} 与 {native_rails['thermal']['10']['records_any_run']} 夜出现。原文件数字端点能够直接观测，物理传感器饱和、脱接或其他硬件原因缺少独立判读。阳性暴露数很少。[端点分析规则](rail_protocol.json) · [分母与表现](endpoint_results.json)",'',
        '## 暂缓与重复核查','',
        '12 夜暂缓中有 7 夜缺少腹带，SN1 的四路信号整夜恒定且血氧单位有问题，SN2 的血氧量纲待核实；SN28 是 SN15 的重复发布。SN42 和 SN57 已完成 MESA、MrOS 波形复核，源质量审查发现部分原监督输入包含未被掩码排除的瞬态或 ADC 限幅，沿用此前暂缓决定。选择性排除意味着本结果对更严重的采集失真证据有限。[95 夜源核查](source/native_summary.json)','',
        f"每个评分夜都用原登记四通道记录与 5,542 个 MESA、MrOS1 和 MrOS2 原记录筛过重复，另与 6,173 个 SHHS 拟合夜及 122 个训练人群其他访视比过波形。鼻压与热敏来自同一原始 EDF，训练重叠审查绑定原先登记的四通道记录。本次仅评价冻结模型；匿名观测队列间没有可统一核查受试者身份的主键。{scored} 夜已从原始 EDF 与工作簿重新读取并在同一台 GPU 独立运行两遍，全部窗口标签、压力与热敏概率哈希、逐夜指标一致。[训练集去重回执](final_bound.json) · [独立复算](replay_verification.json)",'',
        '## 复算与读取','',
        '固定名单中列出每个 EDF 和工作簿的官方文件链接与 SHA-256。源读取需要原项目的 32 Hz 适配器、原始数据及完整 LFS 文件；推理还需冻结权重、本机验证回执和该版本执行代码。源读取程序先核对官方字节哈希、同步胸腹带和血氧、每夜参考标签与原适配计划。推理程序按已放行名单分夜读取，预测暂存于本机。以上 JSON 只提供验证凭据与汇总。','',
        '```sh','python prepare_extension.py --dataset DATASET --raw RAW_EDF_XLSX --roster fixed95.json --output source',
        'python bind_gate.py --roster fixed95.json --native source/native_summary.json --input ORIGINAL_PUBLIC_GATE.json --output final_bound.json',
        'python score_extension.py --roster fixed95.json --native source/native_summary.json --gate final_bound.json --analysis-protocol analysis_protocol.json --dataset DATASET --raw RAW_EDF_XLSX --pair-runtime PAIR_RUNTIME.py --frozen-runtime FROZEN_RUNTIME.py --pilot-code ISLEEPS_PILOT_CODE --model-root LOCAL_FROZEN_RELEASE --local-model-receipt LOCAL_MODEL_RECEIPT.json --source-python ORIGINAL_SOURCE_PYTHON --output PRIVATE_SCORING',
        'python aggregate_extension.py --roster fixed95.json --native source/native_summary.json --gate final_bound.json --analysis-protocol analysis_protocol.json --pair-runtime PAIR_RUNTIME.py --frozen-runtime FROZEN_RUNTIME.py --scored PRIVATE_SCORING --output results.json','```',''])
    coverage=jsonread(d/'deployment_coverage.json')
    check(coverage['results_sha256']==result_sha,'deployment coverage bound to final result')
    c=coverage['totals']; s=coverage['sensors']
    coverage_note=(f"在 {num(c['all_positive'])} 个标签确定的原始阳性中心中，{num(c['absent_positive'])} 个因输入质量条件未获得预测。"
        f"两种输入的可输出中心完全相同。按所有已知阳性中心计算，鼻压实际检出 {pct(s['pressure']['all_known_positive_capture'])}，"
        f"热敏为 {pct(s['thermal']['all_known_positive_capture'])}。该事后核算限于 {scored} 个源核查通过的夜。[覆盖与全部阳性分母](deployment_coverage.json)")
    idx=lines.index('## 人工事件类型与源文件数字端点')
    lines[idx:idx]=[coverage_note,'']
    idx=lines.index('## 复算与读取')
    lines[idx:idx]=['现有训练集波形筛查以连续 600 秒片段为主。其他队列中已观察到同一原件在重掩码后能漏过这种筛查，因此无法用这份回执排除任意稀疏片段的重叠。','']
    out='\n'.join(lines).replace('同一名二分类器','同一个二分类器').replace('；','。')
    (d/'README.md').write_text(out,encoding='utf8')


if __name__=='__main__':
    main()
