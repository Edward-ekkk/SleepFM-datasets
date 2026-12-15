"""Check title and publication-identifier matches in DataCite. Does not test every repository."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import time
import requests

HERE=Path(__file__).resolve().parent
TERMS={
    'MAYO_EMBLETTA_OCST_129':'"10.5665/sleep.3672" OR "Effect of Recording Duration on the Diagnostic Accuracy of Out-of-Center Sleep Testing"',
    'SANTIAGO_APNEALINK_301':'"S0718-48162022000200163" OR "Comparación entre el análisis automático y manual de 301 poligrafías respiratorias"',
    'BRITANICO_APNEALINK_325':'"Estrategia de utilización domiciliaria de la poligrafía respiratoria"',
}
def lookup(item):
    k,term=item
    for attempt in range(3):
        try:
            r=requests.get('https://api.datacite.org/dois',params={'query':term,'resource-type-id':'dataset','page[size]':'30'},timeout=(10,30))
            r.raise_for_status()
            info=r.json()
            return dict(source=k,query=term,url=r.url,status=r.status_code,total=info['meta']['total'],
                items=[dict(doi=x['id'],title=x['attributes']['titles'][0]['title']) for x in info['data']])
        except (requests.RequestException,ValueError):
            if attempt==2: raise
            time.sleep(2+attempt)

if __name__=='__main__':
    with ThreadPoolExecutor(2) as pool:
        results=list(pool.map(lookup,TERMS.items()))
    print([(r['source'],r['total']) for r in results])
    (HERE/'datacite.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
