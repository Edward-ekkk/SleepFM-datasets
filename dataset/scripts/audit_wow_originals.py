"""Verify every original CSV in the published WoW respiratory archive."""
import collections,hashlib,json,re,zipfile
from pathlib import Path
import numpy as np
from wow_native_reader import read_wow_csv
from stage_two_tier_payloads import REPO,dump,sha

def main():
    archive=REPO/'private_cache/two_tier_round002/WOW_RESPIRATION/DataSet_RR.zip';out=REPO/'dataset/catalog/two_tier/round002'
    receipt=json.loads((out/'WOW_download.json').read_text('utf8'));assert sha(archive)==receipt['sha256']
    files=[];groups=collections.defaultdict(dict);duplicate_hashes=collections.defaultdict(list);failures=[]
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        original=[n for n in z.namelist() if n.lower().endswith('.csv') and '/Output/' not in n]
        for name in original:
            try:
                r=read_wow_csv(archive,name,require_monotonic=False);t=r['time_seconds'];v=r['values'];step=np.diff(t);positive=step[step>0];hash_value=hashlib.sha256(z.read(name)).hexdigest();duplicate_hashes[hash_value].append(name)
                signal_hash=hashlib.sha256(v.astype('<f8').tobytes()).hexdigest()
                row={'member':name,'sha256':hash_value,'numeric_values_sha256':signal_hash,'rows':len(t),'columns_including_time':v.shape[1]+1,'source_row_widths':r['source_row_widths'],'time_kind':r['time_kind'],'start':r['original_time_strings'][0],'last':r['original_time_strings'][-1],'duration_seconds':float(t[-1]-t[0]),'nonincreasing_boundaries':len(r['nonincreasing_after_row']),'median_positive_step_seconds':float(np.median(positive)) if len(positive) else None,'max_positive_step_seconds':float(positive.max()) if len(positive) else None,'finite_fraction_by_numeric_column':np.isfinite(v).mean(axis=0).tolist(),'first_column_header':r['header'],'event_supervision_windows':0}
                files.append(row)
                match=re.match(r'(.+test\d+_[^/]+?)_(BioZ|imu_out|rr_out|rr2_out|therm_out)\.csv$',name,re.I)
                if match:groups[match[1]][match[2].lower()]=row
            except Exception as e:failures.append({'member':name,'error':f'{type(e).__name__}: {e}'})
    sessions=[]
    for name,channels in sorted(groups.items()):
        dates=[r for r in channels.values() if r['time_kind']=='naive_wall_clock_datetime'];overlap_start=max((r['start'] for r in dates),default=None);overlap_end=min((r['last'] for r in dates),default=None)
        sessions.append({'session':name,'available_csv_streams':sorted(channels),'thermal_reference_present':'therm_out' in channels,'has_two_strain_channels':{'rr_out','rr2_out'}.issubset(channels),'all_listed_streams_strictly_monotonic':all(r['nonincreasing_boundaries']==0 for r in channels.values()),'wall_clock_overlap_start':overlap_start,'wall_clock_overlap_end':overlap_end,'clock_relation_to_numeric_BioZ':'not independently established' if 'bioz' in channels else 'not applicable','synchronization_is_only_source_timestamp_evidence':True,'apnea_event_truth_available':False,'timebase_training_ready':False})
    report={'status':'ALL_ORIGINAL_CSV_PARSED_PARTIAL_ONLY' if not failures else 'PARTIAL_PARSE_ERRORS','license':'CC-BY-4.0','official_source':'https://data.mendeley.com/datasets/9h2y3z8x5r/1','published_archive_sha256_match':True,'zip_crc_all_members_pass':True,'original_csv_count':len(original),'parsed_csv_count':len(files),'sessions':sessions,'files':files,'failures':failures,'exact_file_duplicate_groups':[v for v in duplicate_hashes.values() if len(v)>1],'publisher_subject_count':4,'subject_count_not_multiplied_by_patch_or_position':True,'nonincreasing_time_files':sum(r['nonincreasing_boundaries']>0 for r in files),'bundled_pickle_loaded':False,'source_derived_figures_used_as_raw':False,'strict_training_nights_added':0,'full_training_dedup_completed':False}
    dump(out/'WOW_native_audit.json',report)
    print(json.dumps({k:report[k] for k in ['status','original_csv_count','parsed_csv_count','nonincreasing_time_files','exact_file_duplicate_groups','failures']},ensure_ascii=False));print('sessions',len(sessions),'thermal',sum(r['thermal_reference_present'] for r in sessions),'two strain',sum(r['has_two_strain_channels'] for r in sessions))

if __name__=='__main__':main()
