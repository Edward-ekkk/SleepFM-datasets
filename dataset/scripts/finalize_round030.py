"""Complete the existing small radar cohort and retain primary access exclusions."""
import json
import os
from stage_two_tier_payloads import REPO,dump,sha


def main():
    cat=REPO/'dataset/catalog/two_tier';out=cat/'round030'
    root=json.loads((cat/'WORKLIST.json').read_text('utf8'));assert root['current_round']=='round030/WORKLIST.json'
    a=json.loads((out/'MMW_full_native_audit.json').read_text('utf8'))
    assert a['paired_condition_records']==48 and a['whole_waveform_arrays_independently_decoded']==288
    m=json.loads((out/'MMW_full_download_manifest.json').read_text('utf8'));assert not m['holds'] and len(m['files'])==96
    key='DC-99f0ff27f77f';base=REPO/'dataset/partially_compatible'/key
    old=json.loads((base/'PAYLOADS.json').read_text('utf8'));by={f['path']:f for f in old['files']}
    for f in m['files']:
        src=REPO/f['cache_path'];assert sha(src)==f['sha256'] and f['official_md5_verified']
        dst=base/'data'/f['source_directory']/f['filename'];dst.resolve().relative_to((base/'data').resolve());dst.parent.mkdir(parents=True,exist_ok=True)
        if not dst.exists():os.link(src,dst)
        assert sha(dst)==f['sha256']
        name=dst.relative_to(REPO).as_posix()
        if name in by:assert by[name]['sha256']==f['sha256']
        by[name]={'path':name,'bytes':f['bytes'],'sha256':f['sha256'],'source_url':f['source_url'],
                  'official_md5':f['official_md5'],'storage':'git_lfs','local_body_verified':True,
                  'reused_existing_pilot':f['reused_existing_pilot']}
    payload=sorted(by.values(),key=lambda x:x['path']);assert len(payload)==98
    dump(base/'PAYLOADS.json',{'source':key,'files':payload,'files_count':98,'bytes':sum(x['bytes'] for x in payload),
        'license':'CC0-1.0','source_people':24,'source_paired_conditions':48,
        'previous_paired_conditions_reused':6,'new_paired_conditions_added_round030':42,
        'remote_body_verification':'Existing pilot publication retained; expanded84MAT bodies pending push and selected full-body readback.'})
    reviews=json.loads((cat/'source_reviews.json').read_text('utf8'))
    reviews[key]={'entry_kind':'adapted_or_downloaded_dataset',
      'reason_labels':['24人48条件全量原件已核，新增42条件、复用6；ECG周期空点保留，无目标四通道和人工睡眠事件'],
      'latest_review':{'date':'2026-12-07','round':'catalog/two_tier/round030','evidence':['MMW_full_native_audit.json','MMW_periodic_ECG_missingness.json'],
                      'strict_training_nights_added':0,'full_training_dedup_completed':False},
      'readme_markdown':'''# Millimeter-wave vital sensing with reference — 全部24人48条件

**部分符合：完整24名健康人的静息、主动屏息共48个配对条件片段已下载。第13轮已有3人/6条件，本轮复用原件并新增21人/42条件；不是新增48个，也不计整夜PSG。**

[CORA官方数据](https://doi.org/10.34810/DATA2962)，版本1.3、CC0；Ruochen Wu、Laura Miró、Albert Aguasca等，UPC / Hospital Germans Trias i Pujol。[2026年论文](https://doi.org/10.1038/s41597-026-07016-6)、IEEE DOI 10.21227/wq68-sv85和[作者GitHub](https://github.com/Rc-W024/VS_DATASET)指向同一健康队列。另一个临床队列尚未发布，未混入此数据。

| 项目 | 完整核查结果 |
|---|---|
| 原件 | 全96个MAT，共32,404,660字节，均核官方MD5及本地SHA256；其中12个复用旧件、84个新取得。保留此前README及原参数工作簿，目录合计98文件 |
| 数值读取 | 48×6共288个完整波形数组经独立MAT数值解码逐点一致；参考采样标量及HR/RR/血压数值也独立核对。嵌套Radar结构和MeasurementInfo仍由SciPy读取，不宣称独立解析所有MAT结构 |
| 雷达 | 每条件40,000点、333.333Hz、120秒；实际存储t_frame从0.003至120秒。VitalSig为处理后的胸壁位移mm，不是原始雷达ADC |
| 参考信号 | Mindray三导联ECG 500Hz、阻抗呼吸256Hz、pleth 60Hz；参考时间按作者代码用1/fs至N/fs名义轴，无逐样本原时戳 |
| 呼吸长度 | 47条件为120秒；VS24_Resting为30,600点、119.53125秒，未补齐。呼吸总N/fs支持时间5,759.53125秒，不代表监督或质量合格时长 |
| ECG空值 | 47条件有NaN，三导联缺失位置完全相同，均每隔501个样本出现1个空点，每次2ms。每导联合计5,629个空点；原值保留，不插补 |
| 缺失原因边界 | 周期空点可能与导出/时钟处理有关，但缺少原始监护数据包和转换证据，原因未确定。雷达、呼吸和pleth无NaN，不能把ECG规律当呼吸传感器掉线 |
| 单位与监护值 | 原说明ECG为mV、pleth为%；幅值标定未核且pleth存在负值，因此不能当SpO2。BPM是平均血压，HR才是心率；监护数值没有独立时间轴 |
| 去重 | 健康队列多入口合并；完整六路组合及同通道全值哈希无精确重复。静息和屏息各为独立条件片段，同人需同组划分；未完成裁剪/时移匹配、跨库或完整训练集去重 |
| 标签 | Apnea只是主动屏息条件名，无人工事件起止和睡眠分期；不能把整段设成临床阳性 |

可以用于雷达与阻抗参考的采集条件研究；缺少实测气流、独立胸腹带和连续SpO2，不能直接输入当前四通道TimeBase。跨设备对齐没有独立认证，也不强制补齐或缩放信号。临床监督窗口不适用，严格准入、旧1475条修复和新模型推理均为0。

```python
from dataset.scripts.mmw_reference_native_reader import read_mmw_reference_pair
r = read_mmw_reference_pair('data/VS12/VS12_Resting.mat',
                            'data/VS12/VS12_Resting_Mindray.mat')
# 每一路保留自身时轴、长度、NaN和幅值；pleth_is_not_SpO2为True。
```

原件内容未改，按官方CC0发布，保留作者说明与论文归属。[原件清单](PAYLOADS.json) · [全量审计](../../catalog/two_tier/round030/MMW_full_native_audit.json) · [周期ECG空点](../../catalog/two_tier/round030/MMW_periodic_ECG_missingness.json) · [旧试读](../../catalog/two_tier/round013/MMW_REFERENCE_native_audit.json) · [来源去重](../../catalog/two_tier/round029/VITALSENSE_SOURCE_IDENTITY.json) · [读取器](../../scripts/mmw_reference_native_reader.py) · [来源身份](metadata.json)
'''}
    exclusions=[
      {'id':'THORAXMONITOR_FLOW17_PRIVATE','title':'Thoraxmonitor respiratory-flow reconstruction — nonpublic study',
       'url':'https://www.mdpi.com/1424-8220/25/23/7114','doi':'10.3390/s25237114',
       'detail':'Fraunhofer团队研究17人的非接触阻抗与流量计记录。论文数据声明明确：参与者没有同意公开分享，支持数据不提供。论文性能数字不是已公开波形，也不计本库17人。'},
      {'id':'BIOZ_QUALITY_TRANSFER2022_PRIVATE','title':'Respiratory BioZ quality transfer-learning study — request-only',
       'url':'https://www.frontiersin.org/journals/bioengineering-and-biotechnology/articles/10.3389/fbioe.2022.806761/full',
       'doi':'10.3389/fbioe.2022.806761',
       'detail':'研究涉及呼吸BioZ质量及参考肺量计断开等条件，但数据声明说明因参与者隐私不公开，只接受向作者合理申请。当前无需申请下载的范围不能包括这批原件。'},
      {'id':'RREST_VENT_PRIVATE','title':'RRest-vent impedance pneumography quality cohort — access restricted',
       'url':'https://kclpure.kcl.ac.uk/ws/portalfiles/portal/139633177/Impedance_SQI_manuscript_Sept_2020_submission.pdf',
       'doi':None,
       'detail':'作者论文的数据访问声明明确区分RRest-vent和RRest-mimic：前者受原临床研究限制，目前未公开；后者及代码有公开入口。本库已持有的RRest-MIMIC不能改名当作新增RRest-vent。'}]
    p=cat/'ADDITIONAL_SOURCES.jsonl';rows=[json.loads(l) for l in p.read_text('utf8').splitlines() if l]
    for e in exclusions:
        sid=e['id'];reviews[sid]={'entry_kind':'reviewed_source','reason_labels':['主文数据可用性已确认不公开/需申请；不下载、不计原始记录'],
          'latest_review':{'date':'2026-12-07','round':'catalog/two_tier/round030','evidence':['PRIMARY_ACCESS_EXCLUSIONS.json'],'new_raw_records':0},
          'readme_markdown':f'''# {e['title']}

**部分符合／不可直接公开取得：已核论文的数据访问声明，未取得任何原件。**

[原始论文与数据声明]({e['url']})。{e['detail']}

保留这个来源是为避免重复搜索已明确不公开的材料；不联系作者、不把论文开放许可代替原始数据许可。实际通道、逐记录时轴、人员去重和读取器未验证，不能计算监督窗口、AHI或模型表现。新增原始记录、严格准入和新TimeBase推理均为0。

[排除证据](../../catalog/two_tier/round030/PRIMARY_ACCESS_EXCLUSIONS.json) · [来源身份](metadata.json)
'''}
        if not any(x['dataset_id']==sid for x in rows):rows.append({'dataset_id':sid,'record_id':sid,'title':e['title'],
             'source_url':e['url'],'doi':e['doi'],'license':None,'status':'HOLD_PRIMARY_DATA_NOT_PUBLIC','checked_date':'2026-12-07'})
    dump(out/'PRIMARY_ACCESS_EXCLUSIONS.json',{'date':'2026-12-07','sources':exclusions,'raw_files_acquired':0,
        'evidence_scope':'Primary paper data-availability statements, not failed speculative file probes',
        'duplicate_search_hits_not_redownloaded':['CapnoBase42 already held','RRest-MIMIC100 already held','Graphene89 already held','Paced/free respiration23257004 is older version of held23820925']})
    p.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows),encoding='utf8')
    rr=json.loads((cat/'round029/PUBLIC_BODY_READBACK.json').read_text('utf8'));assert len(rr['files'])==3 and all(x['matches_local_verified_original'] for x in rr['files'])
    p=REPO/'dataset/partially_compatible/DC-a8b925363e18/PAYLOADS.json';pm=json.loads(p.read_text('utf8'))
    pm['remote_body_verification']='Three selected complete originals read back anonymously atb0b55f5f, SHA256 matched; round029/PUBLIC_BODY_READBACK.json. Not a reread of all77files.';dump(p,pm)
    reviews['DC-a8b925363e18']['readme_markdown']+='\n[公开原件回读](../../catalog/two_tier/round029/PUBLIC_BODY_READBACK.json)：固定提交b0b55f5f的首、中、末会话三份完整代表文件通过SHA256核查。\n'
    dump(cat/'source_reviews.json',reviews)
    summary={'date':'2026-12-07','status':'CHECKPOINT_COMPLETE_CONTINUE_COLLECTION','new_source_cards_metadata_only':3,
        'existing_source_expansions':1,'new_original_partial_condition_records':42,'existing_pilot_conditions_reused':6,
        'new_participants_within_existing_cohort':21,'total_source_participants':24,'total_source_condition_records':48,
        'new_original_MAT_files':84,'reused_original_MAT_files':12,'source_total_MAT_files':96,
        'independent_full_waveform_arrays':288,'new_source_discoveries_from_aliases':0,
        'existing_1475_repairs':0,'strict_training_nights_added':0,'new_TimeBase_evaluations':0,
        'next_round':'round031/WORKLIST.json'};dump(out/'SUMMARY.json',summary)
    (out/'README.md').write_text('''# 第30轮：复用旧件，补齐小型毫米波健康人发布

既有3人6条件复用，新增21人42条件；完整24人48条件共96MAT、288完整波形独立解码通过。47条件的三路ECG共享每501样本一个空点，保留原值和未定原因；不能把它当作呼吸掉线。参考呼吸一条短0.46875秒，不补齐。严格准入仍为0。

三项新的质量/气流研究在主文明确不公开或需申请，保留来源README后停止文件尝试。搜索重遇CapnoBase、RRest-MIMIC、石墨烯和旧版paced/free数据不重复下载计数。下一轮核查具有真实运动/跨午夜条件的EIT测试发布，先核许可、格式、版本关系与存储预算。

[全量毫米波说明](../../../partially_compatible/DC-99f0ff27f77f/README.md) · [排除证据](PRIMARY_ACCESS_EXCLUSIONS.json) · [计数](SUMMARY.json) · [下一轮](../round031/WORKLIST.json)
''',encoding='utf8')
    w=json.loads((out/'WORKLIST.json').read_text('utf8'));w['status']='CHECKPOINT_COMPLETE_ADVANCE'
    w['tasks'][0]['status']=a['status'];w['tasks'][-1]['status']='CONTINUED_ROUND031';dump(out/'WORKLIST.json',w)
    tasks=[{'priority':1,'source':'INFIVISION_EIT_18363391','status':'PRIMARY_METADATA_VERIFIED_TWO_FILE_SCHEMA_PILOT',
            'action':'Two6.144MB humanEIT mes files, official20Hz; inspect supplied reader code without executing. Determine identity, sample clock and maneuver labels; no PSGfour-channel assumption.'},
           {'priority':2,'source':'EITPROCESSING_TEST_17423608','status':'PRIMARY_METADATA_VERIFIED_DEVICE_STRATUM_PREFLIGHT',
            'action':'Review Draeger/Sentec/Timpel format and provenance before bounded fixed pilot. Source includes movement and midnight wraps; pressure-pod values explicitly unrelated, split Sentec files and duplicate software exports are not independent people. Whole release>800MB not bulk downloaded.'},
           {'priority':3,'source':'DC-2cab17f231dd','status':'HOLD_STORAGE_UNTIL_AVAILABLE','action':'Retain database/source evidence; switch source while guard fails.'},
           {'priority':4,'source':'PRIMARY_ACQUISITION_SEARCH','status':'RUNNING','action':'Continue primary human acquisition-condition releases; stop nonpublic papers at availability gate.'}]
    dump(cat/'round031/WORKLIST.json',{'status':'RUNNING','batch_completion_is_not_stop':True,'tasks':tasks})
    root.update(latest_completed_round='round030/SUMMARY.json',latest_checkpoint='round030/SUMMARY.json',current_round='round031/WORKLIST.json',next_batch=tasks);dump(cat/'WORKLIST.json',root)
    print(json.dumps(summary),flush=True)


if __name__=='__main__':main()
