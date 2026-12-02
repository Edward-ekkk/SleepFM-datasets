import collections
import hashlib
import json
from pathlib import Path
import re
import shutil
import zipfile
import xml.etree.ElementTree as ET
from download_public import safe_relative
from signal_qc import edf_qc_with_fallback

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'raw'/'RICHSLEEP'
NS={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}

def xlsx_stages(path):
    with zipfile.ZipFile(path) as z:
        strings=[]
        if 'xl/sharedStrings.xml' in z.namelist():
            strings=[''.join(e.itertext()) for e in ET.fromstring(z.read('xl/sharedStrings.xml')).findall('m:si',NS)]
        rows=[]
        for row in ET.fromstring(z.read('xl/worksheets/sheet1.xml')).findall('.//m:sheetData/m:row',NS):
            cells={}
            for c in row.findall('m:c',NS):
                v=c.findtext('m:v',default='',namespaces=NS)
                if c.get('t')=='s':v=strings[int(v)]
                if c.get('t')=='inlineStr':v=''.join(c.itertext())
                cells[re.sub(r'\d','',c.get('r'))]=v
            # Read values, never evaluate spreadsheet formulas.
            value=cells.get('C','')
            if value.startswith('Sleep stage '):rows.append(value.replace('Sleep stage ','').strip())
            elif cells.get('A','').strip()=='Sleep stage' and cells.get('B','')!='':rows.append(cells['B'].strip())
            elif set(cells)=={'A'} and cells['A']!='':rows.append(cells['A'].strip())
        return rows

def main():
    unpacked=DATA/'unpacked';unpacked.mkdir(exist_ok=True)
    with zipfile.ZipFile(DATA/'RichSleep.zip') as z:
        for member in z.infolist():
            if member.is_dir():continue
            target=unpacked/safe_relative(member.filename)
            assert target.resolve().is_relative_to(unpacked.resolve())
            if not target.exists():
                target.parent.mkdir(parents=True,exist_ok=True)
                with z.open(member) as source,target.open('wb') as dest:shutil.copyfileobj(source,dest,1024*1024)
            assert target.stat().st_size==member.file_size
    out=ROOT/'catalog'/'records_RICHSLEEP.jsonl';qcdir=ROOT/'qc';qcdir.mkdir(exist_ok=True)
    result=[]
    for edf in sorted(unpacked.rglob('*.edf')):
        rid=edf.stem;cache=qcdir/('RICHSLEEP_'+rid+'.json')
        if cache.exists() and json.loads(cache.read_text(encoding='utf-8')).get('qc_schema')==2:r=json.loads(cache.read_text(encoding='utf-8'))
        else:
            r={'qc_schema':2,'dataset_id':'RICHSLEEP','record_id':rid,'subject_id':'RICHSLEEP:'+rid,'path':str(edf.relative_to(ROOT)),'source_url':'https://data.mendeley.com/datasets/35dp3db8yj/1'}
            try:r.update(edf_qc_with_fallback(edf))
            except Exception as exc:r.update(full_signal_payload_decoded=False,decode_error=str(exc))
            annotation=edf.with_name(rid+'-ann.xlsx');stages=xlsx_stages(annotation)
            r.update(label_path=str(annotation.relative_to(ROOT)),label_count=len(stages),label_codes=dict(collections.Counter(stages)),
                     label_kind='sleep_stages_only',event_labels_present=False)
            r['label_encoding']='text_W_1_2_3_R' if any(v in ['W','R'] for v in stages) else 'numeric_0_1_2_3_4_mapping_unconfirmed'
            r['invalid_label_codes']=sorted(set(stages)-{'W','0','1','2','3','4','R'})
            r['labelled_seconds_assuming_30_second_epochs']=len(stages)*30
            if r.get('full_signal_payload_decoded'):
                r['label_duration_difference_seconds']=r['file_duration_seconds']-len(stages)*30
                r['label_alignment_status']='duration_consistent_30s_epochs' if abs(r['label_duration_difference_seconds'])<1e-6 else 'duration_mismatch_requires_review'
                channels={c['name']:c for c in r['channels']}
                r['four_channel_map']={k:v for k,v in {'Flow':'Airflow','SpO2':'SpO2','Thor':'Chest','Abdo':'Abdomen'}.items() if v in channels}
            txt=edf.with_name(rid+'-ann.txt')
            if txt.exists():
                t=txt.read_text(encoding='utf-8-sig',errors='replace')
                txt_stages=[]
                for line in t.splitlines():
                    matches=re.findall(r'Sleep stage\s+([W123R])',line)
                    if matches:txt_stages.append(matches[-1])
                    elif line.strip():txt_stages.append(line.strip())
                r['txt_label_count']=len(txt_stages);r['txt_xlsx_equal']=txt_stages==stages
                r['txt_excerpt']=t[:180]
            else:r['txt_annotation_available']=False
            r['eligible_tasks']=[]
            r['experiment_ready']=False
            r['reason']='睡眠分期标签已解析；尚须验证30秒标签起点及全部标签/信号时长一致，且没有呼吸事件真值。'
            cache.write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8')
        result.append(r);print(json.dumps({'record':rid,'decoded':r.get('full_signal_payload_decoded'),'duration':r.get('file_duration_seconds'),'labels':r.get('label_count'),'difference':r.get('label_duration_difference_seconds'),'codes':r.get('label_codes')},ensure_ascii=False),flush=True)
    out.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in result),encoding='utf-8')
    summary={'dataset_id':'RICHSLEEP','records':len(result),'decoded':sum(bool(r.get('full_signal_payload_decoded')) for r in result),'label_duration_statuses':dict(collections.Counter(r.get('label_alignment_status') for r in result)),'experiment_ready':False,'reason':'待完整起点/标签交叉复核；没有呼吸事件真值，不能做联合事件监督。'}
    (qcdir/'RICHSLEEP_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(summary,ensure_ascii=False),flush=True)

if __name__=='__main__':main()
