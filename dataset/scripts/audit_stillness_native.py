"""Audit complete acquired breathing records, preserving native clock problems."""
import collections, hashlib, json
import numpy as np
from stage_two_tier_payloads import REPO, dump, sha
from stillness_native_reader import read_stillness_respiration, read_stillness_summary


def rail_runs(values, timestamps, rail):
    on = values==rail
    edges = np.diff(np.r_[False,on,False].astype(np.int8))
    starts, ends = np.flatnonzero(edges==1), np.flatnonzero(edges==-1)
    longest = int(np.argmax(ends-starts)) if len(starts) else None
    if longest is None: return {'samples':0, 'runs':0, 'longest_run_samples':0, 'longest_run_nominal_seconds':0}
    a,b = int(starts[longest]), int(ends[longest])
    return {'samples':int(on.sum()), 'fraction':float(on.mean()), 'runs':len(starts),
            'longest_run_samples':b-a, 'longest_run_nominal_seconds':(b-a)/25.6,
            'longest_run_start_sample':a, 'longest_run_end_exclusive':b,
            'longest_run_timestamp_span_seconds':float((timestamps[b-1]-timestamps[a])/1e9)}


def main():
    out = REPO/'dataset/catalog/two_tier/round018'
    manifest = json.loads((out/'STILLNESS2025_download_manifest.json').read_text('utf8'))
    records=[]; hashes=collections.defaultdict(list)
    for f in manifest['files']:
        p=REPO/f['cache_path']; assert sha(p)==f['sha256']
        if not f['member'].endswith('/respiration.csv'): continue
        r=read_stillness_respiration(p); t=r['timestamp_ns_utc']; v=r['values']; dt=np.diff(t)
        # A separate lexical parser checks every stored value, with no transformations.
        direct=np.loadtxt(p, delimiter=',', skiprows=1, usecols=1, dtype=np.int32)
        assert np.array_equal(v,direct)
        summary=read_stillness_summary(p.with_name('summary.csv'))
        flags={k:dict(collections.Counter(row[k] for row in summary['rows']))
               for k in ['BELT OFF','LEAD OFF','MOTION','BODY POSITION']}
        digest=hashlib.sha256(v.astype('<i4').tobytes()).hexdigest(); hashes[digest].append(p.parent.name)
        issue=np.flatnonzero(dt<=0)
        record={'participant':p.parent.name,'samples':len(v),'file_sha256':f['sha256'],
                'first_timestamp_ns_utc':int(t[0]),'last_timestamp_ns_utc':int(t[-1]),
                'first_last_span_seconds':float((t[-1]-t[0])/1e9),
                'effective_hz_from_count_and_span':float((len(v)-1)*1e9/(t[-1]-t[0])),
                'median_step_ms':float(np.median(dt)/1e6),'min_step_ms':float(dt.min()/1e6),'max_step_ms':float(dt.max()/1e6),
                'nonincreasing_steps':int(len(issue)), 'clock_issues':[{'after_sample':int(i),'step_ns':int(dt[i])} for i in issue],
                'gaps_above_1_5_nominal_intervals':int(np.sum(dt>1.5e9/25.6)),
                'min':int(v.min()),'max':int(v.max()),'out_of_10bit_range':int(np.sum((v<0)|(v>1023))),
                'rail_0':rail_runs(v,t,0), 'rail_1023':rail_runs(v,t,1023),
                'summary_rows':len(summary['rows']),'device_flags_and_states_row_counts':flags,
                'summary_HRC_below_50_rows':sum(float(row['HRC(%)'])<50 for row in summary['rows']),
                'summary_clock_nonincreasing_steps':int(np.sum(np.diff(summary['timestamp_ns_utc'])<=0)),
                'values_sha256':digest,'timestamp_and_values_sha256':hashlib.sha256(t.astype('<i8').tobytes()+v.astype('<i4').tobytes()).hexdigest(),
                'reader_source_values_equal':True,'supervised_apnea_windows':0}
        records.append(record)
        print(json.dumps({k:record[k] for k in ['participant','samples','first_last_span_seconds','nonincreasing_steps','rail_0','rail_1023']}),flush=True)
    dump(out/'STILLNESS2025_native_audit.json',{'status':'COMPLETE_ACQUIRED_RESPIRATION_ONLY_PARTIAL',
         'records':sorted(records,key=lambda x:x['participant']),'participants_acquired':len(records),
         'exact_value_duplicate_groups':[g for g in hashes.values() if len(g)>1],
         'full_training_dedup_completed':False,'clinical_event_labels_present':False,'strict_training_nights_added':0,
         'new_TimeBase_evaluations':0,'ECG_and_accelerometer_originals_acquired':False,
         'clock_and_quality_issues_not_repaired':True,'movement_segments_are_derived_not_manual_event_labels':True})


if __name__=='__main__': main()
