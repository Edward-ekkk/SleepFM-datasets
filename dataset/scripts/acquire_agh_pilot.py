"""Fixed session pilot from the author public Dataverse release."""
import concurrent.futures as cf
import csv
import hashlib
import json
import shutil
import urllib.request
from stage_two_tier_payloads import REPO,dump,sha

OUT=REPO/'dataset/catalog/two_tier/round029'
CACHE=REPO/'private_cache/two_tier_round029/AGH'


def fetch(f):
    path=CACHE/f['filename'];url='https://agh.rodbuk.pl/api/access/datafile/'+str(f['id'])
    errors=[]
    for attempt in range(2):
        try:
            if path.exists():body=path.read_bytes()
            else:
                if shutil.disk_usage(REPO).free < 1024**3+8*f['filesize']:raise RuntimeError('Storage guard')
                with urllib.request.urlopen(url,timeout=30) as q:body=q.read(f['filesize']+1)
            assert len(body)==f['filesize']
            assert hashlib.md5(body).hexdigest()==f['checksum']['value']
            if not path.exists():path.write_bytes(body)
            return {'filename':f['filename'],'bytes':len(body),'source_url':url,
                    'official_md5':f['checksum']['value'],'md5_verified':True,
                    'sha256':sha(path),'cache_path':path.relative_to(REPO).as_posix()}
        except Exception as e:errors.append({'attempt':attempt+1,'type':type(e).__name__,'message':str(e)})
    return {'filename':f['filename'],'HOLD':errors}


def main():
    records=list(csv.DictReader((CACHE/'02_recordings.csv').open(encoding='utf-8-sig',newline='')))
    records.sort(key=lambda x:(int(x['participant_id'][1:]),x['modality']))
    assert len(records)==24
    selected=[records[0],records[(len(records)-1)//2],records[-1]]
    assert [(x['participant_id'],x['modality']) for x in selected]==[('S01','rgb'),('S06','tof'),('S12','tof')]
    primary=json.loads((OUT/'AGH_primary.json').read_text('utf8'))['data']['latestVersion']
    assert primary['license']['name']=='CC BY 4.0'
    files=[]
    for x in primary['files']:
        assert not x.get('restricted',False)
        f=x['dataFile'];n=f['filename']
        for s in selected:
            pid=s['participant_id'];mod=s['modality'];date=s['sensor_date']
            if n==f'RR_Belt_{pid}_{mod.title()}_{date}.csv' or (mod=='rgb' and n.startswith('RR_Rgb_') and n.endswith(f'_{pid}_{date}.csv')) or (mod=='tof' and n==f'RR_Tof_{pid}_{date}.csv'):
                files.append(f);break
    assert len(files)==8
    with cf.ThreadPoolExecutor(max_workers=2) as pool:result=list(pool.map(fetch,files))
    manifest={'selection_rule':'Numeric participant then modality: first/lower-middle/last of24sessions; RGB and ToF are distinct sessions, RGB algorithms share one recording',
              'selected_records':selected,'files':[x for x in result if 'HOLD' not in x],
              'holds':[x for x in result if 'HOLD' in x],'license':'CC-BY-4.0','strict_training_nights_added':0}
    dump(OUT/'AGH_pilot_manifest.json',manifest)
    print(json.dumps({'sessions':[(x['participant_id'],x['modality']) for x in selected],
                      'files':len(manifest['files']),'holds':manifest['holds'],
                      'bytes':sum(x['bytes'] for x in manifest['files'])}),flush=True)


if __name__=='__main__':main()
