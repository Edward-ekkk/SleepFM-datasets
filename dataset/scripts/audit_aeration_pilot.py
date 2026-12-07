"""Independent CSV numeric decoding, calibration and per-device clock checks."""
import collections
import csv
import hashlib
import json
import re
import numpy as np
from stage_two_tier_payloads import REPO,dump,sha
from aeration_native_reader import read_pressure,read_processed


def independent_numeric(path,columns=None):
    with path.open(newline='',encoding='utf-8-sig') as stream:
        rows=csv.reader(stream);next(rows)
        return np.asarray([[float(v) for v in (row[:columns] if columns else row)] for row in rows])


def value_stats(values):
    finite=np.isfinite(values)
    return {'shape':list(values.shape),'finite_values':int(finite.sum()),'nonfinite_values':int((~finite).sum()),
            'minimum':float(values[finite].min()) if finite.any() else None,
            'maximum':float(values[finite].max()) if finite.any() else None,
            'values_sha256':hashlib.sha256(values.astype('<f8').tobytes()).hexdigest()}


def clock_stats(t):
    dt=np.diff(t);positive=dt[dt>0];median=float(np.median(positive)) if len(positive) else None
    gaps=np.flatnonzero(dt>max(0.001,median*1.5)) if median else np.array([],dtype=int)
    biggest=sorted(gaps,key=lambda i:dt[i],reverse=True)[:5]
    return {'samples':len(t),'first_seconds':float(t[0]),'last_seconds':float(t[-1]),
            'span_seconds':float(t[-1]-t[0]),'all_finite':bool(np.isfinite(t).all()),
            'duplicate_timestamp_steps':int((dt==0).sum()),'reverse_timestamp_steps':int((dt<0).sum()),
            'minimum_step_seconds':float(dt.min()),'median_positive_step_seconds':median,
            'maximum_step_seconds':float(dt.max()),'gaps_above_1_5_median_steps':int(len(gaps)),
            'largest_gaps':[{'after_source_data_row_1based':int(i+1),'start_seconds':float(t[i]),'end_seconds':float(t[i+1]),'delta_seconds':float(dt[i])} for i in biggest]}


def main():
    out=REPO/'dataset/catalog/two_tier/round024';cache=REPO/'private_cache/two_tier_round024/AERATION'
    manifest=json.loads((out/'AERATION_download_manifest.json').read_text('utf8'))
    assert manifest['status']=='COMPLETE_FIXED3_PILOT'
    for f in manifest['files']:assert sha(REPO/f['cache_path'])==f['sha256']
    records=[];fingerprints=collections.defaultdict(list)
    for selected in manifest['selected_trials']:
        m=re.search(r'Subject(\d+)_(.+)\.csv',selected);subject=int(m[1]);trial=m[2]
        rawpath=cache/f'PQ_rawData/Subject{subject}_{trial}_raw.csv'
        unitpath=cache/f'PQ_rawData/Subject{subject}_{trial}.csv'
        raw=read_pressure(rawpath);unit=read_pressure(unitpath);proc=read_processed(cache/selected)
        for path,array,columns in [(rawpath,raw['source_numeric'],4),(unitpath,unit['source_numeric'],4),(cache/selected,proc['source_matrix'],None)]:
            assert np.array_equal(array,independent_numeric(path,columns),equal_nan=True)
        assert np.array_equal(raw['time_seconds'],unit['time_seconds'])
        # Exact constants from the author acquisition code, without executing it.
        converted=((raw['pressure_values']-.1*(2**14))/(.8*(2**14)/2)-1)*70.306957829636
        error=float(np.max(np.abs(converted-unit['pressure_values'])))
        assert np.allclose(converted,unit['pressure_values'],rtol=0,atol=1e-11)
        groups={}
        for name,group in proc['modalities'].items():
            stat={'clock':clock_stats(group['time_seconds']),'values':value_stats(group['values']),
                  'trailing_layout_padding_rows':group['trailing_layout_padding_rows'],
                  'source_columns':group['source_columns']}
            groups[name]=stat;fingerprints[(name,stat['values']['values_sha256'])].append(selected)
        pq=proc['modalities']['pressure_flow'];n=pq['source_rows']
        assert n==raw['acquired_rows']==unit['acquired_rows']
        pressure_prefix=np.c_[pq['time_seconds'],pq['values'][:,:3]]
        assert np.array_equal(pressure_prefix,unit['source_numeric'][:n],equal_nan=True)
        p=pq['values'];dp=p[:,1]-p[:,2];a1=np.pi*(.015/2)**2;a2=np.pi*(.010/2)**2
        flow=1000*.97*a2*np.sqrt(2*np.abs(dp)*98.0665/(1.225*(1-(a2/a1)**2)))
        flow=np.where(p[:,0]<=0,flow,-flow)
        flow_error=float(np.max(np.abs(flow-p[:,3])));assert np.allclose(flow,p[:,3],rtol=0,atol=1e-11)
        idx=proc['inspiratory_indices_source'];assert np.all(idx==np.rint(idx)) and np.all((idx>=1)&(idx<=n))
        hrb=proc['modalities'].get('heart_rate_belt')
        hrbindex=None if hrb is None else bool(np.all(np.diff(hrb['values'][:,-1])==1))
        record={'subject':subject,'trial':trial,'processed_path':selected,'independent_all_numeric_CSV_decode_equal':True,
                'raw_pressure_clock':clock_stats(raw['acquired_time_seconds']),'raw_pressure_values':value_stats(raw['acquired_pressure_values']),
                'raw_ADC_0_or_16383_count':int(((raw['acquired_pressure_values']==0)|(raw['acquired_pressure_values']==16383)).sum()),
                'raw_ADC_integers':bool(np.all(raw['acquired_pressure_values']==np.rint(raw['acquired_pressure_values']))),
                'raw_and_calibrated_clock_exact_match':True,'calibration_max_abs_error':error,
                'processed_pressure_is_exact_calibrated_prefix':True,
                'raw_pressure_tail_not_in_processed_samples':int(len(raw['time_seconds'])-n),
                'raw_tail_is_zero_preallocation_not_acquired_dropout':True,
                'raw_tail_original_time_seconds':float(raw['time_seconds'][-1]) if n<len(raw['time_seconds']) else None,
                'flow_recalculation_max_abs_error':flow_error,'modalities':groups,
                'inspiratory_indices_count':len(idx),'clinical_supervision_windows':0,
                'processed_HRB_RR_values_are_consecutive_row_indices':hrbindex,'timebase_training_ready':False}
        records.append(record)
        print(json.dumps({'subject':subject,'trial':trial,'raw_seconds':record['raw_pressure_clock']['span_seconds'],
                          'zero_time_steps':record['raw_pressure_clock']['duplicate_timestamp_steps'],
                          'processed_RR_is_row_counter':hrbindex}),flush=True)
    result={'status':'COMPLETE_FIXED3_PARTIAL_ONLY','records':records,'unique_trial_records':3,'participants_in_pilot':3,
            'same_trial_raw_calibrated_processed_views_counted_once':True,
            'complete_numeric_CSV_files_checked':9,'same_modality_value_duplicate_groups':[{'modality':k[0],'records':v} for k,v in fingerprints.items() if len(v)>1],
            'full_training_dedup_completed':False,'strict_training_nights_added':0,'new_TimeBase_inference':0,
            'original_EIT_binary_and_all_ECG_PPG_streams_not_claimed_downloaded':True}
    dump(out/'AERATION_native_audit.json',result)


if __name__=='__main__':main()
