"""Admit only hash-bound four-channel candidates; close every inventory record."""
from pathlib import Path
from collections import Counter
import hashlib,json,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from experiment_ready.common import rows,sha,require,relative_path
from experiment_ready.additional_v1.build_sources import dump,dump_rows


def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()).hexdigest()


def main():
    folder=Path(__file__).resolve().parent;root=folder.parents[1]
    source=rows(folder/'source_records.jsonl');dup=json.loads((folder/'evidence/duplicate_report.json').read_text());math=json.loads((folder/'evidence/actual_current_math_validation.json').read_text())
    inv=json.loads((folder/'evidence/all_remaining_inventory.json').read_text());inventory=rows(folder/'inventory_source_records.jsonl')
    require(len(source)==90 and dup['status']=='completed' and math['status']=='PASS' and math['records_checked']==90,'ALL_CANDIDATE_PROOFS_REQUIRED')
    require(inv['records_or_segments']==len(inventory)==1283 and inv['datasets']==10,'ALL10_DOWNLOADED_SOURCES_REQUIRED')
    require(math['source_records_sha256']==sha(folder/'source_records.jsonl') and inv['four_channel_candidate_source_records_sha256']==sha(folder/'source_records.jsonl'),'SOURCE_BINDING_CHANGED')
    require(inv['inventory_source_records_sha256']==sha(folder/'inventory_source_records.jsonl'),'INVENTORY_BINDING_CHANGED')
    for p,h in math['adapter_source_sha256'].items():require(sha(folder/p)==h,'VALIDATED_CODE_CHANGED:'+p)
    decisions={(r['dataset_id'],r['record_id']):r for r in dup['record_decisions']};require(len(decisions)==90,'ALL90_DUPLICATE_DECISIONS_REQUIRED')
    ep=['source_records.jsonl','inventory_source_records.jsonl','evidence/source_summary.json','evidence/duplicate_report.json',
        'evidence/all_remaining_inventory.json','evidence/actual_current_math_validation.json','evidence/published_dedup_algorithm_binding.json']
    evidence=[{'path':(folder/p).relative_to(root).as_posix(),'sha256':sha(folder/p)} for p in ep]
    final=[]
    for r in source:
        r=dict(r);d=decisions[(r['dataset_id'],r['record_id'])];require(d['source_record_sha256']==digest(r),'DUPLICATE_SOURCE_BINDING_CHANGED')
        for p,h in [('signal_path','signal_sha256'),('plan_path','plan_sha256')]:require(sha(root/r[p])==r[h],'SOURCE_PAYLOAD_CHANGED')
        clear=d['signal_screen_complete'] is True and d['verified_existing_overlap'] is False and d['unresolved_candidate'] is False and d['admission']=='PASS'
        inference=bool(r['four_channel_ready'] and clear);event=bool(inference and r['event_clock_ready'] and any(v['supervised_windows']>0 for v in r['references']))
        r.update(registry_state='FINAL',inference_ready=inference,event_training_ready=event,manual_sleep_reference_ready=False,
          duplicate_review=d,admission_evidence=evidence,hold_reasons=([] if inference else ['signal_quality_or_duplicate_HOLD'])+([] if event else r.get('label_hold_reasons',['no_admitted_event_reference'])),
          clinical_AHI3A_equivalence=False,training_split_assignment=None)
        final.append(r)
    tables={'registry.jsonl':[r for r in final if r['event_training_ready']],'inference_registry.jsonl':[r for r in final if r['inference_ready']],
       'all_records.jsonl':final,'held_from_supervision.jsonl':[r for r in final if not r['event_training_ready']]}
    for name,r in tables.items():dump_rows(folder/name,r)
    by={(r['dataset_id'],r['record_id']):r for r in final}
    for r in inventory:
        r['review_state']='FINAL'
        c=by.get((r['dataset_id'],r['record_id']))
        if c:r.update(current_inference_ready=c['inference_ready'],current_event_ready=c['event_training_ready'],hold_reasons=c['hold_reasons'],required_domain=c['required_domain'])
    dump_rows(folder/'inventory_records.jsonl',inventory)
    counts={n:len(r) for n,r in tables.items()};counts.update(total_remaining_sources=10,total_remaining_records_or_segments=1283,
       event_records_by_dataset=dict(Counter(r['dataset_id'] for r in tables['registry.jsonl'])),inference_records_by_dataset=dict(Counter(r['dataset_id'] for r in tables['inference_registry.jsonl'])),
       signal_only_windows=sum(r['strict_inference_windows'] for r in tables['inference_registry.jsonl']),
       supervised_windows=sum(v['supervised_windows'] for r in tables['registry.jsonl'] for v in r['references']),
       class_counts=[sum(v['class_counts'][i] for r in tables['registry.jsonl'] for v in r['references']) for i in [0,1]])
    paths={r[k] for r in tables['inference_registry.jsonl'] for k in ['signal_path','plan_path']}
    paths.update(r['source_intervals_path'] for r in final if 'source_intervals_path' in r)
    dump_rows(folder/'payloads.jsonl',[{'path':p,'sha256':sha(root/p),'bytes':(root/p).stat().st_size} for p in sorted(paths)])
    hashes={(folder/n).relative_to(root).as_posix():sha(folder/n) for n in tables};hashes[(folder/'inventory_records.jsonl').relative_to(root).as_posix()]=sha(folder/'inventory_records.jsonl')
    dump(folder/'admission.json',{'status':'FINAL','protocol':'remaining_native_window_v1','counts':counts,'registry_hashes':hashes,
       'admission_evidence':evidence,'payload_manifest_path':(folder/'payloads.jsonl').relative_to(root).as_posix(),'payload_manifest_sha256':sha(folder/'payloads.jsonl'),
       'cohort_domain_and_native_reference_explicitly_required':True,'manual_sleep_TST_AHI_reference_available':False,
       'OSASUD_label_resolution_seconds':1,'neonatal_sub5s_events_preserved_and_target_intersections_unknown':True,
       'old_releases_or_splits_changed':False,'training_started':False,'non_four_channel_records_are_not_zero_padded':True})
    # Separate native readers and scope; never increase CURRENT counts with radar/ECG cells.
    aux=[];source_hashes={}
    def addfile(p):source_hashes[p]=sha(relative_path(root,p))
    for ds in ['APNEA_ECG','MITBIH_PSG','APNIWAVE','hugcdn2014_oxi']:
        originals=rows(root/'catalog'/('records_'+ds+'.jsonl'))
        for r in originals:
            rid=r['record_id'];proof=next(v['evidence'] for v in inventory if v['dataset_id']==ds and v['record_id']==rid)
            if proof.get('native_auxiliary_blocker') or proof.get('duplicate_alias'):continue
            a={'dataset_id':ds,'record_id':rid,'scope':'native_auxiliary_only_not_current_four_channel',
              'source_group':r.get('conservative_leakage_group_id') or r.get('person_group_id'),
              'original_challenge_split':r.get('original_challenge_split'),'label_code':r.get('label_code'),
              'supervised_pairing_ready':ds!='hugcdn2014_oxi','cross_person_independence_verified':False}
            aux.append(a)
            if ds in ['APNEA_ECG','MITBIH_PSG']:
                for suffix in ['.dat','.hea','.apn' if ds=='APNEA_ECG' else '.st']:addfile('raw/'+ds+'/'+rid+suffix)
        addfile('catalog/records_'+ds+'.jsonl')
    for p in ['raw/APNIWAVE/Multiple Distances Three Events.csv','raw/APNIWAVE/Labels Three Events.csv','raw/hugcdn2014_oxi/HuGCDN2014-OXI.zip']:addfile(p)
    dump_rows(folder/'auxiliary_registry.jsonl',aux);addfile((folder/'auxiliary_registry.jsonl').relative_to(root).as_posix())
    dump(folder/'auxiliary_manifest.json',{'scope':'native_auxiliary_only_not_current_four_channel','counts_by_dataset':dict(Counter(r['dataset_id'] for r in aux)),
       'source_file_sha256':source_hashes,'no_existing_split_modified':True,'no_AHI_from_epoch_or_minute_labels':True,
       'exclusions':['APNIWAVE0327 and0606 exact aliases','MITBIH slp02b known source header checksum discrepancy; no silent repair',
         'GitHub wearable/HST licensing, provenance and channel HOLD']})
    lines=['# 剩余全部来源逐记录结论','', '当前四通道事件及信号清单如下；原生辅助任务单列，不计入当前模型准入数。','',
       '|来源|记录|信号推理|严格输入窗|事件监督|监督窗|','|---|---|---|---:|---|---:|']
    for r in final:lines.append(f"|{r['dataset_id']}|{r['record_id']}|{'PASS' if r['inference_ready'] else 'HOLD'}|{r['strict_inference_windows']}|{'PASS' if r['event_training_ready'] else 'HOLD'}|{sum(v['supervised_windows'] for v in r['references']) if r['event_training_ready'] else 0}|")
    lines+=['',f'事件记录{counts["registry.jsonl"]}条 / {counts["supervised_windows"]:,}窗；信号推理{counts["inference_registry.jsonl"]}条 / {counts["signal_only_windows"]:,}窗。',
       '', '其余逐条结论见 [inventory_records.jsonl](inventory_records.jsonl)，覆盖全部10个来源的1,283条记录或片段，不能解释为1,283名受试者。','']
    (folder/'READY_RECORDS.md').write_text('\n'.join(lines),encoding='utf-8',newline='\n');print(json.dumps(counts))


if __name__=='__main__':main()
