"""Probe new primary sources and download small fixed processed-data pilots only."""
import argparse,hashlib,json,urllib.request,urllib.error
from stage_two_tier_payloads import REPO,dump,sha

OUT=REPO/'dataset/catalog/two_tier/round008'


def dryad():
    source=json.loads((OUT/'DRYAD_THERMISTOR_primary.json').read_text('utf8'));assert 'CC0-1.0' in source['license']
    m=json.loads((OUT/'DRYAD_THERMISTOR_files.json').read_text('utf8'));selected=['README.md','code_dryad.zip','Dataset_1.mat','Dataset_7.mat','Dataset_12.mat'];report={'source_version':346505,'selection_fixed_before_mat_contents':selected,'files':[],'errors':[],'transport':'official_public_page_file_stream_links; API download route requires API authorization'}
    previous=OUT/'DRYAD_download_manifest.json'
    if previous.exists() and not (OUT/'DRYAD_API_DOWNLOAD_ROUTE_ISSUE.json').exists():dump(OUT/'DRYAD_API_DOWNLOAD_ROUTE_ISSUE.json',json.loads(previous.read_text('utf8')))
    for name in selected:
        f=next(f for f in m['_embedded']['stash:files'] if f['path']==name);p=REPO/'private_cache/two_tier_round008/DRYAD_THERMISTOR'/name;p.parent.mkdir(parents=True,exist_ok=True);url='https://datadryad.org/downloads/file_stream/'+f['_links']['self']['href'].split('/')[-1]
        try:
            if not p.exists():
                with urllib.request.urlopen(url,timeout=45) as r:b=r.read(f['size']+1)
                assert len(b)==f['size'] and hashlib.sha256(b).hexdigest()==f['digest'];p.write_bytes(b)
            assert p.stat().st_size==f['size'] and sha(p)==f['digest']
            report['files'].append({'filename':name,'bytes':f['size'],'sha256':sha(p),'publisher_sha256_verified':True,'url':url,'cache_path':p.relative_to(REPO).as_posix()})
        except urllib.error.HTTPError as e:
            report['errors'].append({'file':name,'error':str(e)})
            if e.code in (401,403):dump(OUT/'DRYAD_download_manifest.json',report);print(str(e),flush=True);break
        except Exception as e:report['errors'].append({'file':name,'error':str(e)})
        dump(OUT/'DRYAD_download_manifest.json',report);print(json.dumps({'files':len(report['files']),'errors':report['errors'][-1:]}),flush=True)


def mendeley():
    url='https://data.mendeley.com/public-api/datasets/xzjbv2h943/versions/1'
    try:
        with urllib.request.urlopen(url,timeout=35) as r:a=json.load(r)
        dump(OUT/'MENDELEY_THERMISTOR7_primary.json',a);print(json.dumps({'keys':list(a),'data':str(a)[:3500]},ensure_ascii=True))
    except Exception as e:dump(OUT/'MENDELEY_THERMISTOR7_access_issue.json',{'url':url,'error':str(e)});print(str(e))


def gdansk():
    m=json.loads((OUT/'GDANSK_primary.json').read_text('utf8'));assert m['license']=='https://creativecommons.org/licenses/zero/1.0' and m['isAccessibleForFree']
    d=m['distribution'];p=REPO/'private_cache/two_tier_round008/GDANSK/Breath_dataset_and_apps.zip';p.parent.mkdir(parents=True,exist_ok=True)
    if not p.exists():
        with urllib.request.urlopen(d['contentUrl'],timeout=60) as r:b=r.read(d['contentSize']+1)
        assert len(b)==d['contentSize']
        assert hashlib.md5(hashlib.md5(b).digest()).hexdigest()+'-1'=='5fefdc1c1d35a0fcdd88b4d227241d25-1'
        p.write_bytes(b)
    b=p.read_bytes();assert len(b)==d['contentSize'] and hashlib.md5(hashlib.md5(b).digest()).hexdigest()+'-1'=='5fefdc1c1d35a0fcdd88b4d227241d25-1'
    report={'files':[{'filename':p.name,'url':d['contentUrl'],'bytes':p.stat().st_size,'sha256':sha(p),'publisher_multipart_etag':'5fefdc1c1d35a0fcdd88b4d227241d25-1','publisher_multipart_etag_algorithm':'MD5 of concatenated binary MD5 part digests with 512 MB parts, then part count','publisher_etag_verified':True,'cache_path':p.relative_to(REPO).as_posix()}]}
    dump(OUT/'GDANSK_download_manifest.json',report);print(json.dumps(report),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',choices=['dryad','mendeley','gdansk']);a=p.parse_args();globals()[a.source]()
