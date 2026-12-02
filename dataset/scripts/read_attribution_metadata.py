"""Read only public repository/DOI metadata, never credentials or waveform files."""
from pathlib import Path
import urllib.request,json
B=Path(__file__).resolve().parents[1];out=[]
urls=[('isleeps_combined','https://api.figshare.com/v2/articles/29253068/versions/2'),('APNIWAVE','https://zenodo.org/api/records/7703322'),('UCDDB','https://api.datacite.org/dois/10.13026/C26C7D')]
for dataset,url in urls:
 try:
  req=urllib.request.Request(url,headers={'User-Agent':'SleepResearchAttributionAudit/1.0','Accept':'application/json'})
  with urllib.request.urlopen(req,timeout=40) as response:obj=json.load(response);status=response.status
  if dataset=='isleeps_combined':fields={k:obj.get(k) for k in ['id','title','doi','authors','license','version','references','published_date','url_public_html']}
  elif dataset=='APNIWAVE':fields={k:obj.get('metadata',{}).get(k) for k in ['title','creators','license','doi','publication_date','related_identifiers']}
  else:fields={k:obj.get('data',{}).get('attributes',{}).get(k) for k in ['doi','creators','titles','publisher','publicationYear','rightsList','url']}
  out.append({'dataset_id':dataset,'url':url,'http_status':status,'metadata':fields})
 except Exception as e:out.append({'dataset_id':dataset,'url':url,'error':type(e).__name__+': '+str(e)})
(B/'catalog/source_attribution_api_evidence.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(out,ensure_ascii=True))
