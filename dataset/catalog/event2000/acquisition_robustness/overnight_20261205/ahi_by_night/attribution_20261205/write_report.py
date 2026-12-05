"""Render a Chinese audit report from completed aggregate result files."""
from pathlib import Path
import json

HERE=Path(__file__).resolve().parent
def read(name): return json.loads((HERE/name).read_text(encoding='utf-8'))
def pct(x): return '未评估' if x is None else f'{100*x:.2f}%'
def ratio(m): return f"{m['correct']}/{m.get('n',m.get('valid'))}（{pct(m['correct']/m.get('n',m.get('valid'))) }）"

def main():
    d=read('report_inputs.json'); ix={r['id']:r for r in d['sources']}
    b=read('benchmark/benchmark_attribution.json')
    q=read('quality_sensitivity/aggregate.json')
    lines=['# AHI 四分类 ACC 差距：逐项核查结果', '',
      '2026-12-05。目的：解释冻结 TimeBase 在新中心上的 AHI 分级为何低于历史 MESA/MrOS 结果。固定原模型、阈值和事件合并规则；没有根据新中心成绩训练或选阈值。', '',
      '**目前证据支持三个并存问题：参考与监督定义不同、有效观察时段不完整，以及可观察时段内的事件识别差异。已核验样本未见通道读取或时间轴实现错误。睡眠时长误差和窗口合并不能单独解释 MGH 的下降。**', '',
      '[Excel 核查表](AHI_ACC差距核查.xlsx) · [冻结方案](protocol.json) · [完成情况与待办](WORKLIST.json) · [数值索引](report_inputs.json)', '',
      '## 1. 先把比较对象和夜数固定', '',
      '下表保留原质控结果。雅典249夜短触顶敏感性得到的81.53% ACC在第5节单列，不替换原主结果。', '',
      '| 数据集 / 输入 | 固定夜数 | 全自动 ACC | 人工睡眠＋模型事件 ACC | 人工睡眠覆盖 | 多数类 ACC | 全自动平衡 ACC |',
      '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
    for row in d['main']:
        a,m=ix[row['auto']],ix[row['manual']]
        lines.append(f"| {row['dataset']} | {a['n']} | {pct(a['correct']/a['n'])} | {pct(m['correct']/m['n'])} | {pct(m['coverage'])} | {pct(a['majority'])} | {pct(a['balanced'])} |")
    lines += ['', 'SHHS 795 夜属于参与检查点选择的 VAL_SELECT 开发组，75.09% 不能称为独立测试 ACC。MESA/MrOS 为历史外部评估，官方参考已逐项核对；MrOS 两次访视可能来自同一人，统计区间按人共同重采样。当前未找到已认证的独立 SHHS 测试成绩。', '',
      '人工睡眠列属于诊断实验：使用人工分期约束事件并替换睡眠分母。覆盖为目标时段所保留的人工睡眠比例，不是 EDF 文件存在比例；各输入各自可用时段仍不同。不同参考定义的中心不可仅凭这些 ACC 排名。', '',
      '错误方向也不同：雅典鼻压的 81 个分级错误中，78 夜被分轻、3 夜被分重；MGH 的 490 个错误中，442 夜被分重、48 夜被分轻。雅典 210/249 夜本来就是重度，全部预测重度会有 84.34% ACC；这也说明应同时报告各级召回、平衡 ACC 和 AHI 误差，不能只看一个总体百分比。', '',
      '雅典原来源270夜中，249夜两路都有输出，14夜仅鼻压、4夜仅热敏、3夜两路都无输出。本轮固定原249个配对夜；原270夜全名单在无输出计未分对时，两路均为175/270（64.81%），与配对表分母不同。[原全名单可评性](../README.md)', '',
      'MGH 993 夜属于来源内复算，原评估回执仅 8 夜完成完整训练波形去重，本轮未扩大该认证范围。印度官方 83 夜属于工作表 88 夜的子集，双气流是相同原始夜，不能相加；伊朗使用已对齐的 66 夜，仅有正常和轻度，不能直接与旧 78 夜百分比相减。PSG-IPA 12 位评分者不增加原始夜数。', '',
      '其余来源保留原评估，不补造同域人工睡眠结果：UCDDB 25 夜和儿童 PSG9 8 夜缺可靠分期时间锚点；APSAA、OSASUD、Apnea-ECG 缺独立人工睡眠时长或分期；RichSleep 缺逐夜呼吸事件或参考 AHI；新生儿 Robin 缺独立分期。APSAA/OSASUD 的记录时长指数一致率不能冒充临床 AHI ACC。[缺失条件及原结果](../manual_sleep/README.md#缺少同步分期或呼吸事件时如何报告)', '',
      '[基准身份与参与者去重](benchmark/identity_audit.json) · [基准完整复算](benchmark/benchmark_attribution.json)', '',
      '## 2. 检查人工参考是不是同一种 AHI', '',
      '固定每夜预测，只更换评价参考，结果如下。原 XML 参考包含原命名为暂停／低通气的事件；未按官方降氧或觉醒规则重新筛选，也未将原 Unsure 候选补成低通气。它是定义敏感性对照，不能替代官方终点。', '',
      '| 数据集 | 预测方式 | 同批夜数 | 官方 AHI ACC | 原 XML 重建参考 ACC | 变化，百分点 |',
      '| --- | --- | ---: | ---: | ---: | ---: |']
    for row in d['reference_comparisons']:
        a,z=ix[row['official']],ix[row['raw']]
        lines.append(f"| {row['dataset']} | {row['method']} | {a['n']} | {pct(a['correct']/a['n'])} | {pct(z['correct']/z['n'])} | {100*(z['correct']/z['n']-a['correct']/a['n']):+.2f} |")
    lines += ['', 'MESA 的约 23 个百分点变化发生在同一份预测上，因此这里的变化直接来自评价参考的改变。它不能被解释为模型突然退化，也不能被拿来相减解释另一个中心的下降。', '',
      '再固定历史 MESA/MrOS 的各级召回率，仅改用雅典和 MGH 的严重度比例加权：官方参考分支为 84.91% 和 72.68%，原 XML 参考分支为 68.26% 和 53.10%。后者接近新中心现有读数，说明评价定义显著影响所见差距；原 XML 命名事件并未按跨中心统一临床规则重新判定，因此不能宣称已经公平统一终点，或模型泛化问题已经消失。Excel“病例比例对照”保留计算权重和两套区间。', '',
      'SHHS 训练标签与 MESA/MrOS 历史外部评估标签的 HDF 均来自项目处理过的 XML。冻结发布版训练就绪名单为 6,173 夜：SHHS1 4,260 夜、SHHS2 1,913 夜，不含 MESA/MrOS。预先固定的 10 夜中，重建 12,238,752 个标签样点全部一致；原命名暂停／低通气 1,178 个，调整后 771 个，其中移除 622 个原低通气、将 215 个 Unsure 改为低通气。保留或改名事件未发现时间移动。', '',
      '调整程序采用项目自己的血氧基线、后续下降和觉醒匹配实现，不能仅凭目录名认定与官方临床评分逐事件等价。抽样还发现降氧幅度略小于 3 的浮点边界候选；目前未量化其全队列性能影响，也未把它判定为已证实的错误。', '',
      '官方字段分别为：SHHS `ahi_a0h3a`，MESA/MrOS1 `nsrr_ahi_hp3r_aasm15`，MrOS2 `poahi3a`。此前笼统写作一个字段名的说明以本次核查为准。', '',
      '雅典/MGH 的参考由既有发布段 A/H 事件清单和人工睡眠时长重建，并非另一份独立发布的临床 AHI。清醒边界、事件资格及诊断/治疗范围仍须按原报告和敏感性分别核对。印度工作表参考先排除事件表标为 Wake 的行，而原窗口监督使用全部 A/H 区间后再按分期屏蔽；本轮已把这两种事件范围分开保存。', '',
      '[派生标签逐点复核](benchmark/adjusted_label_audit.json) · [历史调整记录与程序复核](benchmark/adjustment_receipt_audit.json)', '',
      '<ADJUSTED_XML_CHECK>', '',
      '## 3. 排查读取、时间轴和覆盖损失', '',
      '雅典 270 夜的 1,461 个 EDF 头文件、源时间轴、67,195 个事件及分期、最终窗口网格均已复核。另对 10 夜从空目录重建四通道，对 13 夜独立核对原始物理值和两路标准化，对 4 个适配代表进行独立 FIR 有效掩码计算。通过这些检查的数值完全一致。原始波形逐点检查为抽样，不能据此宣称全部夜或所有质控规则均已临床验证。', '',
      '| 雅典固定 249 夜鼻压 | 人工睡眠保留比例 |',
      '| --- | ---: |',
      '| EDF 实际存在 | 99.98% |',
      '| 鼻压逐样点有效 | 89.41% |',
      '| 四通道逐样点同时有效 | 78.16% |',
      '| 裁边后中央 10 秒四通道有效 | 58.46% |',
      '| 完整 80 秒四通道全部有效 | 33.69% |', '',
      '前 3 项基于未裁剪的来源时钟，后 2 项在原模型裁剪后的时间网格上统计，分母均为完整人工睡眠。主要损失来自短暂量程触顶、设备 ChannelFail，以及 80 秒上下文要求对短异常的放大。没有直接按低振幅一律剔除的规则，因此不能把全部丢窗都称为“把真实暂停当成坏信号”。', '',
      '这里的 80 秒是模型一次输入的长度，与整夜覆盖率 80% 的数据准入门槛是两件事。本轮检验既有名单的评估行为，没有修改训练准入门槛，也没有把恢复的窗口记成新增原始记录。', '',
      '[全249夜覆盖分解](reading/full_roster_coverage.json) · [独立读取证明](reading/README.md) · [核验范围与哈希](reading/verification_manifest.json)', '',
      '## 4. 分开检查睡眠分母和事件合并', '',
      'Excel 的“睡眠分母对照”依次保留全自动结果、限定到分期已知时段、只替换人工睡眠时长、再用人工睡眠门控事件。先固定可比分期范围，才能把后一步称为只替换分母。原模型和合并规则保持固定。下面进一步将模型阳性窗口替换为人工事件产生的窗口；每行两种窗口使用相同观察范围和人工睡眠。', '',
      '| 同一范围的对照 | 模型窗口 ACC | 人工窗口经原规则合并 ACC | 人工事件起点计数 ACC |',
      '| --- | ---: | ---: | ---: |']
    for row in d['oracles']:
        if '原XML' in row['dataset']: continue
        a,z,e=[ix[row[k]] for k in ['model','window','events']]
        lines.append(f"| {row['dataset']}（{a['n']} 夜） | {pct(a['correct']/a['n'])} | {pct(z['correct']/z['n'])} | {pct(e['correct']/e['n'])} |")
    lines += ['', '人工窗口对照沿用训练所用连续 5 秒阳性判据和原事件合并函数。它不是模型成绩，也不是保证可达到的性能上限。观察缺口、参考事件纳入定义和睡眠边界仍会影响结果。', '',
      'MGH 额外的标签屏蔽已定位：113,133 个 10 秒窗因为两份分期导出在一个 5 毫秒样点上不一致而被排除。该规则只影响监督可比范围，**不参与原全自动 AHI，因此不能解释原 50.65%**。保留旧人工分期范围时，模型仍为 555/993（55.89%），人工窗口经同一合并规则为 950/993（95.67%）；平均绝对 AHI 误差分别约 7.60 与 0.93 次/小时。继续排除真实未评分、短事件和未确定类型，只去掉已确认的导出边界差异，结论相同。', '',
      '这说明 MGH 此范围内的主要剩余差异发生在事件预测与人工标签之间，窗口合并本身不足以解释它。信号干扰、参考定义和跨中心输入分布仍可能同时影响预测，尚不能将余下差距全部归因于模型架构。', '',
      '对原先 185 个持续把中度判成重度的夜，40,621 个预测簇中 16,333 个没有与人工暂停／低通气相交，其中 6,384 个与 RERA 相交；单事件拆分只额外产生 164 簇。借人工标签删掉上述 RERA 关联簇，仍有 118 夜判为重度。既有 72 段波形检查还发现部分气流被高频成分主导。这些证据支持继续检查事件定义及信号干扰，但没有临床重评分，不能把无标签交叠直接等同临床误报。[185夜残余误差与波形抽样依据](window_oracle/residual_mgh.md)', '',
      '[人工窗口与边界测试](window_oracle/README.md) · [MGH 未知窗的全量审计](window_oracle/mgh_unknown_audit.json)', '',
      '## 5. 只改变一项质控，看覆盖能否改善模型结果', '',
      '事先确定只放行鼻压在同一 ADC 端点连续不足 1 秒的触顶，保留所有 ChannelFail、其他通道质控、80 秒完整要求、原标准化、原模型与阈值。所有原窗口沿用原概率，仅新增窗口重新推理，避免 BF16 批量运算差异混入比较。这是处理策略敏感性实验，没有修改训练准入标准。', '']
    if q['full_roster_complete']:
        s=q['full_roster'];a=s['coverage']['original'];z=s['coverage']['alternative']
        lines += [f"固定 249 夜全部完成。人工睡眠覆盖由 **{pct(a['ratio'])}** 变为 **{pct(z['ratio'])}**；有效目标窗由 {int(a['observed_centers']):,} 增至 {int(z['observed_centers']):,}。", '',
          '| 读出 | 原策略 ACC | 单项变化后 ACC | 净变化，百分点 | 配对 95% 区间，百分点 |',
          '| --- | ---: | ---: | ---: | --- |']
        for key,title in [('auto_all','全自动模型'),('manual','人工睡眠＋模型事件'),('oracle_observed','可见人工事件起点诊断')]:
            t=s['stages'][key];ci=t['paired_night_bootstrap_95_percentile_points']
            lines.append(f"| {title} | {pct(t['original']['accuracy'])} | {pct(t['alternative']['accuracy'])} | {t['accuracy_change_points']:+.2f} | [{ci[0]:+.2f}, {ci[1]:+.2f}] |")
        lines += ['', f"原共同窗口的呼吸及睡眠判断均未改变。全自动分级改善 {s['stages']['auto_all']['corrected']} 夜、变差 {s['stages']['auto_all']['worsened']} 夜。新增时段也可能连接原先分开的阳性簇，因此事件数变化不全是新增事件的检出。覆盖增加本身不等于这些触顶波形具有更好的可识别性。"]
        auto=s['stages']['auto_all']
        def balanced(m):
            cm=m['confusion']
            return sum(cm[i][i]/sum(cm[i]) for i in range(4) if sum(cm[i]))/sum(bool(sum(row)) for row in cm)
        lines += ['', f"全自动平衡ACC由{pct(balanced(auto['original']))}变为{pct(balanced(auto['alternative']))}，平均绝对AHI误差由{auto['original']['mean_absolute_error']:.2f}降至{auto['alternative']['mean_absolute_error']:.2f}次/小时。总体ACC仍低于本批全部判重度的84.34%；后者平衡ACC仅25%。本批正常/轻度仅3/7夜，少数等级结论仍不稳定。这项固定名单对照支持原质控策略是雅典结果偏低的重要来源之一，但不等于新策略已在独立资料上验证，也不能据此排除事件预测差异。"]
        t=s['technical_checks']
        lines += ['', f"数值复现单列：原窗口独立 GPU 回放的最大概率差为 {t['max_original_replay_probability_difference']:.6f}，事件数不同 {t['independent_original_replay_count_mismatches']} 夜，睡眠时长不同 {t['independent_original_replay_sleep_mismatches']} 夜，最终等级不同 {t['independent_original_replay_grade_mismatches']} 夜。该 BF16 数值差异未混入主配对结果，因为主结果复用了所有原窗口的缓存概率；没有声称两次 GPU 运算逐位一致。"]
    else:
        lines += [f"截至本次交付完成 {q['completed_nights']}/249 夜，完整名单尚未完成。已完成子集和预先固定的 10 夜技术样本均单列；不能将子集 ACC 当成 249 夜结果。"]
    lines += ['', '[完整质控敏感性结果](quality_sensitivity/aggregate.json) · [原始数字波形重建](quality_sensitivity/README.md) · [推理程序](quality_inference.py)', '',
      '## 6. 现在可以写进结论的原因', '',
      '| 原因 | 证据结论 | 尚不能声称什么 |',
      '| --- | --- | --- |']
    for r in d['reasons']:
        lines.append(f'| {r[1]} | {r[4]} | {r[5]} |')
    lines += ['', '各步骤改变的因素存在交互，不能把 ACC 的增减逐项相加，凑成一个“各原因贡献百分比”。类别重加权是描述性比较，也不能把设备、人群、标注规则的影响分离成因果效应。', '',
      '后续优先顺序：先核对事件持续时间、气流下降、降氧/觉醒、睡眠边界和诊断/治疗阶段；无法核对的参考规则按来源单列。将雅典短异常处理放在独立开发资料上确定，再用固定外部名单复验；MGH 对高误报夜按波形干扰、RERA／觉醒关联及真实暂停／低通气分组，由具备评分经验者复核。新的采集中心继续保留传感器、故障标记、事件定义和诊断／治疗段信息。', '',
      '## 复现与文件范围', '',
      '公开目录提供聚合统计、计算脚本、输入绑定与核验摘要。原始受试者标识、逐夜预测、源波形及逐夜绑定表保留在私有研究目录。人工窗口诊断不需要重训；质控敏感性需要原始 EDF 和相同冻结发布版本。', '',
      '- 模型：TimeBase H64，seed 42；呼吸权重 SHA256 `7907cf40748054549bbf998f80537aa9ba7a3eb1058c232768feb3381e1ad8da`。',
      '- 输入：气流、血氧、胸带、腹带，32 Hz、80 秒；预测中央第 40–50 秒，步长 10 秒。',
      '- 呼吸阈值 `0.519871711730957`，睡眠阈值 `0.5`；合并相邻锚点不超过 15 秒的阳性簇，清醒和观察缺口断开。',
      '- AHI 等级切点沿用 5、15、30 次/小时。平衡 ACC 为有参考样本各等级召回率的平均值。',
      '- [基准计算](benchmark/collect_benchmark.py)、[人工窗口计算](window_oracle/window_attribution.py)、[独立读取](reading/README.md)、[表格输入汇总](assemble_report.py)、[工作簿构建](build_workbook.mjs)。', '']
    extra=[]
    if (HERE/'benchmark/adjusted_xml_audit.json').is_file():
        adj=read('benchmark/adjusted_xml_audit.json')
        extra=['### 人工标签本身与官方参考的一致程度', '',
          '进一步核查全部6,337夜的原始和调整后XML；MESA全部1,874夜重建的呼吸窗口逐夜匹配HDF派生标签SHA，睡眠窗口逐夜匹配既有人工分期投影SHA，原合并读出完全复现。以下为人工标签链路诊断，不是模型成绩。', '',
          '| 队列 | 有官方参考夜数 | 原XML完整A/H对官方 | 调整后完整事件对官方 | HDF人工窗口对官方 |',
          '| --- | ---: | ---: | ---: | ---: |']
        for key,name in [('SHHS_development','SHHS开发组'),('mesa','MESA'),('mros1','MrOS1'),('mros2','MrOS2')]:
            g=adj['full_night_direct']['groups'][key];n=g['official_reference_nights'];r=g['against_official_reference']
            vals=[pct(r[k]['correct']/n) for k in ['raw_direct_full_sleep','adjusted_direct_full_sleep','hdf_window_oracle']]
            extra.append(f"| {name} | {n} | {' | '.join(vals)} |")
        extra += ['', 'MESA在同一已知可观察睡眠范围内，按人工事件起点、相交、中点计数，对官方的一致率分别为74.17%、74.33%、72.47%；转成原窗口再合并为72.04%。相交口径到窗口读出的变化为−2.295个百分点，配对95%区间−2.988至−1.654；它包含窗口离散化和合并，并受边界定义影响。中点口径的差为−0.427个百分点，区间包含0。', '',
          '同域内223,016个人工事件与睡眠时段相交，得到215,841个人工窗口簇，净少7,175（3.22%）。完整事件表的范围不同，不能用其全部差值当作纯合并损失。调整后完整事件本身与官方只有74.39%一致，进一步说明MESA人工标签与官方终点存在不一致。人工窗口分数也不能作为模型性能上限。', '',
          '全部6,337夜，原XML和调整后XML的A/H按精确起止时间、以及精确起止时间加类型两种定义检查，重复均为0，去重敏感性结果不变。原件中1个零时长Unsure候选单独记录，它不进入原A/H参考，也未进入调整后事件；没有删除整夜。这项注释内重复核查不代表跨记录或近似重复已经全部排除。', '',
          '[全量XML及同域闭合结果](benchmark/adjusted_xml_audit.json) · [补充方法与配对区间](benchmark/ADJUSTED_XML_AUDIT.md)']
    (HERE/'README.md').write_text('\n'.join(lines).replace('<ADJUSTED_XML_CHECK>','\n'.join(extra)),encoding='utf-8')

if __name__=='__main__':main()
