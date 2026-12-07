"""Reuse and re-audit the already held, licensed original 43-segment MAT release."""
import collections,hashlib,json
import numpy as np
from scipy.io import loadmat
from sleep_ppg43_native_reader import parse_sleep43_record
from stage_two_tier_payloads import REPO,dump,sha

def main():
    p=REPO/'private_cache/two_tier_round005/SLEEP_PPG43/sleepData.mat';out=REPO/'dataset/catalog/two_tier/round005';provenance=json.loads((out/'SLEEP43_original_acquisition_provenance.json').read_text('utf8'))
    assert sha(p)==provenance['original_sha256'];assert hashlib.md5(p.read_bytes()).hexdigest()=='22a2ec7e65ab99c0b2794c8627af28f9'
    records=[];hashes=collections.defaultdict(list)
    for raw in loadmat(p,simplify_cells=True)['sleepData']:
        r=parse_sleep43_record(raw);h=hashlib.sha256();channels=[]
        for name,signal in r['signals'].items():
            b=signal.astype('<f8').tobytes();h.update(b);channels.append({'label':name,'samples':len(signal),'sampling_hz':r['sampling_hz'][name],'duration_seconds':len(signal)/r['sampling_hz'][name],'finite_fraction':float(np.isfinite(signal).mean()),'numeric_sha256':hashlib.sha256(b).hexdigest()})
        hashes[h.hexdigest()].append(r['record_name'])
        records.append({'record':r['record_name'],'channels':channels,'airflow_sensor':r['airflow_sensor_as_published'],'ppg_SQI_values':np.unique(r['ppg_source_SQI']).tolist(),'airflow_mixed_artifact_values':np.unique(r['airflow_mixed_artifact_mask']).tolist(),'airflow_mixed_artifact_fraction':float(np.mean(r['airflow_mixed_artifact_mask']!=0)),'source_rr_finite_fraction':float(np.isfinite(r['source_respiration_rate_series']).mean()),'source_winRR_count':len(r['source_window_respiration_rates']),'source_winRR_axis_unverified':True,'apnea_event_windows':0,'timebase_training_ready':False})
    report={'status':'ALL_43_RELEASED_SEGMENTS_PARSED_PARTIAL_ONLY','records':records,'original_file_SHA256':sha(p),'original_MD5_matches_previous_and_current_release':True,'whole_signal_pair_duplicate_groups':[v for v in hashes.values() if len(v)>1],'full_training_dedup_completed':False,'model_inference_performed':False,'new_acquisition_records':0,'existing_original_records_recovered':len(records),'strict_training_nights_added':0,'adult_training_records':0,'artifact_semantics_source':'https://www.frontiersin.org/journals/physiology/articles/10.3389/fphys.2018.00948/full','artifact_semantics':'Paper includes apnea/hypopnea among airflow artifacts; no event type separation. Cannot use the mask as clean acquisition-failure truth or a reconstructed apnea target.','released_array_time_vs_paper':'Released fs/length is retained; do not silently trim to approximate paper duration.'}
    dump(out/'SLEEP43_native_audit.json',report)
    print(json.dumps({'records':len(records),'durations':sorted({c['duration_seconds'] for r in records for c in r['channels']}),'artifact_mask_records':sum(r['airflow_mixed_artifact_fraction']>0 for r in records),'duplicates':report['whole_signal_pair_duplicate_groups']}),flush=True)

if __name__=='__main__':main()
