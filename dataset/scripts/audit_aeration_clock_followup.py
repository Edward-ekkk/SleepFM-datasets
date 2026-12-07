"""Trace suspicious processed clocks and RR values back to source device files."""
import csv,json
import numpy as np
from stage_two_tier_payloads import REPO,dump,sha
from aeration_native_reader import read_raw_device,read_processed,read_pressure
from audit_aeration_pilot import clock_stats,value_stats


def main():
    out=REPO/'dataset/catalog/two_tier/round024';cache=REPO/'private_cache/two_tier_round024/AERATION'
    manifest=json.loads((out/'AERATION_clock_followup_download_manifest.json').read_text('utf8'))
    assert manifest['status']=='COMPLETE_CLOCK_FOLLOWUP'
    for f in manifest['files']:assert sha(REPO/f['cache_path'])==f['sha256']
    proc=read_processed(cache/'Processed_Dataset/ProcessedData_Subject20_PEEP_BH.csv')
    pressure=read_pressure(cache/'PQ_rawData/Subject20_PEEP_BH_raw.csv')
    stamp=pressure['source_metadata'][0]['start_time_literal'];h,m,s=stamp.split(':');origin=int(h)*3600+int(m)*60+float(s)
    rows=[]
    for channel,folder in [('ecg','ECG'),('ppg','PPG')]:
        path=cache/f'HRM_rawData/{folder}/S20_{folder}.csv';raw=read_raw_device(path)
        with path.open(newline='') as stream:
            reader=csv.reader(stream);next(reader);values=np.asarray([[float(v) for v in r[1:]] for r in reader])
        assert np.array_equal(values,raw['values'],equal_nan=True)
        g=proc['modalities'][channel];indices=np.flatnonzero(np.isclose(raw['source_time_of_day_seconds'],origin+g['time_seconds'][0],rtol=0,atol=1e-7))
        assert len(indices)==1;start=int(indices[0]);count=len(g['time_seconds'])
        block=raw['values'][start:start+count];clock=raw['source_time_of_day_seconds'][start:start+count]-origin
        assert np.array_equal(block,g['values'],equal_nan=True)
        assert np.allclose(clock,g['time_seconds'],rtol=0,atol=1e-8)
        stats=clock_stats(clock);gap=max(stats['largest_gaps'],key=lambda x:x['delta_seconds'])
        i=gap['after_source_data_row_1based']-1
        rows.append({'modality':channel,'raw_file':str(path.relative_to(REPO)).replace('\\','/'),
                     'raw_stream_rows':len(raw['values']),'matched_start_raw_row_1based':start+1,
                     'processed_complete_values_equal_raw_slice':True,'processed_clock_equal_raw_clock_minus_author_start':True,
                     'largest_gap_seconds':gap['delta_seconds'],'raw_gap_start_text':raw['source_time_text'][start+i],
                     'raw_gap_end_text':raw['source_time_text'][start+i+1],
                     'raw_clock_gap_confirmed':True,'cause_proven_device_dropout':False,
                     'gap_crosses_nominal350s_trial_boundary':bool(gap['start_seconds']<350<gap['end_seconds']),
                     'gap_is_not_35s_wholly_inside_the350s_trial':True,
                     'recording_pause_vs_device_failure_not_resolved':True,
                     'nominal_350s_trial_points_after350s':int((clock>350).sum())})
    belts=[]
    for subject in [10,20]:
        raw=read_raw_device(cache/f'HRM_rawData/HRB/{subject}.txt')
        p=read_processed(cache/f'Processed_Dataset/ProcessedData_Subject{subject:02d}_PEEP_BH.csv')['modalities']['heart_rate_belt']
        indices=p['values'][:,-1];assert np.all(indices==np.rint(indices));ix=indices.astype(int)-1
        assert ix.min()>=0 and ix.max()<len(raw['values'])
        assert np.array_equal(p['values'][:,0],raw['values'][ix,2],equal_nan=True)
        actual_rr=raw['values'][ix,1]
        belts.append({'subject':subject,'processed_rows':len(ix),'raw_row_index_first':int(indices[0]),'raw_row_index_last':int(indices[-1]),
                      'processed_HR_matches_raw_HR_at_those_rows':True,'processed_RR_is_source_row_index':True,
                      'actual_raw_rr_ms_stats':value_stats(actual_rr),'actual_rr_differs_from_processed_index':bool(np.any(actual_rr!=indices)),
                      'source_and_processed_clocks_not_automatically_realigned':True})
    result={'status':'COMPLETE_RAW_CLOCK_AND_RR_ATTRIBUTION','source20_clock_checks':rows,'HRB_checks':belts,
            'author_code_evidence':{'file':'Code/DataProcessing.m','RR_assignment_line':233,'RR_output_line':463,'zero_allocation_line':440},
            'new_participants_added':0,'new_trial_records_counted':0,'strict_training_nights_added':0,'new_TimeBase_inference':0}
    dump(out/'AERATION_raw_clock_and_RR_audit.json',result);print(json.dumps(result),flush=True)


if __name__=='__main__':main()
