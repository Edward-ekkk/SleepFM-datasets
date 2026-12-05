"""Add paired participant CIs and a bounded report to existing XML-only audits."""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_bytes())
def write(p,obj):Path(p).write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
def quant(a):return np.percentile(a,[2.5,97.5]).tolist()

def paired(scope,rows):
    eligible=[r for r in rows if r['official_reference']['available']]
    success=[r for r in eligible if r['status']=='PASS']
    assert success
    keys=list(success[0]['analysis']['ahi'])
    people,pi=np.unique([r['canonical_person_id'] for r in eligible],return_inverse=True)
    nper=np.bincount(pi,minlength=len(people))
    rng=np.random.default_rng(20261205);boot=rng.integers(0,len(people),size=(2000,len(people)));den=nper[boot].sum(axis=1)
    pc={};accs={}
    for k in keys:
        corr=np.array([r['status']=='PASS' and r['analysis']['grade'][k]==r['official_reference']['grade'] for r in eligible])
        pc[k]=np.bincount(pi,weights=corr,minlength=len(people));accs[k]=pc[k][boot].sum(axis=1)/den
        # Preserve matched-success means, but explicitly add fixed-roster ACC.
        scope['readouts'][k].update(accuracy_all_eligible_fixed_roster=float(corr.mean()),
                                    accuracy_cluster_bootstrap_95ci=quant(accs[k]))
    scope['paired_accuracy_changes_pp']={}
    for a,b in [('source_window_clusters','source_event_onset_sleep'),('source_window_clusters','source_event_intersects_sleep'),('source_window_clusters','source_event_midpoint_sleep'),('model_window_clusters','source_window_clusters')]:
        scope['paired_accuracy_changes_pp'][a+'_minus_'+b]=dict(value=float(100*(pc[a].sum()-pc[b].sum())/len(eligible)),
                                                              cluster_bootstrap_95ci=quant(100*(accs[a]-accs[b])))
    scope['event_count_differences']={}
    for direct in ['onset_sleep','intersects_sleep','midpoint_sleep']:
        diff=np.array([r['analysis']['counts']['source_window_clusters']-r['analysis']['counts'][direct] for r in success])
        scope['event_count_differences']['source_window_minus_'+direct]=dict(total=int(diff.sum()),mean=float(diff.mean()),median=float(np.median(diff)),p05=float(np.percentile(diff,5)),p95=float(np.percentile(diff,95)))
    scope['bootstrap']=dict(unit='canonical participant',replicates=2000,seed=20261205,eligible_nights=len(eligible),participants=len(people))
    return scope

def main():
    fullpath=HERE/'adjusted_direct_attribution_all.json';scopepath=HERE/'adjusted_scope_bridge_mesa.json';rows_path=HERE/'private/adjusted_scope_mesa.jsonl'
    full=read(fullpath);scope=read(scopepath);rows=[json.loads(s) for s in rows_path.read_text().splitlines()]
    assert sha(rows_path)==scope['private_rows_sha256']
    assert len(rows)==1874
    prior=read(HERE/'benchmark_attribution.json')
    assert full['scope']['registered_nights']==6337
    assert full['source_rows_sha256']==scope['source_rows_sha256']==prior['source_rows_sha256']
    for c,g in full['groups'].items():
        old=prior['groups'][c]
        assert g['official_reference_nights']==old['official_reference_nights']
        for method in ['original_auto','manual_sleep','hdf_window_oracle']:
            assert g['against_official_reference'][method]['correct']==old['readouts'][method]['correct']
    for c,s in scope['groups'].items():paired(s,[r for r in rows if r['cohort']==c])
    direct_private=HERE/'private/adjusted_direct_all.jsonl'
    assert sha(direct_private)==full['private_rows_sha256']
    drows=[json.loads(s) for s in direct_private.read_text().splitlines()]
    duplication=read(HERE/'annotation_duplicate_audit.json')
    dup_private=HERE/'private/annotation_duplicate_rows.jsonl'
    assert sha(dup_private)==duplication['private_rows_sha256']
    assert duplication['source_rows_sha256']==full['source_rows_sha256']
    dlookup={r['record_id']:r for r in drows}
    for line in dup_private.read_text().splitlines():
        r=json.loads(line);direct=dlookup[r['record_id']]
        assert r['status']==direct['status']=='PASS'
        for label in ['raw','adjusted']:
            assert r[label]['xml_sha256']==direct[label+'_xml_sha256']
            assert r[label]['end_and_duration_duplicate_counts_agree']
    integrity={}
    for c in ['shhs1','shhs2','SHHS_development','mesa','mros1','mros2','MESA_MrOS_pooled']:
        selected=[r for r in drows if r['cohort']==c or (c=='SHHS_development' and r['cohort'].startswith('shhs')) or (c=='MESA_MrOS_pooled' and r['cohort'] in ['mesa','mros1','mros2'])]
        valid=[r for r in selected if r['status']=='PASS']
        keys=['duplicate_raw_named_events','duplicate_adjusted_named_events','duplicate_raw_named_intervals','duplicate_adjusted_named_intervals','invalid_raw_unsure_excluded_from_candidate_analysis','adjusted_interval_without_identical_raw_candidate','raw_apnea_removed']
        integrity[c]=dict(registered_nights=len(selected),successful_nights=len(valid),
                          counts={k:sum(r['counts'].get(k,0) for r in valid) for k in keys},
                          affected_nights={k:sum(r['counts'].get(k,0)>0 for r in valid) for k in keys})
    # Record successful exact closure without claiming waveform or clinical equivalence.
    out=dict(schema='adjusted_xml_attribution_complete_v1',full_night_direct=full,matched_scope=scope,
             annotation_integrity_all_registered=integrity,
             annotation_exact_duplicates=duplication,
             provenance=dict(direct_aggregate_sha256=sha(fullpath),scope_aggregate_sha256=sha(scopepath),script_sha256=sha(__file__)),
             status='COMPLETE_WITH_REPORTED_FAILURES' if full['scope']['failed'] or any(s['failed_nights'] for s in scope['groups'].values()) else 'COMPLETE',
             claims=['Training READY records are SHHS only; MESA/MrOS adjusted labels belong to historical external evaluation.',
                     'Only matched-scope adjusted-source direct events vs reconstructed source windows isolate the 10-second label/readout transformation on this adjusted event set.',
                     'Complete-night adjusted-event vs official AHI agreement remains a reference-definition diagnostic, not model ACC.',
                     'No claim of harmonized clinical event qualification is made.'])
    write(HERE/'adjusted_xml_audit.json',out)
    lines=['# 调整后事件的完整 AHI 与同范围窗口对照','',
      '本补充只读取已有 XML、预测缓存及冻结标签哈希；不读波形、不训练、不调整阈值。官方参考、项目调整后事件及原 XML 命名事件分别报告。','',
      '## 完整夜事件对照','',
      '下表是同一批有官方 AHI 的夜。前两列直接统计完整事件，统一除以先前核验的完整人工睡眠时长；HDF 列保留原有已知窗口、睡眠门控及观察时段分母。各列不能直接相减称为纯合并损失。','',
      '| 队列 | 官方参考夜数 | 原 XML 完整事件等级一致率 | 调整后完整事件等级一致率（95% CI） | HDF 人工窗口原读出 | 调整后完整事件 AHI MAE |','|---|---:|---:|---:|---:|---:|']
    for c,label in [('SHHS_development','SHHS 开发组'),('mesa','MESA'),('mros1','MrOS 访视 1'),('mros2','MrOS 访视 2')]:
        g=full['groups'][c];m=g['against_official_reference'];a=m['adjusted_direct_full_sleep'];ci=a['accuracy_cluster_bootstrap_95ci']
        lines.append(f"| {label} | {a['n']} | {m['raw_direct_full_sleep']['acc']:.2%} | {a['correct']}/{a['n']}，{a['acc']:.2%}（{ci[0]:.2%}–{ci[1]:.2%}） | {m['hdf_window_oracle']['acc']:.2%} | {a['ahi_mae']:.3f} |")
    lines+=['','SHHS 为检查点选择开发组，不能视作独立测试。MESA/MrOS 为历史外部评估组，未参与这次冻结模型的训练。',
       '', '## MESA 严格同范围对照','']
    g=scope['groups']['mesa'];lines.append(f"固定 1,874 夜中，{g['successful_nights']} 夜通过：重建呼吸窗口和睡眠窗口均逐夜匹配既有标签 SHA，调整后 XML 窗口经原解码器的计数与旧 HDF 人工窗口计数相同。失败 {g['failed_nights']} 夜，保留在清单及失败统计中。该检查没有读取原始信号，不能替代信号读取核验。")
    lines+=['','下表共同使用原输入有效且人工分期/事件标签已知的 10 秒窗口；睡眠窗需至少 5 秒人工睡眠，分母统一为这些睡眠窗口数乘 10 秒。直接事件按相交或起点计数，均保持事件身份，不合并事件。','',
      '| 读出 | 正确/可评估夜 | 官方 AHI 四分类一致率（95% CI） | AHI MAE |','|---|---:|---:|---:|']
    for k,label in [('source_event_onset_sleep','调整后人工事件起点落入共同睡眠时段'),('source_event_intersects_sleep','调整后人工事件与共同睡眠时段相交'),('source_event_midpoint_sleep','调整后人工事件中点落入共同睡眠时段'),('source_window_clusters','调整后人工事件→原10秒标签→原合并器')]:
        m=g['readouts'][k];ci=m['accuracy_cluster_bootstrap_95ci'];lines.append(f"| {label} | {m['correct']}/{g['nights']} | {m['accuracy_all_eligible_fixed_roster']:.2%}（{ci[0]:.2%}–{ci[1]:.2%}） | {m['mean_absolute_error']:.3f} |")
    a=g['paired_accuracy_changes_pp']['source_window_clusters_minus_source_event_intersects_sleep'];ci=a['cluster_bootstrap_95ci'];d=g['event_count_differences']['source_window_minus_intersects_sleep']
    lines+=['',f"在共同睡眠时段，窗口读出相对相交事件计数的 ACC 变化为 {a['value']:+.3f} 个百分点（配对参与者 bootstrap 95% CI {ci[0]:+.3f} 至 {ci[1]:+.3f}），计数总差 {d['total']:+d} 次。这一项包含 10 秒标签量化与合并规则的共同影响；边界事件分别用起点/相交/中点做敏感性对照。",'',
      '## 原事件成员变化','', '| 队列 | 原命名 A/H | 调整后 A/H | 删除原低通气 | Unsure 转低通气 | 删除原暂停 | 无相同原候选区间的调整后事件 |','|---|---:|---:|---:|---:|---:|---:|']
    for c,label in [('SHHS_development','SHHS 开发组'),('mesa','MESA'),('mros1','MrOS 访视 1'),('mros2','MrOS 访视 2')]:
        v=full['groups'][c]['event_change_counts'];lines.append('| '+label+' | '+' | '.join(str(v.get(k,0)) for k in ['raw_named_AH','adjusted_named_AH','raw_hypopnea_removed','unsure_converted_to_hypopnea','raw_apnea_removed','adjusted_interval_without_identical_raw_candidate'])+' |')
    all_dup=duplication['groups']['all_registered']
    lines+=['', '## 注释内部的精确重复','',
      f"另对全部 {all_dup['registered_nights']} 夜逐夜检查原 XML 和 adjusted XML 的精确 (起点,终点,类型) 及 (起点,终点) 重复，终点由 Start+Duration 计算。原 XML 两种重复次数分别为 {all_dup['raw']['counts']['exact_onset_end_type_duplicates']}、{all_dup['raw']['counts']['exact_onset_end_duplicates']}；adjusted 两种分别为 {all_dup['adjusted']['counts']['exact_onset_end_type_duplicates']}、{all_dup['adjusted']['counts']['exact_onset_end_duplicates']}。同时确认 Start/Duration 与起止时间两种精确去重的计数逐夜一致。原列表计数保留；去重敏感性见完整 JSON 的 unique_type / unique_interval 读出。",
      '',f"原始候选中有 {all_dup['raw']['counts']['invalid_unsure_excluded']} 个无效时长 Unsure，单独记录并从候选比较排除；它本就不计入本轮命名 A/H 参考。没有据此删除整夜或修改官方/模型读出。",
      '', '事件时间按原始 Start/Duration 精确匹配，并核对原 XML SHA。现存调整后标签体现项目筛选规则；目录中的 AASM 名称不证明与官方临床资格判定等价。历史生成器执行版本仍未完全恢复。不能将此结果直接解释成新中心泛化差距的独立贡献。', '',
      '[聚合统计与配对区间](adjusted_xml_audit.json) · [完整事件代码](adjusted_direct_attribution.py) · [同范围闭合代码](adjusted_scope_bridge.py) · [汇总代码](finalize_adjusted_audit.py)', '']
    (HERE/'ADJUSTED_XML_AUDIT.md').write_text('\n'.join(lines))
    readme=HERE/'README.md';text=readme.read_text();marker='[调整后 XML 完整事件与同范围窗口核查](ADJUSTED_XML_AUDIT.md)'
    if marker not in text:readme.write_text(text+'\n## 调整后事件补充核查\n\n'+marker+'，含全基准完整事件对照及 MESA 逐窗 SHA 闭合验证。\n')
    print(json.dumps(dict(status=out['status'],mesa_closed_nights=g['successful_nights'],paired=a,script_sha256=sha(__file__))))

if __name__=='__main__':main()
