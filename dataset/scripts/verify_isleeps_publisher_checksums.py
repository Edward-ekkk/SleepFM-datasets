"""Compare every completed iSLEEPS download with publisher-provided MD5."""
import json,ssl,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def fetch(url):
    ctx=ssl.create_default_context()
    try:
        import certifi;ctx.load_verify_locations(certifi.where())
    except ImportError:pass
    req=urllib.request.Request(url,headers={'User-Agent':'SleepFM-dataset-verification/1.0'})
    with urllib.request.urlopen(req,context=ctx,timeout=90) as r:return json.load(r)
def main():
    figurl='https://api.figshare.com/v2/articles/29253068/versions/2'
    zenurl='https://zenodo.org/api/records/14873844'
    fig=fetch(figurl);zen=fetch(zenurl)
    bysource={}
    for f in fig['files']:
        bysource[('figshare',f['name'])]=f.get('computed_md5') or f.get('supplied_md5')
    for f in zen['files']:
        checksum=f.get('checksum','')
        if checksum.startswith('md5:'):bysource[('zenodo',f['key'])]=checksum[4:]
    receipts=[json.loads(s) for s in (ROOT/'catalog/download_receipts_core_isleeps_100_paired.jsonl').read_text(encoding='utf-8').splitlines()]
    receipts={r['file_name']:r for r in receipts if r['download_complete']}
    rows=[]
    for name,r in sorted(receipts.items()):
        source='zenodo' if 'zenodo.org' in r['url'] else 'figshare'
        expected=bysource.get((source,name))
        rows.append({'file_name':name,'source':source,'publisher_metadata_url':zenurl if source=='zenodo' else figurl,'publisher_md5':expected,'download_md5':r['md5'],'matches':bool(expected and expected.lower()==r['md5'].lower()),'sha256':r['sha256'],'bytes':r['observed_bytes']})
    out=ROOT/'qc/isleeps_publisher_checksums.json'
    result={'expected_files':201,'checked_files':len(rows),'all_publisher_md5_match':len(rows)==201 and all(r['matches'] for r in rows),'missing_publisher_checksums':sum(not r['publisher_md5'] for r in rows),'mismatches':[r['file_name'] for r in rows if r['publisher_md5'] and not r['matches']],'files':rows}
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k!='files'}))
if __name__=='__main__':main()
