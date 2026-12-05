"""Write a compact audit report from completed aggregate results only."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def score(group, name):
    item = group['readouts'][name]
    return f"{item['correct']}/{group['nights']}（{100*item['accuracy_fixed_roster']:.2f}%）"


def main():
    ath = json.loads((HERE/'athens_aggregate.json').read_bytes())
    mgh = json.loads((HERE/'mgh_aggregate.json').read_bytes())
    groups = [('雅典鼻压', ath['views']['Pressure']), ('雅典热敏', ath['views']['Thermistor']), ('MGH 气流', mgh['all'])]
    lines = ['# 人工事件转换为原始窗口后，AHI 会变化多少', '',
        '本轮固定旧模型权重、呼吸阈值、四通道有效窗和 15 秒事件簇合并规则；不重新推理 GPU、不拟合任何参数。雅典与 MGH 读取既有逐窗概率；补充来源复用旧逐夜模型计数并重建同一睡眠暴露。用模型原始标签函数把人工暂停／低通气转成窗口，再调用同一个冻结解码函数。人工标签读出是误差归因对照，不能称为模型性能上限。', '',
        '## 同一批夜与同一观察范围', '',
        '下表模型窗口、人工窗口和两种人工事件计数均使用完全相同的时段和人工睡眠分母。时段须有原四通道合格输入、完整人工分期、已知呼吸事件标签。未知标签排除，绝不作为阴性。参考等级沿用整段原始来源事件数除以整段人工睡眠时长。', '',
        '| 中心 | 原全自动 | 模型窗口＋人工睡眠 | 人工窗口＋人工睡眠 | 人工事件起点＋人工睡眠 | 与人工睡眠时段相交的人工事件 |',
        '| --- | ---: | ---: | ---: | ---: | ---: |']
    for name, g in groups:
        lines.append('| '+name+' | '+' | '.join(score(g,k) for k in ('automatic','model_window_clusters','source_window_clusters','source_event_onset_sleep','source_event_intersects_sleep'))+' |')
    lines += ['', '原全自动保留原观察范围，用于重放旧结果；标签排除前后的差不可直接视作纯模型变化。另保存 `manual_sleep_previous`，它在不额外排除事件未知窗时重放先前人工睡眠主结果。', '',
        '## 窗口合并与模型预测各改变多少计数', '',
        '| 中心 | 同域模型事件簇 | 同域人工窗口簇 | 人工事件起点数 | 相交人工事件数 | 人工窗口粘连少计 | 人工窗口拆分多计 |',
        '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
    for name, g in groups:
        c, graph = g['counts_totals'], g['source_window_graph_totals']
        vals = [c['model_window_clusters'],c['source_window_clusters'],c['onset_sleep'],c['intersects_sleep'],graph.get('merged_missing',0),graph.get('split_extra',0)]
        lines.append('| '+name+' | '+' | '.join(f'{x:,}' for x in vals)+' |')
    lines += ['', '粘连、拆分按原始事件与簇的正时长交叠图判断，保留一对多、多对一及复杂连通分量；不强行做一对一匹配。没有足够 5 秒连续阳性落入目标窗的事件可能没有人工窗口簇，因此不能只用粘连数解释全部计数差。逐组完整分解见聚合 JSON。', '',
        '## 边界与未知标签', '',
        '| 中心 | 原质控目标窗 | 额外排除事件未知窗（分期已知中） | 同域人工睡眠覆盖 | 相交但起点在外的事件 |',
        '| --- | ---: | ---: | ---: | ---: |']
    for name,g in groups:
        x=g['exposure_totals']
        lines.append(f"| {name} | {x['qc_windows']:,} | {x['event_unknown_among_stage_known']:,} | {100*g['exact_manual_sleep_coverage']:.2f}% | {g['boundaries_totals']['visible_event_onset_outside']:,} |")
    lines += ['', '起点口径仅计起点落入有效且人工睡眠的目标窗。相交口径只要与这些时段有正时长交叠就计一次，同一源事件跨多个缺口仍只计一次。两者分母均为同一组 10 秒人工睡眠窗，区别反映片段边界，并非两个不同模型。额外提供事件中点和已知时段全部起点口径作为敏感性检查。', '']
    unknown_path=HERE/'mgh_unknown_audit.json'
    if unknown_path.exists():
        unknown=json.loads(unknown_path.read_bytes()); counts=unknown['counts']
        lines += ['## MGH 事件未知窗的来源与同一旧观察范围的复核', '',
            '原注册已知性规则先要求原始 WFDB 与 MAT 的分期代码在每个 200 Hz 样点一致；任何 5 毫秒差异使整秒未知，继而使中央 10 秒未知。这是监督标签的保守屏蔽规则，未使用挑战赛 arousal 任务的 −1 掩码。旧整夜自动 AHI 只用信号质控选窗，所以这条规则不解释旧全自动 AHI 为何低，它会改变本轮额外收紧的比较范围。', '',
            f"逐样点重建 {counts['nights']} 夜全部注册未知窗。原 MAT 分期已知中额外排除 {counts['extra_unknown_among_mat_stage_known']:,} 窗，其中触及已定义分期导出差异 {counts['nonexclusive_extra_windows_defined_stage_export_disagreement']:,} 窗，触及 WFDB 未评分 {counts['nonexclusive_extra_windows_wfdb_unscored']:,} 窗，短 A/H 标注 {counts['nonexclusive_extra_windows_short_AH_annotation']:,} 窗，未映射呼吸类型 {counts['nonexclusive_extra_windows_unknown_respiratory_type']:,} 窗。以上原因允许重叠，互斥归因保存在 JSON。", '',
            '| 对照范围 | 模型窗口＋人工睡眠 | 人工窗口＋人工睡眠 | 人工事件起点＋人工睡眠 | 相交人工事件 |',
            '| --- | ---: | ---: | ---: | ---: |']
        variants=[('原注册已知性，保守范围',mgh['all']),
                  ('两导出均已定义，保留已确认分期边界差异',unknown['native_defined']),
                  ('原 MAT 已知范围，完整 A/H 列表几何敏感性',unknown['geometric_AH_list_original_stage_scope'])]
        for name,g in variants:
            lines.append('| '+name+' | '+' | '.join(score(g,k) for k in ('model_window_clusters','source_window_clusters','source_event_onset_sleep','source_event_intersects_sleep'))+' |')
        lines += ['', '第二行继续排除未评分、短 A/H 和未确定呼吸类型，只移除分期导出代码不一致的屏蔽。第三行保留旧人工分期主结果的观察范围，以原 A/H 标注列表的几何关系形成二值窗口；这项敏感性不宣称全部无标注片段已被临床确定为阴性。三版参考定义和逐夜结果分别保存，不修改原标签或主结果。', '',
                  '[MGH 未知原因与三版读出](mgh_unknown_audit.json) · [原生样点核查代码](audit_mgh_unknowns.py)', '']
    extra_path=HERE/'extra_dataset_aggregate.json'
    if extra_path.exists():
        extra=json.loads(extra_path.read_bytes())
        lines += ['## 其他已具备同步人工分期的来源', '',
            '下列固定名单复用旧模型在人工睡眠下的逐夜事件数和分母，另将源事件列表转成原窗口并解码。重建时长、有效窗数、参考事件数均与旧诊断一致。旧小队列没有保留两头逐窗概率，因此没有重新推理，也不生成模型逐事件交叠图。', '',
            '| 来源与参考 | 夜数 | 模型＋人工睡眠 | 原全部 A/H 人工窗口 | 旧 AHI 睡眠事件范围人工窗口 |',
            '| --- | ---: | ---: | ---: | ---: |']
        for group in extra['groups']:
            n=group['nights'];m=group['metrics']
            values=[]
            for key in ['model_with_manual_sleep','manual_windows_original_all_AH_scope','manual_windows_AHI_reference_sleep_event_scope']:
                x=m[key];values.append(f"{x['correct']}/{n}（{100*x['accuracy_fixed_roster']:.2f}%）")
            lines.append('| '+group['group_id']+' | '+str(n)+' | '+' | '.join(values)+' |')
        lines += ['', '印度官方 83 夜与工作表 88 夜是重叠名单，两个气流版本也不是新增样本。官方 AHI 与工作表重建等级在同一 83 夜中有 61 夜一致。原窗口标签保留所有 A/H 区间，再按人工睡眠门控；旧 AHI 参考事先剔除事件表标成 Wake 的事件。使用全部 A/H 后，88 夜 153,380 个原已知窗口标签逐个一致；睡眠事件范围版有 323 个标签差异，已单列。', '',
            '伊朗仅使用此前时钟核查通过的 66 夜，参考只有正常和轻度。PSG-IPA 呼吸组 5 夜的 12 名评分者分别生成窗口和解码，再取每夜 AHI 中位数；没有混合评分者标签，也没有把它们计成 60 夜。临床组另有 5 夜。没有给缺独立分期／参考的 APSAA 等来源新增临床 AHI。', '',
            '[统一补充来源数据](extra_dataset_aggregate.json) · [计算与旧结果核对](other_sources.py)', '']
    lines += ['## 方法与核对', '',
        '- 模型发布版本 `7ccce9bf08a499c2`，TimeBase H64 seed 42。呼吸阈值固定 `0.519871711730957`。',
        '- 人工事件以 `onset <= i/32 < end` 投影到 32 Hz，重叠／相接的阳性样点取并集。调用原 `data.original_binary_targets`，要求中央 10 秒内出现连续 160 个阳性样点；不使用“累计 5 秒”替代。',
        '- 窗口概率、人工标签、人工睡眠均走同一个 `inference.point_prediction`。同一连续睡眠段内阳性锚点间距不超过 15 秒合并，缺口与清醒断开。',
        '- 雅典逐窗人工标签对照原 `labels.npz`；MGH 对照已登记计划，并重新核对源事件文件及原 200 Hz 起止索引。所有已知标签必须完全一致才出结果。',
        '- 原自动与原人工睡眠的事件数、睡眠秒数、AHI 和等级逐夜重放；旧主结果正确数断言为雅典自动 168/171、人工分期 164/172，MGH 自动 503、人工分期 555。',
        '- 合成测试覆盖连续／累计时长差异、160 样点边界、相接／单样点缺口、两个事件粘连、观察缺口拆分、未知阳性排除及半开区间边界。',
        '- 原始夜标识、文件绑定哈希与逐夜结果保存在 `private/`。公开文件仅含聚合统计和读取／计算代码。', '',
        '[雅典聚合结果](athens_aggregate.json) · [MGH 聚合结果](mgh_aggregate.json) · [运行回执](run_receipt.json) · [合成测试](test_receipt.json) · [共享计算代码](window_attribution.py) · [队列读取代码](run_window_attribution.py)', '']
    (HERE/'README.md').write_text('\n'.join(lines),encoding='utf-8')


if __name__ == '__main__':main()
