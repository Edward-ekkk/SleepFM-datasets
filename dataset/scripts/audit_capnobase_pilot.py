"""Check original waveforms, MATLAB empty labels and source reference clock offsets."""
import argparse,collections,hashlib,json
import numpy as np
from capnobase_native_reader import read_capnobase
from stage_two_tier_payloads import REPO,dump,sha

def main():
    p=argparse.ArgumentParser();p.add_argument('--round',default='round005',choices=['round005','round006']);a=p.parse_args()
    out=REPO/'dataset/catalog/two_tier'/a.round;manifest=json.loads((out/'CAPNOBASE_download_manifest.json').read_text('utf8'));records=[];hashes=collections.defaultdict(list)
    for file in manifest['files']:
        p=REPO/file['cache_path'] if 'cache_path' in file else REPO/'private_cache/two_tier_round005/CAPNOBASE'/file['filename'];assert sha(p)==file['sha256'];r=read_capnobase(p);channels=[];h=hashlib.sha256()
        for name,s in r['signals'].items():
            v=s['values'];b=v.astype('<f8').tobytes();h.update(b);channels.append({'label':name,'sampling_hz':s['sampling_hz'],'samples':len(v),'last_sample_seconds':float(s['relative_sample_time_seconds'][-1]),'extent_seconds_N_over_fs':len(v)/s['sampling_hz'],'finite_fraction':float(np.isfinite(v).mean()),'numeric_sha256':hashlib.sha256(b).hexdigest()})
        labels=[]
        for name,a in r['source_annotation_positions'].items():
            n=len(r['signals'][name.split('/')[0]]['values']);labels.append({'kind':name,'count':len(a),'range':None if not len(a) else [float(np.min(a)),float(np.max(a))],'strictly_increasing':bool(np.all(np.diff(a)>0)),'in_bounds_under_one_based_hypothesis':bool(np.all((a>=1)&(a<=n))),'in_bounds_under_zero_based_hypothesis':bool(np.all((a>=0)&(a<n)))})
        insp=r['source_annotation_positions']['co2/startinsp'];rr=r['reference_series']['rr/co2'];fs=r['signals']['co2']['sampling_hz'];offset=rr['x_original_seconds']-insp[1:]/fs
        intervals=np.diff(insp);valid=(intervals>0)&np.isfinite(intervals)&np.isfinite(rr['y_original_values'])
        error=float(np.max(np.abs(rr['y_original_values'][valid]-60*fs/intervals[valid]))) if np.any(valid) else None
        duration=r['signals']['co2']['relative_sample_time_seconds'][-1]
        result={'case_id':r['case_id'],'signals':channels,'source_ventilation':r['source_ventilation'],'source_label_units':r['source_annotation_position_units'],'source_label_geometry':labels,'MATLAB_empty_arrays_decoded_without_fake_zero_intervals':True,'reference_rr_rows':len(rr['x_original_seconds']),'reference_rr_time_outside_signal_count':int(np.sum((rr['x_original_seconds']<0)|(rr['x_original_seconds']>duration))),'published_rr_x_minus_second_and_later_inspiration_sample_over_fs_seconds':[float(np.min(offset)),float(np.max(offset))],'rr_values_vs_60fs_over_positive_inspiration_difference_max_error':error,'reference_rr_nonfinite_values':int(np.sum(~np.isfinite(rr['y_original_values']))),'nonpositive_inspiration_intervals':int(np.sum(intervals<=0)),'reference_rows_compared_on_finite_positive_intervals':int(np.sum(valid)),'reference_axis_auto_shift_applied':False,'annotation_index_origin_verified':False,'apnea_event_windows':0,'timebase_training_ready':False}
        hashes[h.hexdigest()].append(r['case_id']);records.append(result)
    report={'status':'ORIGINAL_CASES_NATIVE_SIGNALS_PARSED_REFERENCE_CLOCK_HOLD','records':records,'whole_three_signal_duplicate_groups':[v for v in hashes.values() if len(v)>1],'full_training_dedup_completed':False,'strict_training_nights_added':0,'raw_public_rehosting_status':'HOLD_NOT_EXPLICIT_IN_CAPTURED_CUSTOM_TERMS','reference_offset_is_a_measured_numerical_relation_not_a_proven_physiological_delay':True}
    dump(out/'CAPNOBASE_native_audit.json',report);print(json.dumps({'records':len(records),'rr_x_offsets':[r['published_rr_x_minus_second_and_later_inspiration_sample_over_fs_seconds'] for r in records],'duplicate_groups':report['whole_three_signal_duplicate_groups']}),flush=True)

if __name__=='__main__':main()
