"""Resume one public large file through finite verified HTTP ranges.
Workaround for a public endpoint whose unbounded transfer stalls.
"""
import hashlib,json,os,shutil,ssl,time,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
PLAN=ROOT/'catalog/core_respiration_insomnia.jsonl'
row=next(x for x in map(json.loads,PLAN.read_text(encoding='utf-8').splitlines()) if x['file_name']=='PressureFlow.rar')
path=ROOT/'raw/respiration_insomnia/PressureFlow.rar';part=path.with_name(path.name+'.part')
ctx=ssl.create_default_context()
try:
 import certifi
 ctx.load_verify_locations(certifi.where())
except ImportError:pass
total=row['size_bytes'];chunk=16*1024*1024
log=ROOT/'catalog/pressureflow_range_attempts.jsonl'
if not path.exists():
 while (part.stat().st_size if part.exists() else 0)<total:
  offset=part.stat().st_size if part.exists() else 0;end=min(total-1,offset+chunk-1)
  if shutil.disk_usage(ROOT).free-(end-offset+1)<12*1024**3:raise OSError('12GiB reserve reached')
  for attempt in range(5):
   try:
    req=urllib.request.Request(row['url'],headers={'User-Agent':'SleepResearchDatasetAcquisition/1.0','Range':f'bytes={offset}-{end}'})
    with urllib.request.urlopen(req,timeout=45,context=ctx) as response:
     assert response.status==206,'Range ignored'
     assert response.headers.get('Content-Range')==f'bytes {offset}-{end}/{total}','Invalid Content-Range'
     data=response.read(end-offset+1)
     assert len(data)==end-offset+1,'Short transfer'
    with part.open('ab') as f:f.write(data)
    entry={'offset':offset,'end':end,'bytes':len(data),'status':206}
    with log.open('a',encoding='utf-8') as f:f.write(json.dumps(entry)+'\n')
    print(json.dumps({'bytes_complete':end+1,'expected':total,'percent':round((end+1)/total*100,1)}),flush=True)
    break
   except Exception as e:
    with log.open('a',encoding='utf-8') as f:f.write(json.dumps({'offset':offset,'attempt':attempt,'error':str(e)})+'\n')
    if attempt==4:raise
    time.sleep(min(20,2**attempt))
 sha=hashlib.sha256();md5=hashlib.md5()
 with part.open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):sha.update(b);md5.update(b)
 assert sha.hexdigest()==row['sha256'],'Official SHA256 mismatch'
 os.replace(part,path)
 result={**row,'local_path':str(path),'download_complete':True,'status':'downloaded_ranges_official_sha256_checked','observed_bytes':total,'sha256':sha.hexdigest(),'md5':md5.hexdigest(),'checked_date':'2026-11-29','attempts_log':str(log)}
 with (ROOT/'catalog/download_receipts_core_respiration_insomnia.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(result,ensure_ascii=False)+'\n')
 print(json.dumps({'complete':True,'bytes':total,'sha256':sha.hexdigest()}),flush=True)
else:print('already complete')
