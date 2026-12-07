"""Audit every stored respiratory/SpO2 sample and clock in acquired complete HDFs."""
import collections,hashlib,json
from datetime import datetime,timezone
import h5py
import numpy as np
from stage_two_tier_payloads import REPO,dump,sha
from handcycling_native_reader import read_handcycling_native


def main():
    out=REPO/'dataset/catalog/two_tier/round016';m=json.loads((out/'HANDCYCLING_download_manifest.json').read_text('utf8'))
    records=[];groups=collections.defaultdict(list)
    for f in m['files']:
        p=REPO/f['cache_path'];assert sha(p)==f['sha256'];r=read_handcycling_native(p);channels=[]
        with h5py.File(p,'r') as h:
            for name,s in r['signals'].items():
                t=s['timestamp_ms'];v=s['values'];dt=np.diff(t);positive=dt[dt>0];med=int(np.median(positive)) if positive.size else None
                # Independently read each source dataset via read_direct, without reader flattening.
                direct=np.empty(h[s['hdf_path']].shape,dtype=h[s['hdf_path']].dtype);h[s['hdf_path']].read_direct(direct)
                assert np.array_equal(direct.reshape(-1),v,equal_nan=True)
                finite=np.isfinite(v);gaps=np.flatnonzero(dt>1.5*med) if med else np.array([],dtype=int)
                long_gaps=[{'after_sample':int(i),'start_ms':int(t[i]),'next_ms':int(t[i+1]),'interval_seconds':float(dt[i]/1000)} for i in gaps]
                same=np.r_[0,np.flatnonzero(v[1:]!=v[:-1])+1,len(v)];longest=int(np.argmax(np.diff(same)))
                a,b=int(same[longest]),int(same[longest+1]);value_hash=hashlib.sha256(v.tobytes()).hexdigest();groups[(name,value_hash)].append(p.stem)
                channels.append({'name':name,'samples':len(v),'dtype':str(v.dtype),'first_timestamp_ms':int(t[0]),'last_timestamp_ms':int(t[-1]),
                   'first_last_span_seconds':float((t[-1]-t[0])/1000),'median_step_ms':med,'min_step_ms':int(dt.min()),'max_step_ms':int(dt.max()),
                   'nonincreasing_steps':int(np.sum(dt<=0)),'stored_gaps_over_1_5_median':long_gaps,'finite_fraction':float(finite.mean()),
                   'min':float(v[finite].min()) if finite.any() else None,'max':float(v[finite].max()) if finite.any() else None,
                   'zeros':int(np.sum(v==0)),'outside_0_100':int(np.sum((v<0)|(v>100))) if name=='spo2_eng' else None,
                   'largest_equal_value_run_samples':b-a,'equal_run_span_seconds':float((t[b-1]-t[a])/1000),
                   'equal_run_may_contain_timestamp_gaps':bool(np.any(np.diff(t[a:b])>1.5*med)),
                   'values_sha256':value_hash,'timestamp_and_values_sha256':hashlib.sha256(t.astype('<i8').tobytes()+v.tobytes()).hexdigest(),
                   'hdf_read_direct_values_equal':True})
        records.append({'session':p.stem,'same_participant_group':'HANDCYCLING_N_OF_1','file_sha256':f['sha256'],'channels':channels,
                        'timestamp_ms_utc_interpretation_first':datetime.fromtimestamp(r['common_origin_timestamp_ms']/1000,timezone.utc).isoformat(),
                        'no_local_hour_offset_added':True,'only_respiration_oximetry_temperature_numerically_audited':True,
                        'stored_time_gaps_do_not_certify_hardware_cause':True,'clinical_event_windows':0})
        print(p.stem,[(c['name'],c['samples'],c['max_step_ms']) for c in channels],flush=True)
    audit={'status':'ACQUIRED_COMPLETE_MEMBERS_AUDITED_PARTIAL_ONLY','complete_original_sessions':len(records),'participants':1,'records':records,
           'same_channel_value_duplicate_groups':[{'channel':k[0],'sessions':v} for k,v in groups.items() if len(v)>1],
           'complete_release_sessions':42,'parent_zip_md5_not_verified':True,'full_training_dedup_completed':False,
           'strict_training_nights_added':0,'new_TimeBase_evaluations':0,'reader_implementation_changes_existing_originals':False}
    dump(out/'HANDCYCLING_native_audit.json',audit)


if __name__=='__main__':main()
