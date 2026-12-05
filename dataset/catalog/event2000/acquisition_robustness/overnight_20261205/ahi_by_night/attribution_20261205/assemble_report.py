"""Build readable workbook inputs from completed aggregate evidence only."""
from datetime import datetime, timezone
import json
from pathlib import Path
from urllib.parse import urljoin
import numpy as np

HERE=Path(__file__).resolve().parent
PUB='https://github.com/Edward-ekkk/SleepFM-datasets/blob/main/dataset/catalog/event2000/acquisition_robustness/overnight_20261205/ahi_by_night/attribution_20261205/'


def load(rel):
    return json.loads((HERE/rel).read_text(encoding='utf-8'))


def balanced(cm):
    cm=np.asarray(cm,dtype=float)
    den=cm.sum(axis=1)
    return float(np.mean(np.diag(cm[:,:4])[den>0]/den[den>0]))


def main():
    bench=load('benchmark/benchmark_attribution.json')
    ath=load('window_oracle/athens_aggregate.json')
    mgh=load('window_oracle/mgh_aggregate.json')
    mgh_scope=load('window_oracle/mgh_unknown_audit.json')
    reading=load('reading/verification_manifest.json')
    oldmanual=HERE.parent/'manual_sleep'
    if not oldmanual.is_dir(): oldmanual=HERE.parent/'ahi_manual_20261205'
    at_old=json.loads((oldmanual/'athens/v3_results.json').read_text(encoding='utf-8'))['groups']['previous_paired_fixed']
    mg_old=json.loads((oldmanual/'mgh/aggregate.json').read_text(encoding='utf-8'))
    # The exact original MGH scope is stored by the historical same-night summary.
    def find_coverage(d):
        if isinstance(d,dict):
            if isinstance(d.get('coverage'),dict) and 'sleep_retained' in d['coverage']:
                return d['coverage']['sleep_retained']
            for v in d.values():
                x=find_coverage(v)
                if x is not None:return x
        return None
    names={'SHHS_development':'SHHS 开发组','mesa':'MESA','mros1':'MrOS 访视1','mros2':'MrOS 访视2'}
    sources=[];mains=[];oracles=[];reference_comparisons=[];sleep_comparisons=[];label_chain=[]
    def add(id,dataset,method,scope,n,metric,source,coverage=None,grades=None):
        cm=metric.get('confusion_reference_by_prediction',metric.get('confusion_reference_by_prediction_with_failure',metric.get('confusion')))
        sources.append(dict(id=id,dataset=dataset,method=method,scope=scope,n=n,
            valid=metric['valid'],correct=metric['correct'],mae=metric.get('mean_absolute_error',metric.get('ahi_mae',metric.get('errors_per_hour',{}).get('mean_abs'))),
            balanced=metric.get('balanced_accuracy',balanced(cm) if cm is not None else None),
            majority=max(grades)/sum(grades) if grades else None,coverage=coverage,
            source=urljoin(PUB,source),confidence95=metric.get('accuracy_cluster_bootstrap_95ci'),
            confusion=cm))
        return id
    methods={'original_auto':'全自动模型','denominator_only':'分期已知范围替换睡眠分母','manual_sleep':'人工睡眠＋模型事件',
             'hdf_window_oracle':'历史派生窗口标签＋原合并规则'}
    for key,name in names.items():
        g=bench['groups'][key];n=g['official_reference_nights'];grades=g['reference_grade_counts']
        coverage=g['raw_xml_diagnostic'].get('exact_sleep_coverage')
        for method,title in methods.items():
            add(key+'_'+method,name,title,'官方AHI参考',n,g['readouts'][method],
                'benchmark/benchmark_attribution.json',coverage,grades)
        note='选模开发组，非独立测试' if key=='SHHS_development' else '历史外部评估，官方AHI参考'
        mains.append(dict(dataset=name,auto=key+'_original_auto',manual=key+'_manual_sleep',note=note))
        known_id=None
        if 'auto_stage_known' in g['readouts']:
            known_id=add(key+'_auto_stage_known',name,'分期已知范围内模型','官方AHI参考',n,g['readouts']['auto_stage_known'],
                'benchmark/benchmark_attribution.json',coverage,grades)
        sleep_comparisons.append(dict(dataset=name,auto=key+'_original_auto',known=known_id,denominator=key+'_denominator_only',manual=key+'_manual_sleep'))
    datasets=[('athens_pressure','雅典 鼻压',ath['views']['Pressure'],at_old['Pressure']['coverage']['sleep_retained']),
              ('athens_thermal','雅典 热敏',ath['views']['Thermistor'],at_old['Thermistor']['coverage']['sleep_retained']),
              ('mgh','MGH 气流',mgh['all'],find_coverage(mg_old))]
    keys={'automatic':'全自动模型','manual_sleep_previous':'人工睡眠＋模型事件（原范围）',
          'model_window_clusters':'模型窗口＋人工睡眠（共同已知）',
          'source_window_clusters':'人工窗口＋原合并规则（共同已知）',
          'source_event_onset_sleep':'人工事件起点（共同已知睡眠）',
          'source_event_intersects_sleep':'人工事件相交（共同已知睡眠）'}
    for key,name,g,coverage in datasets:
        source='window_oracle/'+('mgh_aggregate.json' if key=='mgh' else 'athens_aggregate.json')
        for method,title in keys.items():
            strict=method not in ('automatic','manual_sleep_previous')
            add(key+'_'+method,name,title,'事件及分期共同已知' if strict else '原固定评估范围',g['nights'],g['readouts'][method],
                source,g['exact_manual_sleep_coverage'] if strict else coverage,g['reference_grade_counts'])
        mains.append(dict(dataset=name,auto=key+'_automatic',manual=key+'_manual_sleep_previous',note='原始人工事件与分期重建参考'))
        old=mg_old['groups']['all'] if key=='mgh' else at_old['Pressure' if key.endswith('pressure') else 'Thermistor']
        add(key+'_denominator_only',name,'分期已知范围替换睡眠分母','原固定评估范围',g['nights'],old['full_roster']['denom_only'],
            '../manual_sleep/'+('mgh/aggregate.json' if key=='mgh' else 'athens/v3_results.json'),coverage,g['reference_grade_counts'])
        add(key+'_auto_stage_known',name,'分期已知范围内模型','原固定评估范围',g['nights'],old['full_roster']['auto_known'],
            '../manual_sleep/'+('mgh/aggregate.json' if key=='mgh' else 'athens/v3_results.json'),coverage,g['reference_grade_counts'])
        sleep_comparisons.append(dict(dataset=name,auto=key+'_automatic',known=key+'_auto_stage_known',denominator=key+'_denominator_only',manual=key+'_manual_sleep_previous'))
        oracles.append(dict(dataset='MGH 注册已知范围' if key=='mgh' else name,model=key+'_model_window_clusters',window=key+'_source_window_clusters',
            events=key+'_source_event_onset_sleep',scope='信号有效，人工事件和分期均已知',reference='完整发布诊断段的人工重建AHI'))
    for scope,title in [('geometric_AH_list_original_stage_scope','MGH 原人工分期范围'),('native_defined','MGH 去除分期导出差异屏蔽')]:
        g=mgh_scope[scope]
        for method in ['model_window_clusters','source_window_clusters','source_event_onset_sleep']:
            add(scope+'_'+method,title,keys[method],scope,g['nights'],g['readouts'][method],
                'window_oracle/mgh_unknown_audit.json',g['exact_manual_sleep_coverage'],g['reference_grade_counts'])
        oracles.append(dict(dataset=title,model=scope+'_model_window_clusters',window=scope+'_source_window_clusters',
            events=scope+'_source_event_onset_sleep',scope='原MAT已知分期范围；人工A/H几何敏感性' if scope.startswith('geometric') else '保留真实未评分及未确定事件屏蔽',reference='完整发布段人工重建AHI'))
    # Baseline raw XML controls use their own raw reference. Do not silently chain
    # them to official-AHI / adjusted-HDF readouts.
    for key,name in names.items():
        g=bench['groups'][key]['raw_xml_diagnostic']
        for method,base_method in [('automatic','original_auto'),('manual_sleep_previous','manual_sleep')]:
            q=g['raw_reference_readouts'][method]
            add(key+'_raw_'+method,name,'同一预测对照原XML参考','仅更换参考',q['n'],q,
                'benchmark/benchmark_attribution.json',g['exact_sleep_coverage'])
            if q['n']==bench['groups'][key]['official_reference_nights']:
                reference_comparisons.append(dict(dataset=name,method='全自动' if method=='automatic' else '人工睡眠＋模型事件',
                    official=key+'_'+base_method,raw=key+'_raw_'+method))
        for method in ['model_window_clusters','source_window_clusters','source_event_onset_sleep']:
            q=g['raw_reference_readouts'][method]
            add(key+'_raw_'+method,name,keys[method]+'，原XML参考','原XML命名A/H诊断对照',q['n'],q,
                'benchmark/benchmark_attribution.json',g['exact_sleep_coverage'])
        oracles.append(dict(dataset=name+' 原XML对照',model=key+'_raw_model_window_clusters',
            window=key+'_raw_source_window_clusters',events=key+'_raw_source_event_onset_sleep',
            scope='按原XML命名A/H生成标签，保持同域',reference='原XML全A/H重建，区别于官方AHI'))
    extra=load('window_oracle/extra_dataset_aggregate.json')
    extra_names={'India_official_pressure':'印度 鼻压（官方83夜）','India_official_thermal':'印度 热敏（官方83夜）',
        'India_worksheet_pressure':'印度 鼻压（工作表88夜）','India_worksheet_thermal':'印度 热敏（工作表88夜）',
        'Iran_aligned_pressure':'伊朗 鼻压（对齐66夜）','Iran_aligned_thermal':'伊朗 热敏（对齐66夜）',
        'IPA_panel':'PSG-IPA 12人评分中位数','IPA_clinical':'PSG-IPA 原临床评分'}
    extra_methods={'original_automatic':'全自动模型','model_with_manual_sleep':'人工睡眠＋模型事件',
        'manual_windows_original_all_AH_scope':'原全A/H窗口＋原合并规则',
        'manual_windows_AHI_reference_sleep_event_scope':'旧AHI睡眠事件范围窗口＋原合并规则',
        'manual_event_onset_in_sleep':'人工事件起点（人工睡眠内）'}
    for g in extra['groups']:
        key=g['group_id'];name=extra_names[key];n=g['nights']
        for method,title in extra_methods.items():
            add(key+'_'+method,name,title,g['reference_kind'],n,g['metrics'][method],
                'window_oracle/extra_dataset_aggregate.json',g['coverage']['exact_manual_sleep_fraction'],g['reference_grade_counts'])
        note=('官方AHI表；与工作表组重叠' if key.startswith('India_official') else
              '工作表重建；包含官方83夜子集' if key.startswith('India_worksheet') else
              '对齐后的66夜；仅正常/轻度' if key.startswith('Iran') else
              '5个原始夜；12人评分不增加样本数' if key=='IPA_panel' else '另一组5夜；原临床参考')
        mains.append(dict(dataset=name,auto=key+'_original_automatic',manual=key+'_model_with_manual_sleep',note=note))
        oracles.append(dict(dataset=name,model=key+'_model_with_manual_sleep',window=key+'_manual_windows_original_all_AH_scope',
            events=key+'_manual_event_onset_in_sleep',scope='保留原人工分期评估范围；源A/H几何诊断',reference=g['reference_kind']))
    if (HERE/'benchmark/adjusted_xml_audit.json').is_file():
        adj=load('benchmark/adjusted_xml_audit.json')
        for key,name in names.items():
            g=adj['full_night_direct']['groups'][key];n=g['official_reference_nights']
            for method,title in [('raw_direct_full_sleep','原XML完整命名A/H'),('adjusted_direct_full_sleep','调整后XML完整事件')]:
                ident=add(key+'_'+method,name,title,'完整事件 / 完整人工睡眠',n,g['against_official_reference'][method],
                    'benchmark/adjusted_xml_audit.json',None,bench['groups'][key]['reference_grade_counts'])
                label_chain.append(dict(dataset=name,method=title,source=ident,scope='完整人工睡眠',note='原命名事件，未统一临床资格' if method.startswith('raw') else '项目筛选资格，非官方逐事件重评'))
            label_chain.append(dict(dataset=name,method='HDF人工窗口＋原读出',source=key+'_hdf_window_oracle',
                scope='原可观察人工睡眠',note='观察范围和完整事件读出不同'))
        g=adj['matched_scope']['groups']['mesa']
        for method,title in [('source_event_onset_sleep','调整后事件：起点落入'),('source_event_intersects_sleep','调整后事件：与睡眠相交'),
                             ('source_event_midpoint_sleep','调整后事件：中点落入'),('source_window_clusters','调整后窗口＋原合并')]:
            ident=add('mesa_adjusted_matched_'+method,'MESA 同域对照',title,'同一已知可观察人工睡眠',g['nights'],g['readouts'][method],
                'benchmark/adjusted_xml_audit.json',g['exact_manual_sleep_coverage'],g['reference_grade_counts'])
            label_chain.append(dict(dataset='MESA 同域对照',method=title,source=ident,scope='同一组目标窗及人工睡眠',note='呼吸窗口匹配HDF派生标签SHA，睡眠窗口匹配既有分期投影SHA；旧读出完全复现'))
    reasons=[
        [1,'基准身份','已核验','SHHS 795夜属于VAL_SELECT选模开发组。MESA/MrOS与拟合人员清单不重叠。','SHHS 75.09%可作开发参照，不能称独立测试ACC。','当前未找到已认证的SHHS独立测试结果。'],
        [2,'原始读取与时间轴','已核验','全270夜头文件和时轴检查，10夜四导重建、13夜两路标准化、4版独立FIR掩码检查通过。','已核验样本未发现通道、物理量、时轴或标准化实现不一致。','原始波形独立逐点核验为抽样，不证明所有处理规则临床适用。'],
        [3,'人工参考与监督定义','差异已确认','固定10夜HDF零样点差异；MESA1874夜窗口标签逐夜SHA一致。调整后完整事件对官方等级也仅74.39%。','历史派生监督、官方AHI和新中心原人工事件是不同参考。','不能把标签差异直接换算成已解释的跨中心ACC百分点。'],
        [4,'有效时段覆盖','已量化','雅典鼻压EDF覆盖99.98%睡眠，80秒四导全有效后仅33.69%。','质控放大短暂异常，局部时段难以代表完整诊断段。','覆盖增加并不保证模型识别或夜级分级改善。'],
        [5,'睡眠预测','已复算','同夜只换睡眠时长，再用人工睡眠筛选模型事件，保留原事件合并规则。','MGH改善有限，雅典未出现普遍改善；睡眠误差不是全部原因。','替换顺序有交互影响，ACC差不能相加归因。'],
        [6,'窗口转事件','已复算','MESA同域相交计数到窗口读出−2.29个百分点，含离散化与合并；MGH原范围人工窗口为95.67%。','窗口化确有损失，不能单独解释MGH模型加人工睡眠只有55.89%。','事件起点/中点/相交口径有差异；人工对照不是模型成绩或性能上限。'],
        [7,'MGH标签未知边界','已核验','113,133个10秒窗因两份分期导出在单个5毫秒样点上不同而被屏蔽。保留原人工分期范围后，模型555/993，人工窗口950/993。','原自动AHI不使用此标签屏蔽。事件预测差异远大于此范围内人工窗口离散化误差。','原A/H列表几何对照不证明所有无标注时段都是临床阴性；保留真实未评分的敏感性同样为55.89%与95.67%。'],
        [8,'参考定义与严重度构成','已重加权','官方参考基准按雅典/MGH构成加权为84.91%/72.68%；原XML参考分支为68.26%/53.10%。','评价参考显著改变所见差距；只调整病例比例不足以构成公平比较。','原XML重建不等于各中心逐事件临床标准已统一，不能证明泛化问题消失。'],
        [9,'误差方向','已核验','雅典鼻压249夜中78夜分轻、3夜分重；MGH993夜中442夜分重、48夜分轻。','两个中心的主要错误方向不同，应分别检查覆盖不足和过多事件预测。','这些是分级偏差，不能仅凭方向证明信号缺失或噪声的因果贡献。'],
        [10,'短触顶处理敏感性','运行中','仅放行鼻压不足1秒连续触顶，其他掩码、80秒要求、标准化及模型保持固定。','检验输入处理改变覆盖后，整夜结果是否随之改善。','全249夜结果必须完整后报告；预定义10夜样本单列。'],
    ]
    cm=np.asarray(bench['groups']['MESA_MrOS_pooled']['raw_xml_diagnostic']['raw_reference_readouts']['automatic']['confusion_reference_by_prediction_with_failure'])
    case_mix=dict(official=bench['case_mix_standardization'],raw=bench['case_mix_standardization_raw_reference'],
        official_recalls=bench['groups']['MESA_MrOS_pooled']['readouts']['original_auto']['per_grade_recall'],
        raw_recalls=(np.diag(cm[:,:4])/cm.sum(axis=1)).tolist(),source=PUB+'benchmark/benchmark_attribution.json')
    quality=load('quality_sensitivity/aggregate.json') if (HERE/'quality_sensitivity/aggregate.json').is_file() else None
    if quality and quality['full_roster_complete']:
        q=quality['full_roster'];c=q['coverage'];a=q['stages']['auto_all']
        reasons[-1]=[10,'短触顶处理敏感性','249夜完成',
            f"仅放行鼻压不足1秒触顶，睡眠覆盖{100*c['original']['ratio']:.2f}%→{100*c['alternative']['ratio']:.2f}%，其他处理和模型固定。",
            f"全自动ACC{100*a['original']['accuracy']:.2f}%→{100*a['alternative']['accuracy']:.2f}%，净变化{a['accuracy_change_points']:+.2f}个百分点。",
            '单项探索性对照，未改变训练准入；需要独立资料验证后再确定质控政策。']
    data=dict(asof_note='2026-12-05，冻结模型与阈值。置信区间及详细混淆矩阵见随附JSON。',
      sources=sources,main=mains,oracles=oracles,reference_comparisons=reference_comparisons,sleep_comparisons=sleep_comparisons,reasons=reasons,
      case_mix=case_mix,
      quality=quality,
      label_chain=label_chain,
      main_notes=['此表保留原质控结果；雅典249夜短触顶敏感性的81.53% ACC单列于“质控单项对照”，未替换主结果。',
                  'AHI误差单位为次/小时；平衡ACC为有参考样本等级的召回率平均，伊朗仅含两个等级。',
                  '人工睡眠列是诊断对照。各中心参考定义不同，不能把ACC差直接解释为设备或模型的因果效应。',
                  '鼻压/热敏固定同批夜，但各自可用时段不同；本表包含覆盖差异，不能直接视为传感器的纯效应。',
                  '雅典来源270夜：249夜双路出分，14夜仅鼻压、4夜仅热敏、3夜均无输出；此表固定原249配对夜。',
                  'SHHS独立测试结果未获证。MrOS重复访视的置信区间按同一受试者共同重采样。',
                  'MGH 993夜为来源内复算，原回执仅8夜完成完整训练波形去重；本轮未扩大去重认证范围。',
                  '印度83/88夜重叠，双气流是同批夜，不能相加计数；伊朗66夜不能直接与旧78夜百分比相减。'],
      oracle_notes=['本表所有模型/人工窗口对照均在各行同一时段计算，人工睡眠保持一致。',
                    '原XML对照使用全命名A/H重建参考，不能替代结果总表中的官方AHI。',
                    'MGH原注册共同已知范围与旧人工睡眠范围不同；另列保留原范围的几何对照和仅去除已确认分期导出差异的对照。'])
    (HERE/'report_inputs.json').write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps(dict(source_rows=len(sources),main_rows=len(mains),oracle_rows=len(oracles))))


if __name__=='__main__':main()
