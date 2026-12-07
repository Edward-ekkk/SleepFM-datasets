"""Audit complete fixed CSV pilots, preserving missing data and nominal time."""
import collections,hashlib,json
import numpy as np
from bcg32_native_reader import read_bcg32_resp
from stage_two_tier_payloads import REPO,dump,sha


def main():
    out=REPO/'dataset/catalog/two_tier/round006';m=json.loads((out/'BCG_download_manifest.json').read_text('utf8'));rows=[];hashes=collections.defaultdict(list)
    for f in m['files']:
        if not f['member'].endswith('_resp.csv'):continue
        p=REPO/f['cache_path'];assert sha(p)==f['sha256'];r=read_bcg32_resp(p);v=r['resp_values'];h=hashlib.sha256(v.astype('<f8').tobytes()).hexdigest();hashes[h].append(f['member'])
        mask=~np.isfinite(v);idx=np.flatnonzero(np.diff(np.r_[False,mask,False]));missing=list(zip(idx[::2].tolist(),idx[1::2].tolist()))
        rows.append({'file':f['member'],'published_subject_and_date_from_filename':p.stem.split('_')[:2],'samples':len(v),'published_sampling_hz':r['published_sampling_hz'],'nominal_extent_seconds_N_over_fs':len(v)/r['published_sampling_hz'],'first_timestamp_unix_ms':r['source_first_timestamp_unix_ms'],'first_timestamp_UTC':r['first_timestamp_UTC'],'nonfinite_samples':int(mask.sum()),'zero_values':int(np.sum(v==0)),'finite_fraction':float(np.isfinite(v).mean()),'nonfinite_runs_half_open_sample_indices':missing,'per_sample_clock_measured':False,'source_values_imputed':False,'numeric_sha256':h,'apnea_event_windows':0,'timebase_training_ready':False})
    report={'status':'COMPLETE_MEMBER_PILOTS_READ_PARTIAL_ONLY','records':rows,'full_archive_MD5_verified':False,'full_selected_member_CRC_and_SHA_verified':True,'whole_array_duplicate_groups':[x for x in hashes.values() if len(x)>1],'full_training_dedup_completed':False,'new_raw_respiration_records':len(rows),'new_strict_training_nights':0,'metadata_and_author_scripts_not_executed':True}
    dump(out/'BCG_native_audit.json',report);print(json.dumps(report),flush=True)


if __name__=='__main__':main()
