"""Audit all excerpts and independently reconstruct author breath-marker import."""
import hashlib,io,json,re,zipfile
import numpy as np
from scipy.io import loadmat
from stage_two_tier_payloads import REPO,dump
from rrest_mimic_native_reader import load_rrest_mimic,read_rrest_mimic_record


def main():
    out=REPO/'dataset/catalog/two_tier/round011';cache=REPO/'private_cache/two_tier_round011/RREST_MIMIC'
    data=load_rrest_mimic(cache/'mimic_imp_sqi_data.mat');annotations={}
    with zipfile.ZipFile(cache/'2019_annotations.zip') as z:
        assert z.testzip() is None
        for n in z.namelist():
            m=re.search(r'/ImP_SQI(\d+)_PC_an.mat$',n)
            if m and not n.startswith('__MACOSX/'):
                assert int(m[1]) not in annotations
                annotations[int(m[1])]=loadmat(io.BytesIO(z.read(n)),simplify_cells=True)
    rows=[];signal_hashes={};sourceids={};waveurls={}
    for number in range(1,len(data)+1):
        r=read_rrest_mimic_record(data,number);raw=data[number-1];s=r['source_provenance'];fs=r['waveforms']['ImP']['sampling_hz'];n=len(r['waveforms']['ImP']['values']);h=hashlib.sha256();waves={}
        for key,v in r['waveforms'].items():
            x=v['values'];h.update(key.encode());h.update(np.asarray(x,dtype='<f8').tobytes())
            waves[key]={'samples':len(x),'sampling_hz':v['sampling_hz'],'last_relative_second':float(v['relative_seconds'][-1]),'finite_fraction':float(np.isfinite(x).mean()),'nan_count':int(np.isnan(x).sum())}
        numerics={}
        for key,v in r['monitor_numerics'].items():
            t=np.asarray(v['t'],dtype=float);x=np.asarray(v['v'],dtype=float)
            numerics[key]={'samples':len(x),'time_samples':len(t),'time_and_value_lengths_match':len(t)==len(x),
                'start_seconds':float(t[0]) if len(t) and np.isfinite(t[0]) else None,'end_seconds':float(t[-1]) if len(t) and np.isfinite(t[-1]) else None,
                'nonfinite_time_samples':int((~np.isfinite(t)).sum()),'nonincreasing_steps':int((np.diff(t)<=0).sum()),
                'finite_fraction':float(np.isfinite(x).mean()) if len(x) else None,'all_missing':bool(not np.isfinite(x).any()),'zero_values':int((x==0).sum())}
        a=r['manual_breath_annotations'];b=a['breath_els']['source_matlab_1based_samples'];starts=a['win_start_els']['source_matlab_1based_samples'];ends=a['win_end_els']['source_matlab_1based_samples'];rr=r['manual_window_rr']
        assert len(starts)==len(ends)==len(rr)
        union=0.;last=None
        for lo,hi in sorted(zip((starts-1)/fs,(ends-1)/fs)):
            union+=max(0.,hi-max(lo,last if last is not None else lo));last=max(hi,last if last is not None else hi)
        expected_starts=[];expected_ends=[];expected_b=[];expected_rr=[];qual_count=None
        if number in annotations:
            an=annotations[number];times=np.atleast_1d(an.get('pk_anns',{}).get('t',[]));qual_count=len(np.atleast_1d(an.get('qual',{}).get('t',[])))
            for start in np.arange(0,(n-1)/fs+1e-9,32):
                chosen=times[(times>=start)&(times<=start+32)]
                if len(chosen)>1:
                    expected_starts.append(start*fs+1);expected_ends.append((start+32)*fs+1)
                    expected_b.extend(np.floor(chosen*fs+1+0.5).astype(np.int64));expected_rr.append(60*(len(chosen)-1)/(chosen.max()-chosen.min()))
        matches=all(np.array_equal(actual,np.asarray(exp)) for actual,exp in [(starts,expected_starts),(ends,expected_ends),(b,expected_b)])
        rr_matches=len(rr)==len(expected_rr) and bool(np.allclose(rr,expected_rr,rtol=1e-10,atol=1e-10))
        row={'record_number':number,'source_id':s['id'],'source_waveform_url':s['source']['waves'],'waveforms':waves,'numerics':numerics,
            'manual_32second_windows':len(starts),'unique_manual_breath_supervised_seconds':union,'manual_breath_count':len(b),
            'breath_samples_out_of_range':int(((b<1)|(b>n)).sum()),'breath_nonincreasing_steps':int((np.diff(b)<=0).sum()),
            'manual_windows_out_of_range':int(((starts<1)|(ends>n)|(ends<starts)).sum()),'window_durations_seconds':sorted(set(((ends-starts)/fs).tolist())),
            'original_annotation_file_present':number in annotations,'original_quality_marker_count':qual_count,
            'independent_reimport_matches_samples':matches,'independent_reimport_matches_rr':rr_matches,
            'whole_three_waveform_sha256':h.hexdigest(),'clinical_apnea_supervision_windows':0}
        rows.append(row);signal_hashes.setdefault(h.hexdigest(),[]).append(number);sourceids.setdefault(s['id'],[]).append(number);waveurls.setdefault(s['source']['waves'],[]).append(number)
    report={'status':'ALL_PUBLISHED_EXCERPTS_READ_PARTIAL_ONLY','published_excerpts':len(rows),'distinct_source_subject_ids':len(sourceids),
        'annotation_files':len(annotations),'records_with_breath_supervision':sum(r['manual_32second_windows']>0 for r in rows),
        'manual_breath_windows':sum(r['manual_32second_windows'] for r in rows),'unique_breath_supervised_seconds_summed_by_record':sum(r['unique_manual_breath_supervised_seconds'] for r in rows),
        'independent_annotation_reimport_all_match':all(r['independent_reimport_matches_samples'] and r['independent_reimport_matches_rr'] for r in rows),
        'source_subject_duplicates':[v for v in sourceids.values() if len(v)>1],'source_waveform_url_duplicates':[v for v in waveurls.values() if len(v)>1],
        'exact_complete_waveform_duplicates':[v for v in signal_hashes.values() if len(v)>1],
        'all_missing_spo2_record_numbers':[r['record_number'] for r in rows if r['numerics']['spo2']['all_missing']],
        'numeric_time_value_length_mismatches':[{'record_number':r['record_number'],'channel':k} for r in rows for k,v in r['numerics'].items() if not v['time_and_value_lengths_match']],
        'records':rows,'lineage':'MIMIC-III matched waveform excerpts; Zenodo 3973770 and 5211463 contain identical waveform and annotation files. These are not separate cohorts.',
        'full_training_dedup_completed':False,'new_independent_sleep_cohorts':0,'strict_training_nights':0,'manual_breaths_not_apnea':True}
    dump(out/'RREST_native_audit.json',report)
    print(json.dumps({k:v for k,v in report.items() if k!='records'},ensure_ascii=False))


if __name__=='__main__':main()
