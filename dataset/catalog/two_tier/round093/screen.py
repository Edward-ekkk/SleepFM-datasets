"""Revisit DataCite leads from the previous catalog. Match DOI identities exactly."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import argparse
import html
import json
import re
import time
import requests

HERE=Path(__file__).resolve().parent
VARIANTS={
    'sleep':r'sleep|somno|overnight|nocturnal|dormir|sommeil|sono noturno|睡眠',
    'psg':r'\bpsg\b|poly[s -]?somno|polygraphi[ce]|polissonogra|polisomnogra|多导睡眠',
    'events':r'apn[oée]?e?a|hypopn[oée]?e?a|\bosa(?:s|hs)?\b|respiratory (?:events?|disturbances?)|sleep.disordered breath|呼吸暂停|低通气',
    'flow':r'air ?flow|nasal (?:pressure|flow|cannula)|oronasal|thermist|thermocouple|pneumotach|air ?flux|fluxo nasal|气流|鼻压',
    'oxygen':r'sp[o0]2|sp[o0]₂|oxygen (?:de)?saturation|oximet|sa[o0]2|血氧',
    'effort':r'\brip\b|thorac|abdom|chest (?:movement|band|belt|wall)|effort (?:belt|signal)|respiratory (?:effort|band|belt|inductance)|胸带|腹带',
    'fault':r'missing (?:signal|data)|artifact|artefact|sensor (?:fail|loss|disconnect)|signal (?:loss|quality)|clipping|dropout|flatline|伪迹|掉线',
    'timing':r'annotat|label|scor(?:er|ing|ed)|manual|timestamp|onset|offset|评分|标注',
    'resp':r'breathing|breaths?|respira|ventilat|respiratory|respiration|respiración|呼吸'
}

def norm(text):
    return ' '.join(html.unescape(re.sub('<[^>]*>',' ',text)).split())

def run(work):
    work.mkdir(exist_ok=True,parents=True)
    records=json.loads((HERE/'queue.json').read_bytes())
    assert len({v['doi'] for v in records})==len(records)
    with requests.Session() as api:
        for start in range(0,len(records),25):
            group=records[start:start+25]
            fname=work/('dois_%04d.json'%start)
            if fname.exists():continue
            requested={r['doi'] for r in group}
            query=' OR '.join('doi:"'+r['doi']+'"' for r in group)
            for attempt in range(2):
                try:
                    r=api.get('https://api.datacite.org/dois',params={'query':query,'page[size]':'50','fields[dois]':'doi,titles,descriptions,subjects,url,relatedIdentifiers,rightsList,types,updated'},timeout=(10,45))
                    r.raise_for_status()
                    obj=r.json()
                    found={a['id'].lower():a['attributes'] for a in obj['data']}
                    if not found.keys()<=requested: raise ValueError('imprecise query')
                    if start==0 and not found: raise ValueError('no seed matches')
                    fname.write_text(json.dumps(found,ensure_ascii=False),encoding='utf8')
                    print(start,len(found),flush=True)
                    break
                except (requests.RequestException,ValueError) as error:
                    if attempt==1:
                        print(start,type(error).__name__,str(error)[:50],flush=True)
                        if start==0:raise
                    else:time.sleep(3)
            time.sleep(.4)
    recs={}
    for file in sorted(work.glob('dois_*.json')):
        recs.update(json.loads(file.read_bytes()))
    out=[]
    for r in records:
        attr=recs.get(r['doi'])
        if not attr:
            out.append(dict(folder_id=r['folder_id'],doi=r['doi'],matched=False))
            continue
        descriptions=norm(' '.join(x.get('description','') or '' for x in attr.get('descriptions',[])))
        text=norm(' '.join(x.get('title','') or '' for x in attr.get('titles',[]))+' '+descriptions+' '+
                  ' '.join(x.get('subject','') or '' for x in attr.get('subjects',[])))
        keys=[k for k,v in VARIANTS.items() if re.search(v,text,re.I)]
        out.append(dict(folder_id=r['folder_id'],doi=r['doi'],matched=True,description_chars=len(descriptions),
                        text_sha256=sha256(text.encode()).hexdigest(),terms=keys))
    result=dict(checked=len(out),matched=len(recs),descriptions=sum(bool(r.get('description_chars')) for r in out),
                terms=Counter(k for r in out for k in r.get('terms',[])),results=out)
    print({k:v for k,v in result.items() if k!='results'})
    (HERE/'metadata_screen.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('work',type=Path)
    run(parser.parse_args().work)
