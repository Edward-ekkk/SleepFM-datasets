"""Publish a fixed three-case partial VitalDB pilot, preserving all limitations."""
import json
import os
from stage_two_tier_payloads import REPO,dump,sha


def main():
    cat=REPO/'dataset/catalog/two_tier';out=cat/'round028'
    root=json.loads((cat/'WORKLIST.json').read_text('utf8'))
    assert root['current_round']=='round028/WORKLIST.json','Do not rewind the live queue'
    a=json.loads((out/'VITALDB_native_audit.json').read_text('utf8'))
    assert a['status']=='COMPLETE_FIXED3_PARTIAL_CAPNOGRAPHY_SPO2'
    assert len(a['files'])==6 and all(f['complete_csv_independent_decode_equal'] for f in a['files'])
    terms=json.loads((out/'VITALDB_PRIMARY_TERMS.json').read_text('utf8'));assert terms['license']=='CC-BY-4.0'
    m=json.loads((out/'VITALDB_download_manifest.json').read_text('utf8'));assert not m['holds']
    metadata=json.loads((out/'VITALDB_metadata_receipts.json').read_text('utf8'))
    assert all('sha256' in x for x in metadata)
    key='VITALDB';base=REPO/'dataset/partially_compatible'/key;payload=[]
    for f in m['files']+metadata:
        src=REPO/f['cache_path'];assert sha(src)==f['sha256'] and src.stat().st_size==f['bytes']
        name=src.name if 'track' in f else f['name']+'.csv.gz'
        dst=base/'data'/name;dst.resolve().relative_to((base/'data').resolve());dst.parent.mkdir(parents=True,exist_ok=True)
        if not dst.exists():os.link(src,dst)
        assert sha(dst)==f['sha256']
        payload.append({'path':dst.relative_to(REPO).as_posix(),'bytes':f['bytes'],
                        'sha256':f['sha256'],'source_url':f['source_url'],'storage':'git_lfs',
                        'local_body_verified':True,'content_scope':'case track' if 'track' in f else 'source-wide metadata only'})
    dump(base/'PAYLOADS.json',{'source':key,'files':payload,'files_count':len(payload),
        'bytes':sum(x['bytes'] for x in payload),'license':'CC-BY-4.0','selected_case_count':3,
        'waveform_numeric_track_files':6,'source_metadata_files':2,
        'remote_body_verification':'PENDING_PUSH_AND_SELECTED_COMPLETE_BODY_READBACK'})
    (base/'.gitattributes').write_text('data/** filter=lfs diff=lfs merge=lfs -text\n',encoding='ascii')
    reviews=json.loads((cat/'source_reviews.json').read_text('utf8'))
    reviews[key]={'entry_kind':'adapted_or_downloaded_dataset',
      'reason_labels':['3个手术病例的CO2和SpO2原件已逐值核；CO2不是气流，缺胸腹带和人工睡眠事件'],
      'latest_review':{'date':'2026-12-07','round':'catalog/two_tier/round028','evidence':['VITALDB_native_audit.json'],
                      'strict_training_nights_added':0,'full_training_dedup_completed':False},
      'readme_markdown':'''# VitalDB — 三病例CO2与SpO2部分模态试读

**部分符合：已下载并核查3个手术病例、6条CO2/SpO2记录。不具备TimeBase目标四通道和人工睡眠事件，不能直接做既定监督训练或整夜AHI评估。**

[官方数据与使用条款](https://vitaldb.net/dataset/) · [API格式](https://vitaldb.net/dataset/?query=api) · [论文](https://doi.org/10.1038/s41597-022-01411-5)。Lee HC、Park Y、Yoon SB、Yang SM、Park D、Jung CW及首尔大学医院团队发布的术中监护资料。本次使用公开Open Dataset API，未调用需要账户的个人云API。

| 核查项 | 结果 |
|---|---|
| 固定选样 | 6,361个同时列有CO2与SpO2的病例，按数字caseid固定首/下中位/末：1、3200、6388；3人均为全身麻醉手术病例 |
| 设备和通道 | Dräger Primus的CO2波形、GE Solar8000的SpO2数值；CO2不是鼻压或热敏气流。FLOW_AIR/FLOW_O2等是数值参数，不能按名称当连续呼吸波形 |
| 已取得范围 | 6个原始gzip轨迹、2份全库病例/轨迹元数据。只有选中3例的信号被取得；6,388行病例元数据不等于下载6,388条波形 |
| 人员去重 | 全部病例表有6,388个caseid、6,090个去标识subjectid，重复人员带来298次额外病例；本次3例subjectid不同。划分时应按subjectid分组 |
| 完整数值核查 | 6条文件的所有数值及原时间列，与独立CSV解析逐值一致；同通道三例的完整值哈希无精确重复；本次未完成完整训练集或跨库人员去重 |
| 缺失处理 | 保留NaN、间隔和零值，不插值、不前向填充、不删首尾；有限数值不自动认定为临床有效数据 |

| caseid | CO2样本非缺失支持时长（秒，非质量合格时长） | SpO2行数 | SpO2最大记录间隔（秒） |
|---|---:|---:|---:|
| 1 | 11,539.680 | 5,496 | 416.10 |
| 3200 | 9,525.120 | 4,436 | 35.99 |
| 6388 | 10,240.336 | 4,836 | 13.99 |

CO2按API声明的0.016秒间隔重建62.5Hz轴。原CSV时间列只在首、第二和末行写值，其余时间空格不是波形缺失。末行时间经小数取舍，与按间隔算出的末点相差最多36ms；保留两者，不用末值强行重拉时间轴。API波形已用均匀轴表达，无法据此还原设备原始采样抖动。

6388号CO2内部有535个缺失样本，对应8.56秒；其余缺失在记录边缘。三例CO2最长零段约633、218、606秒，没有独立故障或人工呼吸事件标注，不能直接认定为暂停、脱落或削顶。SpO2原行值均有限且在0–100范围，但API会省略缺失数值行，因此最大间隔保留，连续有效时长未知。病例共享起点是发布格式约定，本次未独立复核硬件同步。

适用于缺测表示、异步数值监护及跨设备读取研究；麻醉通气不等同自然睡眠。缺少独立胸腹带、目标气流与人工睡眠呼吸事件，临床监督窗口不适用，严格准入、旧1475条修复和新TimeBase推理均为0。

```python
from dataset.scripts.vitaldb_native_reader import read_track
co2 = read_track('data/case0001_Primus_CO2.csv.gz', 'waveform')
spo2 = read_track('data/case0001_Solar8000_PLETH_SPO2.csv.gz', 'numeric')
# time_seconds分别使用声明间隔和原逐行时钟；不把不同长度的两列按行拼接。
```

8份原件按[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)原字节保留，文件名整理，内容未改；保留上述作者、来源和论文引用，不尝试重新识别人。[原件清单](PAYLOADS.json) · [逐病例审计](../../catalog/two_tier/round028/VITALDB_native_audit.json) · [许可核查](../../catalog/two_tier/round028/VITALDB_PRIMARY_TERMS.json) · [选样与人员统计](../../catalog/two_tier/round028/VITALDB_SOURCE_GATE.json) · [读取器](../../scripts/vitaldb_native_reader.py) · [来源身份](metadata.json)
'''}
    rr=json.loads((cat/'round027/PUBLIC_BODY_READBACK.json').read_text('utf8'));assert len(rr['files'])==2 and all(f['matches_local_verified_original'] for f in rr['files'])
    p=REPO/'dataset/partially_compatible/PUPIL_RESP_OSF_NK7ZH/PAYLOADS.json';pm=json.loads(p.read_text('utf8'))
    pm['remote_body_verification']='All two complete source files read back anonymously at commit99b76e41 and SHA256 matched; round027/PUBLIC_BODY_READBACK.json';dump(p,pm)
    reviews['PUPIL_RESP_OSF_NK7ZH']['readme_markdown']+='\n[完整公开文件回读](../../catalog/two_tier/round027/PUBLIC_BODY_READBACK.json)：固定提交99b76e41的两份文件均与本地及OSF官方哈希一致。\n'
    dump(cat/'source_reviews.json',reviews)
    p=cat/'ADDITIONAL_SOURCES.jsonl';rows=[json.loads(l) for l in p.read_text('utf8').splitlines() if l]
    if not any(x['dataset_id']==key for x in rows):rows.append({'dataset_id':key,'record_id':key,'title':'VitalDB intraoperative capnography and SpO2 fixed three-case pilot',
        'source_url':'https://vitaldb.net/dataset/','doi':'10.1038/s41597-022-01411-5','license':'CC-BY-4.0',
        'status':'COMPLETE_FIXED3_PARTIAL_CAPNOGRAPHY_SPO2','checked_date':'2026-12-07'})
    p.write_text(''.join(json.dumps(v,ensure_ascii=False)+'\n' for v in rows),encoding='utf8')
    summary={'date':'2026-12-07','status':'CHECKPOINT_COMPLETE_CONTINUE_COLLECTION','new_source_cards':1,
        'new_original_partial_surgical_cases':3,'pilot_distinct_subjectids':3,'source_metadata_case_rows_not_acquired_signals':6388,
        'full_csv_track_audits':6,'published_original_files':8,'payload_bytes':sum(x['bytes'] for x in payload),
        'existing_1475_repairs':0,'strict_training_nights_added':0,'new_TimeBase_evaluations':0,
        'next_round':'round029/WORKLIST.json'};dump(out/'SUMMARY.json',summary)
    dump(out/'PRIMARY_SEARCH_REVIEW.json',{'date':'2026-12-07','items':[
        {'source':'DRYAD_4MW6M90MZ','decision':'Already reviewed; processed task epochs and prior download hold, no repeated unchanged route.'},
        {'source':'CONTROLLED_BREATHING_STATS','decision':'Already held summary statistics; no new waveform/source counts.'},
        {'source':'RF_PSG20','decision':'Existing dual airflow/belt source; missing SpO2 and current Harvard403 recorded. Do not re-fetch unchanged failing route.'},
        {'source':'DC-a8b925363e18','decision':'AGH primary API accessible CC BY4,77 files. Reopen existing card for fixed three-session pilot, not new source count.'},
        {'source':'DC-2cab17f231dd','decision':'RespDB primary metadata accessible CC BY4; one large SQLite container requires storage-aware first/middle/last preflight. No downloaded-waveform claim.'}]})
    (out/'README.md').write_text('''# 第28轮：术中CO2与血氧的真实缺测和时钟核查

固定3病例的6条信号完成全数值独立解析，保存CO2压缩时间列和血氧原逐行时钟。血氧最大间隔分别416.10、35.99、13.99秒；6388号CO2有8.56秒内部空段，原因未标注。CO2不替代气流，缺目标四路和人工睡眠事件，因此只进入部分符合目录。

病例表的UTF-8 BOM读取问题已就地修正；6,388病例对应6,090人员编号，元数据行数不计新增波形。OSF前轮两份完整公开文件已回读验SHA256。

[来源README](../../../partially_compatible/VITALDB/README.md) · [统计](SUMMARY.json) · [检索去重](PRIMARY_SEARCH_REVIEW.json) · [下一轮](../round029/WORKLIST.json)
''',encoding='utf8')
    w=json.loads((out/'WORKLIST.json').read_text('utf8'));w['status']='CHECKPOINT_COMPLETE_ADVANCE'
    w['tasks'][0]['status']=a['status'];w['tasks'][1]['status']='CONTINUED_ROUND029';dump(out/'WORKLIST.json',w)
    tasks=[{'priority':1,'source':'DC-a8b925363e18','status':'AGH_OFFICIAL_METADATA_AND_DOCUMENT_PREFLIGHT',
            'action':'Inspect chest-belt versus camera CSVs and original recording inventory; fixed first/lower-middle/last sessions, distinct RGB and ToF sessions not assumed simultaneous. Voluntary breath hold is not clinical apnea.'},
           {'priority':2,'source':'DC-2cab17f231dd','status':'RESPDB_OFFICIAL_METADATA_VERIFIED_STORAGE_PREFLIGHT',
            'action':'Read source schema/README;613.5MB SQLite container exceeds current free-space budget. No bulk download until safe, no fictional full-record audit.'},
           {'priority':3,'source':'PRIMARY_ACQUISITION_SEARCH','status':'RUNNING','action':'Continue primary supplements and repositories; source identity and actual waveform gate before transfer.'}]
    dump(cat/'round029/WORKLIST.json',{'status':'RUNNING','batch_completion_is_not_stop':True,'tasks':tasks})
    root.update(latest_completed_round='round028/SUMMARY.json',latest_checkpoint='round028/SUMMARY.json',current_round='round029/WORKLIST.json',next_batch=tasks);dump(cat/'WORKLIST.json',root)
    print(json.dumps(summary),flush=True)


if __name__=='__main__':main()
