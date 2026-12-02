"""Persist discovery outside experiment_ready; count only admitted event records."""
from pathlib import Path
from collections import Counter
import argparse,hashlib,json
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'catalog/event2000'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def rows(p):return [json.loads(s) for s in p.read_text(encoding='utf-8').splitlines() if s.strip()]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
def write_rows(p,rs):p.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rs),encoding='utf-8',newline='\n')


def refresh():
    if (ROOT/'experiment_ready/training_ready_v2/POLICY.json').exists():
        return refresh_training_v2()
    index=read(ROOT/'experiment_ready/EXPERIMENT_INDEX.json');admitted=[];proof=[]
    for batch in index['batches']:
        folder=ROOT/'experiment_ready'/batch['folder'];a=read(folder/'admission.json')
        assert a['status']=='FINAL' and sha(folder/'admission.json')==batch['admission_sha256']
        if batch['protocol']=='event2000_native_window_v1':
            published=read(folder/'publication_verification.json')
            assert published['status']=='PASS' and published['all_selected_LFS_objects_roundtrip_verified']
            assert published['published_commit'] and published['independent_connector_admission_blob_verified']
            assert sha(folder/'publication_verification.json')==batch['publication_verification_sha256']
        elif batch['protocol']=='event2000_source_rebuild_window_v1':
            from verify_source_rebuild_publication import verify_source_rebuild_publication
            verify_source_rebuild_publication(ROOT,folder,batch)
        registry=folder/'registry.jsonl';rs=rows(registry)
        assert len(rs)==batch['event_records']
        # Existing immutable batches use explicit final admission plus event registry.
        for r in rs:
            assert r.get('event_training_ready') is True and r.get('registry_state')=='FINAL'
            admitted.append((r['dataset_id'],r['record_id']))
        proof.append({'batch':batch['folder'],'admission_sha256':sha(folder/'admission.json'),'event_registry_sha256':sha(registry),'event_records':len(rs)})
    assert len(admitted)==len(set(admitted)),'CANONICAL_RECORD_COUNT_HAS_DUPLICATES'
    state={'goal':'At least2000 verified original recordings usable for respiratory event supervision',
      'target_event_records':2000,'current_admitted_event_records':len(admitted),'remaining_to_target':max(0,2000-len(admitted)),
      'current_inference_records_not_target':index['total_inference_records'],'status':'ACTIVE' if len(admitted)<2000 else 'TARGET_COUNT_REACHED_REQUIRES_FINAL_AUDIT',
      'count_unit':'canonical original acquisition record/night, not windows, channels, scorer versions, mirrors or independent people',
      'metric_confirmed_by_user':'2026-11-30','no_signal_only_or_unknown_label_records_counted':True,
      'source_scope':'public_download_without_individual_application_or_research_authorization',
      'source_scope_confirmed_by_user':'2026-11-30',
      'restricted_cohorts_excluded_even_if_already_available_on_server':True,
      'source_scope_confirmation_evidence':'evidence/user_source_scope_confirmation.json',
      'candidate_storage':'acquisition workspace outside experiment_ready; GitHub catalog/event2000 holds worklist only',
      'admission_gates':['legitimate_public_access_and_publication_scope','full_download_and_integrity','four_real_native_channels',
        'signal_QC_and_explicit_sensor_domain','anchored_native_event_time_axis','known_unknown_masks_and_CURRENT_targets',
        'exact_and_shifted_waveform_duplicate_review','actual_CURRENT_reader_CPU_validation','licensed_distribution_and_verified_reproducibility'],
      'existing_baseline_cohorts_not_added_to_goal':['MESA','MrOS','SHHS'],'training_or_existing_split_changes_authorized_by_this_task':False,
      'batches':proof,'by_dataset':dict(Counter(d for d,r in admitted))}
    operation_file=OUT/'operational_status.json'
    if operation_file.exists():
        operation=read(operation_file)
        # A source-frontier snapshot must not silently override later acquisitions.
        if (operation.get('status')=='BLOCKED'
                and operation.get('admitted_event_records_at_check')==len(admitted)
                and operation.get('worklist_utf8_lf_sha256_at_check')==hashlib.sha256((OUT/'worklist.jsonl').read_text(encoding='utf-8').encode('utf-8')).hexdigest()
                and len(admitted)<2000):
            state['status']='BLOCKED_NO_ACTIONABLE_PUBLIC_SOURCE'
            state['operational_status_evidence']='operational_status.json'
    dump(OUT/'state.json',state);print(json.dumps({k:state[k] for k in ['status','current_admitted_event_records','remaining_to_target']}))


def refresh_training_v2():
    from verify_training_quality_admission import verify_training_quality_admission
    index,selected=verify_training_quality_admission(ROOT)
    policy=read(ROOT/'experiment_ready/training_ready_v2/POLICY.json')
    state=read(OUT/'state.json') if (OUT/'state.json').exists() else {}
    state.update(status='ACTIVE' if len(selected)<2000 else 'TARGET_COUNT_REACHED_REQUIRES_FINAL_AUDIT',
      target_event_records=2000,current_admitted_event_records=len(selected),remaining_to_target=max(0,2000-len(selected)),
      historical_technical_event_records=1475,current_inference_records_not_target=index['historical_inference_records_not_training_admitted'],
      admission_policy=policy['policy_id'],admission_policy_sha256=sha(ROOT/'experiment_ready/training_ready_v2/POLICY.json'),
      active_training_registry='experiment_ready/training_ready_v2/registry.jsonl',
      old_one_window_admission_disabled=True,by_dataset=dict(Counter(r['dataset_id'] for r in selected)),
      admission_gates=policy['inherited_gates']+['minimum4h_unique_supervised_targets','minimum1440_supervised_windows','minimum80pct_signal_window_coverage','minimum80pct_known_label_coverage','adult_explicit_domain'],
      historical_batches_not_active_count=state.get('historical_batches_not_active_count',state.get('batches',[])),
      search_scope=['paper_supplements','institutional_repositories','Zenodo','Figshare','Mendeley_Data','ScienceDB','PhysioNet','OpenNeuro','OSF','Dataverse','GitHub'])
    state.pop('batches',None)
    dump(OUT/'state.json',state)
    print(json.dumps({k:state[k] for k in ('status','current_admitted_event_records','remaining_to_target','admission_policy')}))


def initialize():
    OUT.mkdir(parents=True,exist_ok=True);target=OUT/'worklist.jsonl'
    if not target.exists():
        seeds=rows(ROOT/'catalog/discovery/download_selection_priority.jsonl');out=[]
        aliases={'isleeps_combined':'iSLEEPS','richsleep':'RICHSLEEP'}
        completed={'UCDDB','iSLEEPS','OSASUD','APNIWAVE','MITBIH_PSG','APNEA_ECG','PSG_IPA','RICHSLEEP','neonatal_robin','pediatric_psg9','hugcdn2014_oxi','respiration_insomnia','github_wearable_ppg_sleep_2p','github_megawiz_hst_15'}
        priorities={'PHYSIONET_2018':1,'PSG_AUDIO':2,'RADAR_PSG60':3,'APSAA':4,'ISRUC':5,'DREEM_DOD':6}
        for n,r in enumerate(seeds):
            ds=r.get('dataset_id') or r['record_id'];ds=aliases.get(ds,ds)
            state='RECHECK_PRIMARY_SOURCE'
            if ds in completed:state='PREVIOUS_BATCH_REVIEWED'
            if ds in ['MESA','MROS','SHHS']:state='EXCLUDED_EXISTING_BASELINE'
            out.append({'work_id':r['record_id'],'dataset_id':ds,'title':r['title'],'source_url':r['source_url'],
              'priority':priorities.get(ds,20+n),'status':state,'goal_count_contribution_new':0,
              'previous_review_date':'2026-11-29','previous_download_action':r.get('download_action'),
              'previous_limitations':r.get('known_limits'),'previous_license_note':r.get('license'),
              'previous_evidence_urls':r.get('evidence_urls',[]),'source_record_claim_not_verified_count':r.get('sample_scale'),
              'next_step':'Read current primary source, licensing/access and manifest; validate one paired original record before expansion.',
              'verified_payload_records':0,'admitted_event_records':0,'evidence':[]})
        assert len({r['work_id'] for r in out})==len(out)
        write_rows(target,sorted(out,key=lambda r:r['priority']))
    refresh()


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['initialize','refresh']);a=p.parse_args()
    (initialize if a.action=='initialize' else refresh)()
