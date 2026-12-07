"""Independent complete CSV decode, clocks, missingness and case identity."""
import csv
import gzip
import hashlib
import io
import json
import numpy as np
from stage_two_tier_payloads import REPO,dump,sha
from vitaldb_native_reader import read_track


def runs(mask):
    edges=np.diff(np.r_[False,mask,False].astype(np.int8))
    return list(zip(np.flatnonzero(edges==1),np.flatnonzero(edges==-1)))


def main():
    out=REPO/'dataset/catalog/two_tier/round028'
    m=json.loads((out/'VITALDB_download_manifest.json').read_text('utf8'))
    assert not m['holds'] and len(m['files'])==6
    gate=json.loads((out/'VITALDB_SOURCE_GATE.json').read_text('utf8'))
    cases={int(x['caseid']):x for x in csv.DictReader(io.StringIO(gzip.decompress(
        (REPO/'private_cache/two_tier_round028/VITALDB/cases.response').read_bytes()).decode('utf-8-sig')))}
    audits=[]
    for f in m['files']:
        path=REPO/f['cache_path'];assert sha(path)==f['sha256']
        kind='waveform' if f['track']=='Primus/CO2' else 'numeric'
        r=read_track(path,kind);assert r['track']==f['track']
        text=gzip.decompress(path.read_bytes()).decode('utf-8-sig')
        rows=csv.reader(io.StringIO(text));next(rows)
        independent=np.array([[float(x) if x.strip() else float('nan') for x in row] for row in rows])
        assert np.array_equal(independent[:,0],r['source_time_column'],equal_nan=True)
        assert np.array_equal(independent[:,1],r['values'],equal_nan=True)
        t=r['time_seconds'];y=r['values'];ok=np.isfinite(y);dt=np.diff(t)
        item={'caseid':f['caseid'],'subjectid':cases[f['caseid']]['subjectid'],
              'track':f['track'],'kind':kind,'complete_csv_independent_decode_equal':True,
              'rows':len(y),'finite_value_count':int(ok.sum()),'missing_value_count':int((~ok).sum()),
              'first_time_seconds':float(t[0]),'last_time_seconds':float(t[-1]),
              'observed_value_time_first_seconds':float(t[ok][0]),
              'observed_value_time_last_seconds':float(t[ok][-1]),
              'value_min':float(np.nanmin(y)),'value_max':float(np.nanmax(y)),
              'nonincreasing_time_steps':int((dt<=0).sum()),
              'whole_values_float64_sha256':hashlib.sha256(np.ascontiguousarray(y,dtype='<f8').tobytes()).hexdigest(),
              'native_jitter_recoverable':r.get('native_jitter_recoverable',True),
              'caseend_seconds':float(cases[f['caseid']]['caseend'])}
        if kind=='waveform':
            step=r['sampling_interval_seconds'];missing=runs(~ok);zeros=runs(y==0)
            item.update(sampling_hz=1/step,finite_sample_support_seconds=float(ok.sum()*step),
                        declared_end_seconds=r['declared_end_seconds'],
                        computed_last_minus_declared_end_seconds=r['computed_last_minus_declared_end_seconds'],
                        end_check='Source end marker rounded; generated axis uses declared interval, never linspace-to-end',
                        missing_runs=[{'start_index':int(a),'stop_exclusive':int(b),
                                       'start_seconds':float(t[a]),'sample_support_seconds':float((b-a)*step),
                                       'edge':bool(a==0 or b==len(y))} for a,b in missing],
                        longest_zero_run_seconds=float(max((b-a for a,b in zeros),default=0)*step),
                        zero_run_interpretation='CO2 zero is not independently labelled apnea, disconnection or clipping')
            assert abs(item['computed_last_minus_declared_end_seconds'])<=.051
        else:
            med=float(np.median(dt));gap_ix=np.flatnonzero(dt>3*med)
            item.update(median_interval_seconds=med,max_interval_seconds=float(dt.max()),
                        diagnostic_gap_threshold_seconds=3*med,
                        gaps_above_three_median_intervals=[{'left_seconds':float(t[i]),'right_seconds':float(t[i+1]),
                                                           'interval_seconds':float(dt[i])} for i in gap_ix],
                        out_of_0_to_100_count=int(((y<0)|(y>100)).sum()),
                        continuous_valid_duration_seconds=None,
                        gap_interpretation='API omits missing numeric rows; gap is observable, cause and exact valid duration unknown')
        audits.append(item)
    paired=[]
    for case in gate['selected_cases']:
        items=[a for a in audits if a['caseid']==case['caseid']]
        paired.append({'caseid':case['caseid'],'subjectid':case['subjectid'],
                       'common_observation_envelope_seconds':max(0,min(a['observed_value_time_last_seconds'] for a in items)-max(a['observed_value_time_first_seconds'] for a in items)),
                       'envelope_is_not_continuous_joint_validity':True})
    report={'status':'COMPLETE_FIXED3_PARTIAL_CAPNOGRAPHY_SPO2','source_cases':gate['cases'],
            'source_unique_subjectids':gate['unique_pseudonymous_subjectids'],
            'selected_case_ids':[x['caseid'] for x in gate['selected_cases']],
            'selected_distinct_subjectids':len({x['subjectid'] for x in gate['selected_cases']}),
            'files':audits,'paired_cases':paired,
            'whole_value_duplicate_pairs':[(a['caseid'],b['caseid'],a['track']) for i,a in enumerate(audits)
                for b in audits[i+1:] if a['track']==b['track'] and a['whole_values_float64_sha256']==b['whole_values_float64_sha256']],
            'capnography_is_not_airflow':True,'has_target_chest_abdominal_pair':False,
            'has_manual_sleep_respiratory_events':False,'complete_training_dedup_done':False,
            'clinical_supervised_windows':None,'strict_training_nights_added':0,
            'existing_1475_repairs':0,'new_TimeBase_evaluations':0}
    dump(out/'VITALDB_native_audit.json',report)
    print(json.dumps({'status':report['status'],'tracks':len(audits),'cases':paired,
                      'strict_admissions':0}),flush=True)


if __name__=='__main__':main()
