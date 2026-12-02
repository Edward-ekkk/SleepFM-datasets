"""Final publication checks for the frozen numeric pediatric extension packages."""
import json
import numpy as np
from qc_small_pediatric import BASE,hashes,dump
import load_neonatal_robin as robin
import load_pediatric_psg9_native as pediatric

def main():
 checks=[]
 for name,count,module in [('neonatal_robin_author_native',19,robin),('pediatric_psg9_native',9,pediatric)]:
  rows=[json.loads(l) for l in (BASE/'catalog'/f'prepared_{name}.jsonl').read_text(encoding='utf-8').splitlines()];assert len(rows)==count
  for r in rows:
   path=BASE/r['derived_relative_path'];integrity=hashes(path);assert integrity['sha256']==r['sha256'] and integrity['bytes']==r['bytes']
   with np.load(path,allow_pickle=False) as z:
    assert not any(t in k.lower() for k in z.files for t in ['name','birth','calendar','date','patient','physician'])
    assert all(z[k].dtype.kind in 'biuf' for k in z.files)
   if module is pediatric:
    channels=r['channels'];si=next(i for i,c in enumerate(channels) if c['name']=='SAO2')
    for a in [0,r['duration_seconds']/2,r['duration_seconds']-1]:
     y,t=module.load_channel(path,si,a,a+0.2);assert np.isfinite(y).all() and np.all((t>=a)&(t<a+0.2))
    ev=module.load_annotations(path);st=module.load_stages(path)
    assert np.all(ev['annotation_onset_seconds']>=0) and np.all(ev['annotation_onset_seconds']+ev['annotation_duration_seconds']<=r['duration_seconds'])
    assert np.all(st['stage_onset_seconds']+st['stage_duration_seconds']<=r['duration_seconds'])
    if r['record_id']=='pediatric146':
     all_ev=module.load_annotations(path,include_unavailable=True);assert len(all_ev['annotation_onset_seconds'])-len(ev['annotation_onset_seconds'])==174
    bad=[i for i,c in enumerate(channels) if not c['physical_calibration_valid']]
    for i in bad:
     try:module.load_channel(path,i,0,0.1)
     except ValueError:pass
     else:raise AssertionError('Invalid source calibration silently accepted')
   else:
    y,t=module.load_channel(path,1,5,6);assert len(y)==200 and np.all((t>=5)&(t<6))
    labels=module.load_labels(path);assert labels['four_channel_valid_mask_1hz'].sum()==r['four_channel_valid_seconds_after_spo2_screen']
   checks.append({'record_id':r['record_id'],'relative_path':r['derived_relative_path'],'sha256':integrity['sha256'],'bytes':integrity['bytes'],'all_numeric':True,'loader_pass':True})
 for dataset in ['neonatal_robin','pediatric_psg9']:
  x=json.loads((BASE/'qc'/f'{dataset}_archive_integrity.json').read_text());assert x['publisher_md5_matches'] and x['all_member_crc_verified'] and x['safe_paths']
 attr=json.loads((BASE/'catalog/source_attributions_extensions.json').read_text(encoding='utf-8'))['datasets'];assert {x['dataset_id'] for x in attr}=={'neonatal_robin','pediatric_psg9'}
 assert all(x['creators'] and x['license_spdx_or_id']=='CC-BY-4.0' and x['version_doi'] for x in attr)
 report={'status':'frozen_verified','record_packages':len(checks),'package_bytes':sum(c['bytes'] for c in checks),'checks':checks,'publisher_md5_and_all_archive_crcs_verified':True,'all_npz_numeric_identity_free':True,'all_package_sha256_match_manifest':True,'loader_checks_pass':True,'attribution_records':2,'precise_joint_HOLD_records':9,'adult_joint_ready_from_extensions':0,'scope':'19 neonatal respiratory packages using explicit author clock and9 pediatric native stage/relative event packages with precise joint alignment held'}
 dump(BASE/'qc/pediatric_extension_final_validation.json',report);print(json.dumps({k:v for k,v in report.items() if k!='checks'}),flush=True)

if __name__=='__main__':main()
