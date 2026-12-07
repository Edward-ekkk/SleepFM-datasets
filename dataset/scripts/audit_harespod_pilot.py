"""Validate actual released values and record source-stage and marker-clock limits."""
import collections,hashlib,json
import numpy as np
from stage_two_tier_payloads import REPO,dump,sha
from harespod_release_reader import read_harespod_csv,read_harespod_markers


def main():
    out=REPO/'dataset/catalog/two_tier/round020';m=json.loads((out/'HARESPOD_pilot_members.json').read_text('utf8'))
    records=[];hashes=collections.defaultdict(list)
    for group in m['selected']:
        files=[x for x in m['files'] if x['member'].split('/')[1]==group];channels=[];raw_signals={}
        for f in files:
            p=REPO/f['cache_path'];assert sha(p)==f['sha256']
            if p.suffix!='.csv':continue
            r=read_harespod_csv(p);t=r['timestamp_ns_naive'];v=r['values'];dt=np.diff(t);finite=np.isfinite(v)
            # A separate streaming lexical pass checks each original timestamp and float value.
            index=0
            with p.open(encoding='utf-8-sig') as handle:
                for line in handle:
                    if not line.strip():continue
                    clock,value=line.rstrip().split(',')
                    actual=float(value)
                    if clock!=r['source_timestamp_text'][index] or not (actual==v[index] or (np.isnan(actual) and np.isnan(v[index]))):raise ValueError('Native row mismatch')
                    index+=1
            assert index==len(v);raw_signals[r['signal_type']]=r
            digest=hashlib.sha256(v.astype('<f8').tobytes()).hexdigest();hashes[(r['signal_type'],digest)].append(group)
            channels.append({'file':p.name,'signal':r['signal_type'],'processing_stage':r['processing_stage'],'samples':len(v),
              'first_timestamp_text':str(r['source_timestamp_text'][0]),'last_timestamp_text':str(r['source_timestamp_text'][-1]),
              'first_last_span_seconds':float((t[-1]-t[0])/1e9),'median_step_ms':float(np.median(dt)/1e6),
              'min_step_ms':float(dt.min()/1e6),'max_step_ms':float(dt.max()/1e6),'nonincreasing_steps':int(np.sum(dt<=0)),
              'gaps_above_1_5_median':int(np.sum(dt>1.5*np.median(dt))),'finite_fraction':float(finite.mean()),
              'min':float(v[finite].min()) if finite.any() else None,'max':float(v[finite].max()) if finite.any() else None,
              'zeros':int(np.sum(v==0)),'ones':int(np.sum(v==1)), 'units':r['units'],
              'normalized_by_author':r['normalized_by_author'],'values_sha256':digest,
              'timestamp_and_values_sha256':hashlib.sha256(t.astype('<i8').tobytes()+v.astype('<f8').tobytes()).hexdigest(),
              'independent_complete_row_comparison':True})
        assert set(raw_signals)=={'rsp','spo','spv','hr','prt'}
        start=max(int(r['timestamp_ns_naive'][0]) for r in raw_signals.values());end=min(int(r['timestamp_ns_naive'][-1]) for r in raw_signals.values())
        marker_file=next((f for f in files if f['member'].endswith('/key_timestamp.txt')),None)
        markers=None
        if marker_file:
            markers=read_harespod_markers(REPO/marker_file['cache_path']);times=np.array([x['timestamp_ns_naive'] for x in markers['markers']],dtype=np.int64)
            markers['within_common_sensor_span_without_shift']=int(np.sum((times>=start)&(times<=end)))
            markers['diagnostic_shift_hours_not_applied']={str(hours):int(np.sum((times+hours*3600*10**9>=start)&(times+hours*3600*10**9<=end))) for hours in [-8,0,8]}
            markers['manual_alignment_still_required']=markers['within_common_sensor_span_without_shift']!=len(times)
        record={'group':group,'release_branch':files[0]['member'].split('/')[0],'channels':channels,
                'common_sensor_span_seconds':max(0,(end-start)/1e9),'altitude_markers':markers,
                'continuous_release_does_not_mean_unprocessed_measurement':True,'clinical_supervision_windows':0}
        records.append(record);print(json.dumps({'group':group,'channels':[(c['signal'],c['samples'],c['min'],c['max'],c['median_step_ms']) for c in channels],
                                               'markers_in_span':markers['within_common_sensor_span_without_shift'] if markers else None}),flush=True)
    dump(out/'HARESPOD_native_pilot_audit.json',{'records':records,'record_groups_numerically_audited':len(records),
      'main_release_groups_in_archive':15,'incomplete_groups_in_archive':8,
      'same_signal_value_duplicate_groups':[{'signal':k[0],'groups':v} for k,v in hashes.items() if len(v)>1],
      'all23_groups_numerically_audited':False,'full_training_dedup_completed':False,
      'strict_training_nights_added':0,'new_TimeBase_evaluations':0})


if __name__=='__main__':main()
