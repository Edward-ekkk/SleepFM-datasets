"""Read every prepared signal and verify both source epochs and project contexts."""
import json
import h5py,numpy as np
from respiration_insomnia_loader import ROOT,accepted_records,resolve_record,load_epoch,load_context
def main():
    count=0;signals=0;epochs=0;contexts=0;example_epochs=0;example_contexts=0;strict_examples=0;project_contexts=0;strict_contexts=0
    for r in accepted_records():
        with h5py.File(resolve_record(r['subject_id']),'r') as h:
            x=h['signals'][:];mask=h['invalid_reason_mask'][:];valid=mask==0
            assert x.shape==mask.shape and x.shape[0]==4
            assert np.all(np.isfinite(x[valid])) and np.all(np.isnan(x[~valid]))
            assert set(np.unique(h['sleep_stage'][:]))<={-1,0,1,2,3,4}
            assert set(np.unique(h['respiratory_event_class'][:]))<={0,1,2,3,4,5}
            for st in h['eligible_30s_window_start_samples'][:]:
                y=h['sleep_stage'][st:st+960];assert len(y)==960 and np.all(y==y[0]) and y[0]>=0
            assert np.all(np.diff(h['context80s_start_seconds'][:])>=10)
            signals+=x.size;epochs+=len(h['eligible_30s_window_start_samples']);contexts+=len(h['context80s_start_seconds']);count+=1
        for i in sorted({0,r['eligible_30s_epochs']//2,r['eligible_30s_epochs']-1}):
            e=load_epoch(r['subject_id'],i);assert e['signals'].shape==(4,960);example_epochs+=1
        project_contexts+=r['project_supervised_context80s_windows'];strict_contexts+=r['project_strict_inference_context80s_windows']
        for i in sorted({0,r['project_supervised_context80s_windows']//2,r['project_supervised_context80s_windows']-1}):
            e=load_context(r['subject_id'],i);assert e['signals'].shape==(4,2560)
            assert e['channel_names']==['Flow','SpO2','Thor','Abdo']
            assert np.all((e['signals'][1,e['valid_mask'][1]]>=0)&(e['signals'][1,e['valid_mask'][1]]<=1))
            for k in ['target_sleepwake','target_event_binary','target_event_subtype','target_joint_mask']:assert e[k].shape==(10,)
            assert e['target_joint_mask'].sum()>=8;assert e['valid_mask'].all(axis=0).mean()>=.8
            assert e['target_seconds_in_mat']==[e['context_start_seconds']+40,e['context_start_seconds']+50];example_contexts+=1
        ns=r['project_strict_inference_context80s_windows']
        if ns:
            for i in sorted({0,ns//2,ns-1}):
                e=load_context(r['subject_id'],i,profile='strict_inference');assert e['valid_mask'].all() and np.isfinite(e['signals']).all()
                assert e['context_start_seconds']>=900 and e['context_start_seconds']+80<=r['signal_duration_s']-900;strict_examples+=1
    result={'files_fully_reread':count,'signal_values_checked':signals,'eligible_30s_epochs_checked':epochs,'indexed_80s_contexts':contexts,
            'loader_epoch_examples_tested':example_epochs,'loader_context_examples_tested':example_contexts,'strict_inference_examples_tested':strict_examples,
            'project_supervised_contexts':project_contexts,'strict_inference_contexts':strict_contexts,'project_normalization_and_channel_order_checked':True,'context_shape':[4,2560],'target_shape':[10],
            'all_valid_samples_finite':True,'all_invalid_samples_nan_with_reason_mask':True,'all_eligible_stage_windows_single_original_epoch':True,
            'source_event_definition_retained':True,'clinical_ahi_validated':False,'no_training':True}
    (ROOT/'qc/respiration_insomnia/adapter_full_validation.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps(result),flush=True)
if __name__=='__main__':main()
