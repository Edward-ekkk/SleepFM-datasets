"""Verify all published Cardiorespiratory MAT members and task-coordinate limits."""
import collections,hashlib,json,zipfile
import numpy as np
from cardiorespiratory_native_reader import read_cardio_mat,workbook_rows
from stage_two_tier_payloads import REPO,dump,sha

def main():
    archive=REPO/'private_cache/two_tier_round002/CARDIORESPIRATORY_DB_V3/Cardiorespiratory DB.zip'
    out=REPO/'dataset/catalog/two_tier/round002';receipt=json.loads((out/'CARDIO_download.json').read_text('utf8'))
    assert sha(archive)==receipt['sha256'] and archive.stat().st_size==receipt['bytes']
    files=[];subjects=collections.defaultdict(dict);hashes=collections.defaultdict(list)
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        members=[n for n in z.namelist() if n.endswith('.mat')]
        metadata=workbook_rows(z.read('DBInfo.xlsx'))
        for name in members:
            r=read_cardio_mat(archive,name);v=r['values'];h=hashlib.sha256(z.read(name)).hexdigest();hashes[h].append(name)
            row={'member':name,'subject':r['subject'],'variable':r['variable'],'shape':list(v.shape),'dtype':str(v.dtype),'sha256':h,'numeric_sha256':hashlib.sha256(v.astype('<f8').tobytes()).hexdigest(),'sampling_hz':r['sampling_hz'],'record_span_seconds':len(v)/r['sampling_hz'],'finite_fraction_by_column':np.isfinite(v).mean(axis=0).tolist(),'minimum_by_column':np.nanmin(v,axis=0).tolist(),'maximum_by_column':np.nanmax(v,axis=0).tolist()}
            files.append(row);subjects[r['subject']][r['variable']]=row
    records=[]
    for sid,streams in sorted(subjects.items()):
        meta=[r for r in metadata if r.get('SUB')==str(sid)];assert len(meta)==1
        pairs=[]
        for condition in ['BH','DB']:
            for i in range(1,6):
                start=float(meta[0][f'{condition}on_{i}']);end=float(meta[0][f'{condition}end_{i}'])
                n=min(r['shape'][0] for r in streams.values())
                pairs.append({'condition':condition,'index':i,'raw_start':start,'raw_end':end,
                              'paper_seconds_interpretation_in_bounds':0<=start<end<=n/250,
                              'unconfirmed_sample_index_interpretation_in_bounds':0<=start<end<=n,
                              'unconfirmed_duration_if_samples_seconds':(end-start)/250})
        records.append({'subject':sid,'available_streams':sorted(streams),'stream_lengths_agree':len({r['shape'][0] for r in streams.values()})==1,'span_seconds_by_stream':{k:r['record_span_seconds'] for k,r in streams.items()},'task_coordinates_raw_and_diagnostics':pairs,'task_conversion_status':'HOLD_UNITS_AND_INDEX_ORIGIN','sleep_event_supervision_windows':0,'timebase_training_ready':False})
    report={'status':'ALL_MAT_PARSED_PARTIAL_ONLY_TASK_COORDINATES_HOLD','original_zip_sha256_matches_author':True,'all_zip_crc_pass':True,'mat_file_count':len(files),'subject_count_in_archive':len(records),'subjects_with_respiration':[r['subject'] for r in records if 'RESP' in r['available_streams']],'subjects_without_respiration':[r['subject'] for r in records if 'RESP' not in r['available_streams']],
            'files':files,'records':records,'exact_file_duplicate_groups':[v for v in hashes.values() if len(v)>1],
            'sampling_and_author_sync_source':'https://doi.org/10.1016/j.dib.2024.110406','sampling_evidence':'Paper section 4: 250 Hz released ECG and respiration; clinical original 1000 Hz resampled. Correlation-based synchronization by authors.',
            'task_time_conflict':'Paper section 3 says seconds; all workbook coordinates are retained unconverted. Diagnostic sample interpretation is not a correction.',
            'strict_training_nights_added':0,'full_training_dedup_completed':False,'sleep_apnea_truth_available':False}
    dump(out/'CARDIO_native_audit.json',report)
    print(json.dumps({k:report[k] for k in ['status','mat_file_count','subject_count_in_archive','subjects_without_respiration','exact_file_duplicate_groups']}),flush=True)
    print(json.dumps({'task_intervals':sum(len(r['task_coordinates_raw_and_diagnostics']) for r in records),'paper_seconds_in_bounds':sum(p['paper_seconds_interpretation_in_bounds'] for r in records for p in r['task_coordinates_raw_and_diagnostics']),'sample_hypothesis_in_bounds':sum(p['unconfirmed_sample_index_interpretation_in_bounds'] for r in records for p in r['task_coordinates_raw_and_diagnostics'])}),flush=True)

if __name__=='__main__':main()
