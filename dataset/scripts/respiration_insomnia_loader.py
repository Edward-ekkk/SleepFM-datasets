"""Load evidence-accepted original30-second epochs from prepared4-channelHDF5.

No pickle. Every returned waveform has a validity mask; invalid samples remain
NaN unless the caller explicitly asks to fill them. The same mask must then be
passed to the model/loss. Dataset labels retain the original scoring definitions.
"""
import json
from pathlib import Path
import h5py,numpy as np

ROOT=Path(__file__).resolve().parents[1]
REGISTRY=ROOT/'qc/respiration_insomnia/adapter_record_registry.jsonl'

def accepted_records(registry=REGISTRY):
    return [r for r in map(json.loads,Path(registry).read_text(encoding='utf-8').splitlines()) if r['alignment_status']=='accepted']

def resolve_record(subject_id,root=ROOT):
    record=next((r for r in accepted_records(Path(root)/'qc/respiration_insomnia/adapter_record_registry.jsonl') if r['subject_id']==subject_id),None)
    if record is None:raise ValueError('Subject is not in the evidence-accepted registry')
    # Resolve relative to the local dataset root so the adapter is portable.
    return Path(root)/'processed/respiration_insomnia_32hz'/f'{subject_id}.h5'

def load_epoch(subject_id,epoch_index=0,root=ROOT,fill_invalid=None):
    with h5py.File(resolve_record(subject_id,root),'r') as h:
        if not h.attrs['creation_complete']:raise ValueError('Incomplete preparation')
        starts=h['eligible_30s_window_start_samples'];start=int(starts[epoch_index]);end=start+960
        x=h['signals'][:,start:end];reasons=h['invalid_reason_mask'][:,start:end];valid=reasons==0
        y=h['sleep_stage'][start:end];events=h['respiratory_event_class'][start:end]
        assert x.shape==(4,960) and np.all(y==y[0]) and y[0]>=0
        assert np.all(np.isfinite(x[valid])) and np.all(np.isnan(x[~valid]))
        if fill_invalid is not None:x=np.where(valid,x,float(fill_invalid))
        return {'signals':x,'valid_mask':valid,'invalid_reason_mask':reasons,'sleep_stage':int(y[0]),'respiratory_event_class':events,
                'sampling_hz':32,'channel_names':json.loads(h.attrs['channels_json']),'start_seconds_in_mat':start/32,'subject_id':subject_id,
                'alignment':json.loads(h.attrs['time_alignment_json']),'clinical_ahi_validated':False}

def iter_epochs(subject_id,root=ROOT,fill_invalid=None):
    with h5py.File(resolve_record(subject_id,root),'r') as h:n=len(h['eligible_30s_window_start_samples'])
    for i in range(n):yield load_epoch(subject_id,i,root,fill_invalid)

def load_context(subject_id,context_index=0,root=ROOT,fill_invalid=None,profile='project_supervised',normalize=True):
    """4x2560 context; target10 one-second labels from offsets40..49."""
    with h5py.File(resolve_record(subject_id,root),'r') as h:
        index={'project_supervised':'context80s_project_supervised_start_seconds','strict_inference':'context80s_project_strict_inference_start_seconds','all_masked_supervised':'context80s_start_seconds'}.get(profile)
        if index is None:raise ValueError('Unknown context profile')
        s=int(h[index][context_index]);x=h['signals'][:,s*32:(s+80)*32][[0,3,1,2]];reasons=h['invalid_reason_mask'][:,s*32:(s+80)*32][[0,3,1,2]];valid=reasons==0
        norm=json.loads(h.attrs['project_normalization_json'])
        if normalize:
            for i in [0,2,3]:x[i]=(x[i]-norm['mean'][i])/norm['std'][i]
            x[1]=np.clip(x[1]/100.,0.,1.)
        sl=slice(s+40,s+50);signal_known=h['joint_signal_valid_1s'][sl]
        swknown=h['sleepwake_known_1s'][sl];ebknown=h['event_binary_known_1s'][sl];etknown=h['event_subtype_known_1s'][sl]
        if fill_invalid is not None:x=np.where(valid,x,float(fill_invalid))
        return {'signals':x,'valid_mask':valid,'invalid_reason_mask':reasons,'sampling_hz':32,'channel_names':['Flow','SpO2','Thor','Abdo'],'normalization':norm if normalize else None,'profile':profile,
                'target_sleepwake':h['sleepwake_1s'][sl],'target_event_binary':h['event_binary_1s'][sl],'target_event_subtype':h['event_subtype_1s'][sl],
                'target_sleepwake_mask':swknown&signal_known,'target_event_binary_mask':ebknown&signal_known,'target_event_subtype_mask':etknown&signal_known,
                'target_joint_mask':swknown&ebknown&signal_known,'context_start_seconds':s,'target_seconds_in_mat':[s+40,s+50],
                'subject_id':subject_id,'protocol':json.loads(h.attrs['project_context_protocol_json']),'clinical_ahi_validated':False}

if __name__=='__main__':
    records=accepted_records();total=0
    for r in records:
        # Decode boundary, middle, and last eligible epoch from every accepted file.
        n=r['eligible_30s_epochs']
        for i in sorted({0,n//2,n-1}):
            e=load_epoch(r['subject_id'],i);assert e['valid_mask'].all(axis=0).mean()>=.8;total+=1
    print(json.dumps({'accepted_files_tested':len(records),'complete_epochs_loaded':total,'shape':[4,960],'mask_and_stage_checks_passed':True,'training_performed':False}))
