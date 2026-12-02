"""Admit only records with a completed hash-bound additional-source duplicate review."""
from collections import Counter
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from experiment_ready.common import rows,sha,require,relative_path
try:
    from .build_sources import dump,dump_rows
except ImportError:
    from build_sources import dump,dump_rows


def main():
    folder=Path(__file__).resolve().parent;root=folder.parents[1]
    source=rows(folder/'source_records.jsonl');audit=json.loads((folder/'evidence/duplicate_report.json').read_text(encoding='utf-8'))
    require(audit['status']=='completed','COMPLETED_DUPLICATE_REVIEW_REQUIRED')
    math=json.loads((folder/'evidence/actual_current_math_validation.json').read_text(encoding='utf-8'))
    require(math['status']=='PASS' and math['records_checked']==102 and math['source_records_sha256']==sha(folder/'source_records.jsonl'),'ALL_RECORD_CURRENT_MATH_PROOF_REQUIRED')
    require(all(sha(folder/p)==h for p,h in math['adapter_source_sha256'].items()),'VALIDATED_ADAPTER_CODE_CHANGED')
    decisions={(r['dataset_id'],r['record_id']):r for r in audit['record_decisions']}
    require(len(decisions)==len(source)==102 and set(decisions)=={(r['dataset_id'],r['record_id']) for r in source},'ALL102_RECORD_DECISIONS_REQUIRED')
    paths=['source_records.jsonl','evidence/source_summary.json','evidence/psg_scoring_audit.jsonl',
           'evidence/psg_exact_intervals.jsonl','evidence/duplicate_report.json','evidence/actual_current_math_validation.json']
    evidence=[{'path':(folder/p).relative_to(root).as_posix(),'sha256':sha(folder/p)} for p in paths]
    final=[]
    for row in source:
        r=dict(row);d=decisions[(r['dataset_id'],r['record_id'])]
        require(d['source_record_sha256']==sha_bytes(row),'DUPLICATE_SOURCE_RECORD_BINDING_CHANGED')
        require(sha(relative_path(root,r['signal_path']))==r['signal_sha256'] and sha(relative_path(root,r['plan_path']))==r['plan_sha256'],'CANDIDATE_PAYLOAD_CHANGED')
        clear=(d['signal_screen_complete'] is True and d['verified_existing_overlap'] is False
               and d['unresolved_candidate'] is False and d['admission']=='PASS')
        inference=bool(r['four_channel_ready'] and clear and r['strict_inference_windows']>0)
        eligible=[v for v in r['references'] if v['can_supervise_after_admission'] and v['supervised_windows']>0]
        event=bool(inference and r['event_clock_ready'] and eligible)
        r.update(registry_state='FINAL',inference_ready=inference,event_training_ready=event,
                 manual_sleep_reference_ready=bool(event and r['manual_sleep_clock_ready']),
                 duplicate_review=d,admission_evidence=evidence,
                 hold_reasons=([] if inference else ['signal_quality_or_duplicate_admission_HOLD'])+([] if event else r.get('label_hold_reasons',['no_admitted_respiratory_reference'])),
                 whole_night_official_AHI_verified=False,clinical_AHI3A_equivalence=False,
                 split_assignment=None)
        final.append(r)
    tables={'registry.jsonl':[r for r in final if r['event_training_ready']],
            'inference_registry.jsonl':[r for r in final if r['inference_ready']],
            'all_records.jsonl':final,'held_from_supervision.jsonl':[r for r in final if not r['event_training_ready']]}
    for name,records in tables.items():dump_rows(folder/name,records)
    counts={name:len(records) for name,records in tables.items()}
    counts['signal_only_windows']=sum(r['strict_inference_windows'] for r in tables['inference_registry.jsonl'])
    counts['event_records_by_dataset']=dict(Counter(r['dataset_id'] for r in tables['registry.jsonl']))
    counts['inference_records_by_dataset']=dict(Counter(r['dataset_id'] for r in tables['inference_registry.jsonl']))
    counts['independent_scoring_views_are_not_extra_people']=True
    choices=[[v for v in r['references'] if v['can_supervise_after_admission']] for r in tables['registry.jsonl']]
    counts['eligible_reference_views_not_people']=sum(len(v) for v in choices)
    counts['one_reference_per_record_supervised_windows_min']=sum(min(v['supervised_windows'] for v in refs) for refs in choices)
    counts['one_reference_per_record_supervised_windows_max']=sum(max(v['supervised_windows'] for v in refs) for refs in choices)
    counts['reference_view_window_sum_not_independent_windows']=sum(v['supervised_windows'] for refs in choices for v in refs)
    paths={r[k] for r in tables['inference_registry.jsonl'] for k in ['signal_path','plan_path']}
    paths.add((folder/'evidence/psg_exact_intervals.jsonl').relative_to(root).as_posix())
    payloads=[{'path':p,'sha256':sha(relative_path(root,p)),'bytes':relative_path(root,p).stat().st_size} for p in sorted(paths)]
    dump_rows(folder/'payloads.jsonl',payloads)
    admission={'status':'FINAL','protocol':'additional_native_window_v1','counts':counts,
               'registry_hashes':{(folder/name).relative_to(root).as_posix():sha(folder/name) for name in tables},
               'payload_manifest_path':(folder/'payloads.jsonl').relative_to(root).as_posix(),
               'payload_manifest_sha256':sha(folder/'payloads.jsonl'),'admission_evidence':evidence,
               'old_release_or_training_splits_modified':False,'training_started':False,
               'pressure_flow_requires_explicit_reader_opt_in':True,
               'insomnia_precise_event_and_sleep_supervision':'HOLD_unanchored_MAT_clock',
               'PSG_IPA_scoring':'explicit expert reference or fixed clinical context; automatic prefill not gold; no consensus chosen'}
    dump(folder/'admission.json',admission)
    lines=['# 新批次逐记录验收结果','',
           '四导输入为Flow/SpO2/Thor/Abdo、32Hz、80秒上下文、中央10秒。事件目标要求连续160点阳性。',
           '失眠库事件时钟保持HOLD；PSG-IPA压力气流须显式选择，评分版本不能当作新增受试者。','',
           '|来源|记录|信号推理|严格推理窗|事件监督|每份参考监督窗|评分参考|','|---|---|---|---:|---|---:|---|']
    for r in final:
        refs=[v['reference'] for v in r['references'] if v['can_supervise_after_admission']]
        description='手工12 / 半自动12，须逐一指定' if len(refs)==24 else ', '.join(refs) or 'HOLD'
        counts_ref=[v['supervised_windows'] for v in r['references'] if v['can_supervise_after_admission']]
        count_text=str(min(counts_ref))+'–'+str(max(counts_ref)) if counts_ref and r['event_training_ready'] else '—'
        lines.append(f"|{r['dataset_id']}|{r['record_id']}|{'PASS' if r['inference_ready'] else 'HOLD'}|{r['strict_inference_windows']}|{'PASS' if r['event_training_ready'] else 'HOLD'}|{count_text}|{description}|")
    lines+=['','正式事件记录数：'+str(counts['registry.jsonl'])+'；推理记录数：'+str(counts['inference_registry.jsonl'])+'。','']
    (folder/'READY_RECORDS.md').write_text('\n'.join(lines),encoding='utf-8',newline='\n')
    print(json.dumps(counts,ensure_ascii=False))


def sha_bytes(row):
    import hashlib
    return hashlib.sha256(json.dumps(row,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()).hexdigest()


if __name__=='__main__':main()
