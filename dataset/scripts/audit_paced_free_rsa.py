"""Audit all released participant/session clocks; keep protocol labels distinct from apnea."""
import collections,hashlib,json,zipfile
import numpy as np
from paced_free_rsa_reader import read_rsa_series
from stage_two_tier_payloads import REPO,dump,sha


def digest(v):return hashlib.sha256(np.asarray(v,dtype='<f8').tobytes()).hexdigest()

def main():
    out=REPO/'dataset/catalog/two_tier/round006';manifest=json.loads((out/'RSA_download_manifest.json').read_text('utf8'));assert len(manifest['files'])==6 and not manifest['errors']
    cache=REPO/'private_cache/two_tier_round006/PACED_FREE_RSA';crc=[]
    for f in manifest['files']:
        p=REPO/f['cache_path'];assert sha(p)==f['sha256']
        if p.suffix=='.xlsx':
            with zipfile.ZipFile(p) as z:assert z.testzip() is None
            crc.append(p.name)
    signals=read_rsa_series(cache/'resp_hrvb.txt','resp');intervals=read_rsa_series(cache/'RR_long_format.csv','rr');records=[];dups=collections.defaultdict(list)
    for key,r in sorted(signals.items()):
        v=r['values'];t=r['source_time_seconds'];dt=np.diff(t);positive=dt[dt>0];median=float(np.median(positive)) if len(positive) else None
        rr=intervals.get(key);rr_summary=None
        if rr is not None:
            rt=rr['source_time_seconds'];rv=rr['values'];rr_summary={'samples':len(rv),'source_span_seconds':float(rt[-1]-rt[0]),'nonpositive_intervals':int(np.sum(rv<=0)),'nonfinite_values':int(np.sum(~np.isfinite(rv))),'nonincreasing_timestamp_steps':int(np.sum(np.diff(rt)<=0)),'source_time_range':[float(rt.min()),float(rt.max())]}
        rows={'participant_id':key[0],'session_id':key[1],'band_samples':len(v),'band_finite_fraction':float(np.isfinite(v).mean()),'source_band_time_range':[float(t.min()),float(t.max())],'source_band_span_seconds':float(t[-1]-t[0]),'nonincreasing_timestamp_steps':int(np.sum(dt<=0)),'median_positive_time_step_seconds':median,'steps_greater_than_1p5_median':int(np.sum(dt>median*1.5)) if median else None,'max_timestamp_gap_seconds':float(dt.max()),'source_protocol_step_values':sorted(set(r['protocol_step'].tolist())),'source_paced_free_values':sorted(set(r['source_paced_vs_free'].tolist())),'numeric_sha256':digest(v),'RR_reference':rr_summary,'timebase_training_ready':False,'apnea_event_windows':0}
        records.append(rows);dups[digest(v)].append('/'.join(key))
    report={'status':'ALL_RELEASED_BAND_AND_RR_SERIES_PARSED_PARTIAL_ONLY','source_version_record':23820925,'version_19115193_is_same_cohort_not_added_again':True,'published_participants':35,'actual_band_participants':len({k[0] for k in signals}),'actual_RR_participants':len({k[0] for k in intervals}),'band_sessions':len(signals),'RR_sessions':len(intervals),'band_without_RR':[list(k) for k in signals if k not in intervals],'RR_without_band':[list(k) for k in intervals if k not in signals],'records':records,'workbook_zip_crc_pass':crc,'raw_RR_workbook_numeric_conversion_not_yet_audited':True,'whole_band_array_duplicate_groups':[v for v in dups.values() if len(v)>1],'full_training_dedup_completed':False,'strict_training_nights_added':0,'task_labels_are_not_sleep_apnea_events':True}
    dump(out/'RSA_native_audit.json',report);print(json.dumps({k:v for k,v in report.items() if k!='records'}),flush=True)


if __name__=='__main__':main()
