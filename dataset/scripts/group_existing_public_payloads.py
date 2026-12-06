"""Expose previously published LFS payloads under per-source partial folders.

Reuse existing content IDs; no new records are created and no raw admission changes.
"""
import hashlib,json,re,shutil,subprocess
from pathlib import Path
from stage_two_tier_payloads import REPO,dump,sha

MAP={'UCDDB':'UCDDB','UCDDB_32Hz':'UCDDB','isleeps_combined':'isleeps_combined',
     'neonatal_robin_author_native':'neonatal_robin','pediatric_psg9_native':'pediatric_psg9',
     'PSG_IPA':'PSG_IPA','OSASUD_native':'OSASUD','respiration_insomnia_32hz':'respiration_insomnia',
     'APNEA_ECG':'APNEA_ECG','APNIWAVE':'APNIWAVE','MITBIH_PSG':'MITBIH_PSG','hugcdn2014_oxi':'hugcdn2014_oxi'}
MAP.update({x:x for x in ['APSAA','PHYSIONET_2018','PSG_AUDIO','RICHSLEEP','OSASUD','neonatal_robin','pediatric_psg9','respiration_insomnia']})

def main():
    root=REPO/'dataset';manifest=root/'catalog/payloads.jsonl';grouped={};all_items={};shared=[]
    manifests=[manifest]+sorted((root/'experiment_ready').rglob('payloads.jsonl'))
    for m in manifests:
        for item in [json.loads(l) for l in m.read_text('utf8').splitlines() if l]:
            key=item['path'] if item['path'].startswith('dataset/') else 'dataset/'+item['path']
            if key in all_items:assert all_items[key]['sha256']==item['sha256']
            all_items[key]=dict(item,path=key)
    selected=[]
    for key,item in sorted(all_items.items()):
        rel=Path(key);matches={MAP[part] for part in rel.parts if part in MAP}
        if len(matches)!=1:
            shared.append({'path':key,'reason':'Shared or ambiguous evidence; keep original public path and reader links.'});continue
        selected.append((item,rel,matches.pop()))
    response=subprocess.check_output(['git','cat-file','--batch'],input=''.join('HEAD:'+r.as_posix()+'\n' for _,r,_ in selected).encode('utf8'),cwd=REPO)
    offset=0
    for item,rel,folder in selected:
        end=response.index(b'\n',offset);header=response[offset:end].decode('utf8').split()
        if header[-1]=='missing':
            shared.append({'path':rel.as_posix(),'reason':'Historical manifest entry is absent from current public Git tree; no file invented or promoted.'});offset=end+1;continue
        assert len(header)==3 and header[1]=='blob',header
        size=int(header[2]);data=response[end+1:end+1+size];offset=end+size+2
        if data.startswith(b'version https://git-lfs.github.com/spec/v1\n'):
            pointer=data.decode('ascii');assert re.search(r'oid sha256:([a-f0-9]+)',pointer)[1]==item['sha256']
            assert int(re.search(r'\nsize (\d+)',pointer)[1])==item['bytes']
        else:
            assert len(data)==item['bytes'] and hashlib.sha256(data).hexdigest()==item['sha256']
        dest=root/'partially_compatible'/folder/'data'/'previous_publication'/Path(*rel.parts[1:])
        dest.resolve().relative_to(root.resolve())
        if dest.exists():assert dest.read_bytes()==data
        else:dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
        grouped.setdefault(folder,[]).append({'path':dest.relative_to(REPO).as_posix(),'bytes':item['bytes'],'sha256':item['sha256'],'storage':'git_lfs','previous_public_path':rel.as_posix(),'role':'original_source' if rel.parts[1]=='raw' else 'derived_or_prepared_signal','new_record_credit':0,'local_reverification':'existing Git LFS pointer and historical manifest match; body not re-downloaded in this migration'})
    reviews_path=root/'catalog/two_tier/source_reviews.json';reviews=json.loads(reviews_path.read_text('utf8'))
    catalog=[json.loads(l) for l in (root/'catalog/two_tier/catalog.jsonl').read_text('utf8').splitlines()]
    cards={c['folder_id']:c for c in catalog}
    for folder,items in grouped.items():
        base=root/'partially_compatible'/folder
        (base/'.gitattributes').write_text('data/** filter=lfs diff=lfs merge=lfs -text\n',encoding='ascii')
        dump(base/'PAYLOADS.json',{'source':folder,'files':items,'files_count':len(items),'bytes':sum(x['bytes'] for x in items),'migration_is_not_new_data':True,'remote_body_verification':'Reuses prior published content IDs; see round002 transfer receipt for current remote checks.'})
        p=base/'README.md';text=p.read_text('utf8');marker='## 仓库中的实际文件'
        if marker not in text:
            text+='\n'+marker+'\n\n历史已发布文件现已按来源归入本目录的 `data/previous_publication/`，由 Git LFS 保存。原始文件与处理后的信号在路径和 [PAYLOADS.json](PAYLOADS.json) 中分别标明；同一内容继续复用原 LFS SHA256，不重复增加 sample。此次是归档位置整理，不代表重新通过波形质控或训练准入。旧路径保留以兼容历史读取器。\n'
            p.write_text(text,encoding='utf8')
        card=cards[folder]
        reviews[card['source_id']]={'entry_kind':card['entry_kind'],'reason_labels':card['reason_labels'],'latest_review':card.get('latest_review',{'date':'2026-12-06','scope':'Existing public data regrouping only, no admission change'}),'readme_markdown':text}
    dump(reviews_path,reviews)
    report={'status':'STAGED_EXISTING_PUBLIC_CONTENT_IDS','files':sum(len(v) for v in grouped.values()),'sources':{k:len(v) for k,v in grouped.items()},'shared_evidence_preserved_at_old_paths':shared,'new_original_record_credit':0,'all_original_paths_preserved':True,'strict_training_admission_changed':False,'remote_upload_pending':True}
    dump(root/'catalog/two_tier/round002/legacy_payload_regrouping.json',report)
    print(json.dumps(report,ensure_ascii=False))

if __name__=='__main__':main()
