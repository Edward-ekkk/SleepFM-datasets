"""Compare native same-night start times without pretending independent clocks are calibrated."""
import collections,hashlib,json
import numpy as np
from bcg32_native_reader import read_bcg32_signal
from stage_two_tier_payloads import REPO,dump,sha


def main():
    out=REPO/'dataset/catalog/two_tier/round007';m=json.loads((out/'BCG_pairs_download_manifest.json').read_text('utf8'));prior=json.loads((out.parent/'round006/BCG_download_manifest.json').read_text('utf8'));lookup={r['member']:r for r in prior['files']};assert len(m['files'])==3 and not m['errors'];rows=[];hashes=collections.defaultdict(list)
    for f in m['files']:
        path=REPO/f['cache_path'];assert sha(path)==f['sha256'];b=read_bcg32_signal(path,'BCG');p=read_bcg32_signal(REPO/lookup[f['paired_respiration_member']]['cache_path'],'resp');v=b['values'];h=hashlib.sha256(v.astype('<f8').tobytes()).hexdigest();hashes[h].append(f['member'])
        offset=(p['source_first_timestamp_unix_ms']-b['source_first_timestamp_unix_ms'])/1000
        db=len(v)/b['published_sampling_hz'];dp=len(p['values'])/p['published_sampling_hz'];overlap=max(0,min(db,offset+dp)-max(0,offset))
        rows.append({'BCG_file':f['member'],'respiration_file':f['paired_respiration_member'],'BCG_samples':len(v),'BCG_fs':b['published_sampling_hz'],'respiration_fs':p['published_sampling_hz'],'BCG_first_unix_ms':b['source_first_timestamp_unix_ms'],'respiration_first_unix_ms':p['source_first_timestamp_unix_ms'],'respiration_start_minus_BCG_start_seconds':offset,'BCG_nominal_duration_seconds':db,'respiration_nominal_duration_seconds':dp,'nominal_overlap_seconds_from_published_start_times':overlap,'BCG_finite_fraction':float(np.isfinite(v).mean()),'BCG_zero_values':int(np.sum(v==0)),'numeric_sha256':h,'same_length_or_same_start_assumed':False,'independent_device_clock_drift_verified':False,'interpolation_or_auto_shift_applied':False,'new_recording_nights':0,'apnea_event_windows':0})
    report={'status':'THREE_EXISTING_NIGHTS_BCG_PAIRING_AUDITED','records':rows,'whole_BCG_array_duplicate_groups':[v for v in hashes.values() if len(v)>1],'new_recording_nights':0,'new_modalities_for_existing_records':3,'new_strict_training_nights':0,'full_training_dedup_completed':False,'common_clock_inference_not_independent_synchronization_validation':True};dump(out/'BCG_pair_native_audit.json',report);print(json.dumps(report),flush=True)


if __name__=='__main__':main()
