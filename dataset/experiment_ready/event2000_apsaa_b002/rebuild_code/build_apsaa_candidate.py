"""Build a private APSAA CURRENT candidate from a passing native preflight.

No source or transformed timeseries are published by this program.
"""
import os
for key in ['OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS']:os.environ[key]='1'
os.environ['CUDA_VISIBLE_DEVICES']=''
from pathlib import Path
from decimal import Decimal,ROUND_CEILING
import argparse,csv,hashlib,io,json,sys,zipfile
import numpy as np
from check_event2000_current_candidate import sha,load_model,check

def ceil32(value):return int((Decimal(value)*32).to_integral_value(rounding=ROUND_CEILING))
def dump(path,value):path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ['archive','native-audit','output','reference-code']:p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args();out=a.output.resolve();native=a.native_audit.resolve();assert 'experiment_ready' not in out.parts
    proof=json.loads((native/'native_preflight.json').read_text());rid=proof['record_id']
    assert proof['status']=='NATIVE_RETAINED_CLOCK_BOUNDARY_PASS_NOT_ADMITTED' and not proof['hold_reasons']
    summary=json.loads((native.parent/'native_preflight_summary.json').read_text())
    assert summary['archive']['official_MD5_verified'] and summary['archive']['all_members_CRC_verified']
    assert a.archive.stat().st_size==summary['archive']['bytes']==3927427834
    sys.path.insert(0,str(a.reference_code/'dataset'))
    from experiment_ready.remaining_v1.build_sources import finish,resample
    source={r['member']:r for r in proof['source_files']};duration=proof['duration_seconds'];n=duration*32;x=[];valid=[];channels=[]
    with zipfile.ZipFile(a.archive) as z:
        for c in proof['channels']:
            name=f"{rid}/{rid}_{c['source_channel']}.csv";raw=z.read(name)
            assert len(raw)==source[name]['bytes'] and hashlib.sha256(raw).hexdigest()==source[name]['sha256']
            values=np.loadtxt(io.BytesIO(raw),skiprows=1,dtype=np.float64,ndmin=1)
            assert len(values)==c['native_samples'] and hashlib.sha256(values.astype('<f8').tobytes()).hexdigest()==c['native_float64_sha256']
            good=np.isfinite(values);oxygen=c['canonical_channel']=='SpO2'
            if oxygen:good&=(values>1)&(values<=100)
            y,g,method=resample(values,good,c['native_fs_hz'],n,oxygen=oxygen)
            x.append(y);valid.append(g);channels.append(c|dict(resampling=method))
        annotation=f'{rid}/{rid}_Annotations.csv';raw=z.read(annotation)
        assert hashlib.sha256(raw).hexdigest()==source[annotation]['sha256']
        original_events=list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))))
    assert sha(native/'native_intervals.private.jsonl')==proof['native_intervals_sha256']
    events=[json.loads(s) for s in (native/'native_intervals.private.jsonl').read_text().splitlines()]
    assert len(events)==len(original_events)
    positive=np.zeros(n,np.uint8);known=np.ones(n,bool)
    for e,original in zip(events,original_events):
        h,m,s=map(int,original['Start_Time'].split(':'));onset=Decimal(h*3600+m*60+s)
        length=Decimal(original['Duration']);kind=original['Event_Name']
        is_positive=kind in {'Obstructive Apnea','Central Apnea','Mixed Apnea','Hypopnea'}
        assert e['native_type']==kind and Decimal(e['onset_decimal_seconds'])==onset
        assert Decimal(e['duration_decimal_seconds'])==length and Decimal(e['end_decimal_seconds'])==onset+length
        assert e['positive']==is_positive and e['exclude_from_supervision']==(kind=='No Effort' or (is_positive and length<5))
        lo,hi=ceil32(e['onset_decimal_seconds']),ceil32(e['end_decimal_seconds'])
        # Fractional end is discarded, not stretched or padded. The CURRENT
        # tail trim excludes it; source endpoints are retained in the ledger.
        if e['positive'] or e['native_type']=='No Effort':
            if Decimal(e['end_decimal_seconds'])>Decimal(proof['common_source_duration_decimal_seconds']):
                assert Decimal(e['onset_decimal_seconds'])>=Decimal(duration-900),'TRUNCATION_INTERSECTS_RETAINED_CLOCK'
                # Source data end within this tail event. Keep its original
                # endpoints, mark its observed prefix unknown, and never shift.
                known[max(0,lo):min(n,hi)]=False
        e['start_sample32']=lo;e['end_sample32']=hi
        if e['positive']:positive[max(0,lo):min(n,hi)]=1
        if e['exclude_from_supervision']:known[max(0,lo):min(n,hi)]=False
    x=np.stack(x);valid=np.stack(valid)
    r=dict(dataset_id='APSAA',record_id=rid,person_group_id='APSAA:'+rid,
      required_domain='adult_APSAA_nasal_pressure_polygraph_manual_reference',flow_modality='nasal_pressure',
      source_duration_seconds=float(proof['common_source_duration_decimal_seconds']),duration_seconds=duration,
      discarded_fractional_tail_seconds=float(proof['discarded_fractional_tail_decimal_seconds']),
      source_url='https://zenodo.org/records/14096541',license='Academic noncommercial research; no redistribution',
      public_payload_redistribution_permitted=False,source_files=proof['source_files'],channels=channels,
      native_audit_sha256=sha(native/'native_preflight.json'),archive_sha256=summary['archive']['sha256'],
      references=[],event_clock_ready=False,manual_sleep_clock_ready=False,manual_sleep_reference_ready=False,
      whole_night_official_AHI_verified=False,independent_participant_identity_verified=False,
      source_format='publisher synchronized numeric CSV export of Embletta Gold polygraphy',
      source_signal_origin='synchronized CSV sample0 and author elapsed manual Start_Time; no additional event shift',
      source_label_resolution_seconds=1,original_pre_export_clock_available=False,
      source_signal_qc='Finite CSV numeric signals, native percent SpO2(1,100], full respiratory FIR support; ADC rails and hardware failure annotations are not supplied',
      event_known_scope='Author manual respiratory intervals on released synchronized recording; No Effort and respiratory events shorter than5s unknown; no sleep-stage coverage claim',
      label_definition='Native one-second onset and decimal duration interpreted as [start,end); ceil projection to32Hz, no invented subsecond onset',
      manual_sleep_hold_reasons=['polygraphy_without_EEG_sleep_stages_or_TST'],
      no_audio_feature_or_annotation_alignment_algorithm_run=True)
    cache=out.parents[2]/'native_cache_apsaa_tail_v2'
    r['event_known_scope']+='; observed prefixes of tail-truncated respiratory references are unknown and outside the fixed retained clock'
    r=finish(out,cache,r,x,valid,positive,known,'manual_APSAA_events_NoEffort_sub5s_tail_boundary_unknown_v2',events)
    r['protocol']='apsaa_candidate_tail_window_v2'
    r['tail_boundary_review']={'original_strict_preflight_sha256':proof['original_strict_preflight_sha256'],
      'boundary_review_script_sha256':proof['boundary_review_script_sha256'],
      'out_of_clock_events_only_in_fixed_trim':True,'source_endpoints_shifted':False,
      'observed_truncated_event_prefix_unknown':True,'CURRENT_retained_clock_changed':False}
    np.save(cache/'APSAA'/(rid+'.positive.npy'),positive,allow_pickle=False)
    np.save(cache/'APSAA'/(rid+'.known.npy'),known,allow_pickle=False)
    if not r['four_channel_ready'] or r['references'][0]['supervised_windows']==0:
        result=dict(record_id=rid,status='HOLD_NO_VALID_CURRENT_SUPERVISED_WINDOWS',record=r,experiment_ready=False)
    else:
        model,train,code=load_model(a.reference_code);result=check(out.parents[1],r,x,valid,positive,known,model,train)
        result=dict(record_id=rid,status=result['status'],record=r,CURRENT_proof=result,reference_code_sha256=code,
          native_audit_sha256=sha(native/'native_preflight.json'),native_intervals_sha256=sha(native/'native_intervals.private.jsonl'),
          script_sha256=sha(Path(__file__)),checker_sha256=sha(Path(__file__).with_name('check_event2000_current_candidate.py')),
          experiment_ready=False)
    dump(out/'record_receipts'/(rid+'.json'),result)
    print(json.dumps({k:result[k] for k in ['record_id','status','experiment_ready']}),flush=True)

if __name__=='__main__':main()
