"""Separate measured belt waveforms from sparse device rate values and depth partners."""
import collections,hashlib,json
import numpy as np
from stage_two_tier_payloads import REPO,dump,sha
from sar20_belt_reader import read_sar20_belt


def main():
    out=REPO/'dataset/catalog/two_tier/round017';m=json.loads((out/'SAR20_download_manifest.json').read_text('utf8'));rows=[];groups=collections.defaultdict(list)
    for f in m['files']:
        if not f['member'].endswith('.csv'):continue
        p=REPO/f['cache_path'];assert sha(p)==f['sha256'];r=read_sar20_belt(p);t=r['time_seconds'];v=r['force_newtons'];rate=r['device_respiratory_rate_bpm'];dt=np.diff(t)
        h=hashlib.sha256(t.astype('<f8').tobytes()+v.astype('<f8').tobytes()).hexdigest();groups[h].append(p.stem)
        rows.append({'record':p.stem,'folder_subject':p.name.split('_')[0],'samples':len(t),'duration_first_last_seconds':float(t[-1]-t[0]),
                     'selected_nonempty_export_group':r['selected_nonempty_group'],'empty_export_groups_preserved_in_source':r['empty_group_ids'],
                     'sampling_hz_from_native_median_step':float(1/np.median(dt)),
                     'median_step_seconds':float(np.median(dt)),'nonincreasing_steps':int(np.sum(dt<=0)),
                     'nonfinite_time_samples':int(np.sum(~np.isfinite(t))),'finite_force_fraction':float(np.isfinite(v).mean()),
                     'clock_steps_not_50ms':int(np.sum(~np.isclose(dt,0.05,atol=1e-8))),
                     'force_min':float(np.nanmin(v)),'force_max':float(np.nanmax(v)),
                     'device_rate_stored_values':int(np.isfinite(rate).sum()),'device_rate_blank_samples':int(np.isnan(rate).sum()),
                     'time_and_force_sha256':h,'manual_apnea_labels':False,'paired_depth_original_downloaded':False})
    a={'status':'MEASURED_BELT_REFERENCES_AUDITED_PARTIAL_ONLY','original_belt_recordings':len(rows),
       'subject_ids_in_acquired_belt_subset':len(set(r['folder_subject'] for r in rows)),
       'records':rows,'exact_time_and_force_duplicate_groups':[g for g in groups.values() if len(g)>1],
       'full_parent_zip_checksum_verified':False,'full_training_dedup_completed':False,
       'raw_redistribution_permission_established':False,'strict_training_nights_added':0,'new_TimeBase_evaluations':0}
    dump(out/'SAR20_native_audit.json',a);print(json.dumps(a,ensure_ascii=False))


if __name__=='__main__':main()
