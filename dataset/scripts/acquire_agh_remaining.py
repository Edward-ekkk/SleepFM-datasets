"""Expand small AGH release only after fixed three-session native pilot passed."""
import concurrent.futures as cf
import csv
import json
import shutil
from acquire_agh_pilot import OUT,CACHE,fetch
from stage_two_tier_payloads import REPO,dump


def main():
    pilot=json.loads((OUT/'AGH_pilot_native_audit.json').read_text('utf8'))
    assert pilot['status']=='COMPLETE_FIXED3_PARTIAL_NATIVE_AUDIT' and pilot['audited_sessions']==3
    assert all(f['complete_csv_independent_decode_equal'] for f in pilot['files'])
    primary=json.loads((OUT/'AGH_primary.json').read_text('utf8'))['data']['latestVersion']
    assert primary['license']['name']=='CC BY 4.0'
    files=[f['dataFile'] for f in primary['files'] if f['dataFile']['filename'].startswith('RR_')]
    assert len(files)==72
    required=sum(f['filesize'] for f in files if not (CACHE/f['filename']).exists())
    assert shutil.disk_usage(REPO).free>=1024**3+3*required
    records=list(csv.DictReader((CACHE/'02_recordings.csv').open(encoding='utf-8-sig',newline='')))
    records.sort(key=lambda x:(int(x['participant_id'][1:]),x['modality']))
    with cf.ThreadPoolExecutor(max_workers=2) as pool:result=list(pool.map(fetch,files))
    manifest={'selection_rule':'All24source sessions after successful fixed first/lower-middle/last partial-native pilot; RGB algorithm variants are not separate records',
              'selected_records':records,'files':[x for x in result if 'HOLD' not in x],
              'holds':[x for x in result if 'HOLD' in x],'license':'CC-BY-4.0',
              'strict_training_nights_added':0,'pilot_scope_not_model_admission':True}
    dump(OUT/'AGH_full_manifest.json',manifest)
    print(json.dumps({'sessions':len(records),'files':len(manifest['files']),
                      'holds':manifest['holds'],'bytes':sum(x['bytes'] for x in manifest['files'])}),flush=True)


if __name__=='__main__':main()
