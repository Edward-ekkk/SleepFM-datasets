"""Search public data deposits for signals, respiratory events and real instrumentation issues."""
from pathlib import Path
from hashlib import sha256
import time, re, json, requests, argparse
from screen import norm,HERE,VARIANTS

SEARCHES={
    'paired_airflow':'("thermistor" OR "thermocouple" OR "thermal airflow" OR "oronasal flow" OR "nasal cannula" OR "nasal pressure") AND (sleep OR nocturnal OR apnea OR apnoea OR hypopnea OR hypopnoea OR polysomnography)',
    'sensor_noise':'("sensor failure" OR "dislodgement" OR "sensor dropout" OR "signal dropout" OR "signal loss" OR "signal quality" OR "missing signals" OR "flatline" OR "clipped" OR "clipping") AND ("sleep apnea" OR "sleep apnoea" OR "sleep disordered breathing" OR "respiratory events" OR polysomnography OR polysomnographic)',
    'annotations':'("respiratory annotations" OR "respiratory events" OR "apnea events" OR "apnoea events" OR "hypopneas" OR "hypopnoeas" OR "apnea annotation" OR "respiratory scoring") AND ("respiratory effort" OR "thoracic" OR "abdominal" OR "flow signal" OR "airflow" OR "air flow" OR "oronasal" OR "PSG signals" OR "raw PSG" OR "PSG recordings")',
    'non_english':'("poligrafía respiratoria" OR "polygraphie ventilatoire" OR "poligrafia respiratória" OR "poligrafia respiratoria" OR "多导睡眠监测" OR "poligrafia cardiorrespiratoria" OR "Apnoen" OR "Sauerstoffsättigung") AND (apnea OR apnoea OR sueño OR sommeil OR sono OR schlaf OR "呼吸暂停")',
    'sibel_trial':'"10.1183/09031936.01.00072401" OR "Influence of setting on unattended respiratory monitoring"'
}
EXCLUDED=' AND NOT ("MESA" OR "MrOS" OR "SHHS" OR "Sleep Heart Health Study" OR "Multi-Ethnic Study of Atherosclerosis" OR "Osteoporotic Fractures in Men")'

def run(work):
    work.mkdir(exist_ok=True,parents=True)
    proof=[]
    allrows={}
    with requests.Session() as s:
        for tag,query in SEARCHES.items():
            page=1
            while True:
                params={'query':'('+query+')'+EXCLUDED,'resource-type-id':'dataset','page[size]':100,'page[number]':page,'fields[dois]':'titles,descriptions,url,relatedIdentifiers,subjects,rightsList'}
                f=work/(tag+'_%d.json'%page)
                if not f.exists():
                    for i in range(2):
                        try:
                            result=s.get('https://api.datacite.org/dois',params=params,timeout=(12,40))
                            result.raise_for_status()
                            obj=result.json()
                            f.write_bytes(result.content)
                            break
                        except (ValueError,requests.RequestException):
                            if i==0:time.sleep(3)
                    time.sleep(.7)
                if not f.exists():
                    proof.append(dict(search=tag,page=page,params=params,complete=False))
                    break
                obj=json.loads(f.read_bytes())
                print(tag,page,obj['meta']['total'],flush=True)
                ids=[]
                for row in obj['data']:
                    key=row['id'].lower()
                    ids.append(key)
                    a=row['attributes']
                    title=norm(' '.join(x.get('title')or '' for x in a.get('titles',[])))
                    field=norm(' '.join(x.get('description')or '' for x in a.get('descriptions',[]))+' '+title)
                    allrows[key]=dict(doi=key,terms=[k for k,p in VARIANTS.items()if re.search(p,field,re.I)],
                                      description_title_sha256=sha256(field.encode()).hexdigest())
                proof.append(dict(search=tag,page=page,params=params,reported=obj['meta']['total'],returned=ids))
                if not obj.get('links',{}).get('next') or page>=10:break
                page+=1
    report=dict(provider='https://api.datacite.org/dois',queries=proof,hits=len(allrows),matches=list(allrows.values()))
    print(len(allrows))
    (HERE/'new_search.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('work',type=Path)
    run(cli.parse_args().work)
