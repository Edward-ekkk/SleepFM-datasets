"""Convert a hash-bound complete native PSG-Audio audit to a CURRENT candidate."""
import os
for key in ['OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS']:os.environ[key]='1'
os.environ['CUDA_VISIBLE_DEVICES']=''
from pathlib import Path
import argparse,json,sys
import numpy as np
from check_event2000_current_candidate import sha,load_model,check


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ['native-audit','output','reference-code']:p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args();native=a.native_audit.resolve();out=a.output.resolve();assert 'experiment_ready' not in out.parts
    sys.path.insert(0,str(a.reference_code/'dataset'))
    from experiment_ready.remaining_v1.build_sources import finish
    proof=json.loads((native/'native_validation.json').read_text());assert proof['status']=='NATIVE_PILOT_PASS_NOT_ADMITTED'
    rid=proof['record_id']
    # A batch may contain several records, but a completed or partial record
    # belongs to an immutable adaptation. Choose a new output for a new variant.
    destinations=[out/'record_receipts'/(rid+'.json'),
      out/'native_cache/PSG_AUDIO'/(rid+'.npy'),out/'native_cache/PSG_AUDIO'/(rid+'.valid.npy'),
      out/'signals/PSG_AUDIO'/(rid+'.npz'),out/'plans/PSG_AUDIO'/(rid+'.npz'),
      out/'source_intervals/PSG_AUDIO'/(rid+'.jsonl')]
    assert all(not path.exists() for path in destinations),'IMMUTABLE_RECORD_DESTINATION_EXISTS'
    for name,digest in proof['derived_payload_sha256'].items():assert sha(native/name)==digest
    x=np.load(native/'signal_samples32.npy',allow_pickle=False);valid=np.load(native/'signal_valid32.npy',allow_pickle=False)
    with np.load(native/'event_masks32.npz',allow_pickle=False) as z:positive=z['positive'];known=z['known']
    events=[json.loads(l) for l in (native/'native_intervals.jsonl').read_text().splitlines()]
    duration=proof['duration_seconds'];flow=proof['flow_modality']
    assert flow in ['Thermistor','Pressure']
    flow_domain={'Thermistor':'thermal','Pressure':'nasal_pressure'}[flow]
    r={'dataset_id':'PSG_AUDIO','record_id':rid,'person_group_id':'PSG_AUDIO:'+rid,
      'required_domain':'adult_PSG_Audio_'+flow_domain+'_original_RML_manual_reference','flow_modality':flow,
      'source_duration_seconds':duration,'duration_seconds':duration,'discarded_fractional_tail_seconds':0,
      'source_url':'https://doi.org/10.11922/sciencedb.00345','license':'CC-BY-4.0',
      'source_files':proof['source_files'],'native_audit_sha256':sha(native/'native_validation.json'),
      'references':[],'event_clock_ready':False,'manual_sleep_clock_ready':False,'manual_sleep_reference_ready':False,
      'whole_night_official_AHI_verified':False,'independent_participant_identity_verified':False,
      'event_known_scope':'Original RML manual-stage-covered time; machine-flagged respiratory events, periodic respiration and sub5s events unknown; automatic cleaned RML not used',
      'source_signal_qc':'Explicit '+flow+' transducer, native percentSpO2(1,100], respiratory ADC rails, device ChannelFail metadata; full FIR support with conservative segment-edge exclusion',
      'channels_by_segment':proof['channels_by_segment'],'source_clock':proof['segments']}
    # A second sensor adaptation of the same original must never overwrite the
    # native cache used by an earlier candidate's hash-bound duplicate screen.
    r=finish(out,out/'native_cache',r,x,valid,positive,known,'original_RML_manual_events_v1',events)
    r['protocol']='psgaudio_candidate_window_v1'
    if not r['four_channel_ready'] or r['references'][0]['supervised_windows']==0:
        dest=out/'record_receipts'/(rid+'.json');dest.parent.mkdir(parents=True,exist_ok=True)
        result={'record_id':rid,'status':'HOLD_NO_VALID_CURRENT_SUPERVISED_WINDOWS','record':r,
          'native_audit_sha256':sha(native/'native_validation.json'),'experiment_ready':False}
        dest.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'record_id':rid,'status':result['status']}),flush=True);return
    model,train,code=load_model(a.reference_code)
    result=check(out.parents[1],r,x,valid,positive,known,model,train)
    receipt={'record_id':rid,'status':result['status'],'record':r,'CURRENT_proof':result,
      'native_audit_sha256':sha(native/'native_validation.json'),'reference_code_sha256':code,
      'script_sha256':sha(Path(__file__)),'checker_sha256':sha(Path(__file__).with_name('check_event2000_current_candidate.py')),'experiment_ready':False}
    dest=out/'record_receipts'/(rid+'.json');dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(result),flush=True)


if __name__=='__main__':main()
