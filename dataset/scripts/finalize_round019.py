"""Archive a fixed WESAD native pilot with explicit license and synchronization limits."""
import json
from stage_two_tier_payloads import REPO, dump, sha


def main():
    cat=REPO/'dataset/catalog/two_tier';out=cat/'round019'
    a=json.loads((out/'WESAD_native_audit.json').read_text('utf8'))
    m=json.loads((out/'WESAD_download_manifest.json').read_text('utf8'))
    docs=json.loads((out/'WESAD_document_manifest.json').read_text('utf8'))
    assert m['status']=='COMPLETE_FIXED_PILOT' and a['participants_acquired']==3
    files=m['files']+docs['files']
    for f in files:assert sha(REPO/f['cache_path'])==f['sha256']
    base=REPO/'dataset/partially_compatible/WESAD';base.mkdir(exist_ok=True)
    dump(base/'ORIGINALS_LOCAL_ONLY.json',{'source':'WESAD','files':files,'participants_acquired':3,
         'native_chest_recordings':3,'paired_E4_archives':3,'github_raw_body_present':False,
         'reason':'Author permits scientific noncommercial use with credit; explicit raw-data redistribution permission not established.'})
    reviews=json.loads((cat/'source_reviews.json').read_text('utf8'))
    reviews['WESAD']={'entry_kind':'adapted_or_downloaded_dataset',
      'reason_labels':['固定3人胸带原始呼吸及E4已核，约4.95小时胸带；跨设备同步未核，无四路/临床事件，原件再分发暂挂'],
      'latest_review':{'date':'2026-12-07','round':'catalog/two_tier/round019','evidence':['WESAD_native_audit.json','WESAD_download_manifest.json'],
                       'strict_training_nights_added':0,'full_training_dedup_completed':False},
      'readme_markdown':'''# WESAD — original RespiBAN respiration and E4 pilot

**部分符合：实际取得固定S2、S9、S17三人的原始胸带文本和对应E4 ZIP，胸带呼吸约4.95小时。没有把作者全库15人或多路文件数计入下载人数。**

[作者机构页面](https://ubi29.informatik.uni-siegen.de/usi/data_wesad.html) · [UCI来源索引](https://doi.org/10.24432/C57K5T)。Philip Schmidt、Attila Reiss等的实验室压力/情绪研究。原始说明说招募17人，其中S1/S12因传感器故障未发布；本次不能恢复或计入这两人的原件。

旧下载入口没有按范围返回数据，官方公开DAV入口可用。原包2.25GB，本次只按固定数字ID首、中、尾选3人完整原始成员，取得3个RespiBAN文本、3个E4 ZIP和7个配套说明/问卷文件。全部成员CRC通过，下载中ETag保持一致，保存SHA256；父ZIP未完整下载，因此未核整包哈希。

| 核查项目 | 结果 |
|---|---|
| 胸带 | 依据每个原始头部映射RESPIRATION，不固定把未知列当气流；700Hz、16bit ADC，保留数字原值及作者相对呼吸百分比换算 |
| 时长 | S2 6345.81秒、S9 5356.80秒、S17 6124.45秒；都是样本数/名义采样率，不是独立实测每点时间戳 |
| 完整读取 | 三段全部原始行与另一种文本解析逐点一致；序号从0开始且逐点+1；ADC未越界，也无0/65535端点值。这不证明没有运动伪迹或硬件采样抖动 |
| 腕带 | 原始BVP64Hz、ACC32Hz、EDA4Hz、TEMP4Hz，所有取得值有限，嵌套ZIP各成员CRC通过；BVP不是SpO2 |
| 时钟 | 胸带只有未注明时区的起始日期/时间和序号，E4有Unix起点；作者要求用双击动作人工同步，本轮尚未验证胸带/腕带对齐 |
| 标签 | 仅基线、压力、愉悦、冥想和问卷，不是睡眠分期或apnea/hypopnea；协议时刻按分钟.秒读取，例如50.3按两位秒位还原为50分30秒，不能按50.3分钟换算 |
| 质量备注 | S2/S17原始说明指出温度探头未全程贴好，仅标记温度问题，不据此声称呼吸也掉线 |
| 去重 | 三段完整呼吸值哈希无精确重复；所有配对模态归属于同一个人的同一次实验。跨库裁剪/人员与完整训练集去重未完成 |

协议起止均落在胸带记录内，依作者定义对应胸带起点，但没有用作者同步pickle中的逐点标签做独立复核。未下载或执行pickle。其他7路胸带波形随文本完整保留，本轮尚未完成其数值核查；读取部分呼吸不能宣称全部传感器适配完成。

可用于不同设备、活动条件和原始/名义时钟研究，缺完整气流、SpO2及独立胸腹四路与人工临床事件。严格训练夜、临床监督窗口、新模型推理均为0。

作者允许科学非商业使用并要求引用，未明确原始数据再分发许可；原件留在研究缓存，此目录公开清单、读取器与审计。

```python
from dataset.scripts.wesad_native_reader import read_wesad_respiration, read_wesad_e4, read_wesad_protocol
r = read_wesad_respiration('S2_respiban.txt')
w = read_wesad_e4('S2_E4_Data.zip')
p = read_wesad_protocol('S2_quest.csv')
# 胸带与腕带各自原生时钟保留，不自动同步；任务标签不转成临床事件。
```

[本地原件清单](ORIGINALS_LOCAL_ONLY.json) · [逐人审计](../../catalog/two_tier/round019/WESAD_native_audit.json) · [读取器](../../scripts/wesad_native_reader.py) · [来源身份](metadata.json)
'''}
    dump(cat/'source_reviews.json',reviews)
    p=cat/'ADDITIONAL_SOURCES.jsonl';rows=[json.loads(x) for x in p.read_text('utf8').splitlines() if x]
    if not any(x['dataset_id']=='WESAD' for x in rows):rows.append({'dataset_id':'WESAD','record_id':'WESAD','title':'WESAD original measured respiration and E4 signals',
        'source_url':'https://ubi29.informatik.uni-siegen.de/usi/data_wesad.html','status':'THREE_NATIVE_PARTICIPANTS_AUDITED_REHOST_HOLD',
        'license':'AUTHOR_SCIENTIFIC_NONCOMMERCIAL_USE','checked_date':'2026-12-07'})
    p.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows),encoding='utf8')
    summary={'date':'2026-12-07','status':'CHECKPOINT_COMPLETE_CONTINUE_COLLECTION','batch_completion_is_not_stop':True,
             'new_source_cards':1,'sources_with_new_original_acquisition':1,'participants_acquired':3,'chest_original_records':3,
             'paired_E4_archives':3,'native_respiration_nominal_hours':sum(r['nominal_duration_seconds'] for r in a['records'])/3600,
             'native_and_document_files':len(files),'raw_originals_public_rehosted':0,'archival_restorations':0,'existing_1475_repairs':0,
             'strict_training_nights_added':0,'clinical_supervision_windows_added':0,'new_TimeBase_evaluations':0,
             'full_training_dedup_completed':False,'next_round':'round020/WORKLIST.json'}
    dump(out/'SUMMARY.json',summary)
    (out/'README.md').write_text('''# 第19轮：WESAD胸带与腕带原件

固定3人完整取得原始文本与腕带ZIP，胸带呼吸约4.95小时。逐点独立解析核对、序号及范围核查通过，腕带原始四流读取完成；双击同步未核，任务条件不是临床事件，温度贴附问题单独记录。原件遵循作者科学非商业使用条件留在研究缓存。

[数据集说明](../../../partially_compatible/WESAD/README.md) · [逐人证据](WESAD_native_audit.json) · [分类计数](SUMMARY.json) · [继续队列](../round020/WORKLIST.json)
''',encoding='utf8')
    w=json.loads((out/'WORKLIST.json').read_text('utf8'));w['status']='CHECKPOINT_COMPLETE_ADVANCE'
    for t in w['tasks']:
        if t['source']=='WESAD':t['status']='COMPLETE_THREE_PEOPLE_NATIVE_PILOT_REHOST_HOLD'
        elif t['source']=='HEADPHONES_SPEAKERS_OSLO':t['status']='DEFERRED_NEW_SOURCE_ZENODO_ACCESS'
        else:t['status']='CONTINUED_CASE_AND_HARESPOD'
    dump(out/'WORKLIST.json',w)
    tasks=[{'priority':1,'source':'HARESPOD','status':'OFFICIAL_COLLECTION_LOCATED','action':'Inspect continuous versus split versus incomplete data; preserve original overlap mapping and prioritize real recorded acquisition failures.'},
           {'priority':2,'source':'CASE','status':'OFFICIAL_FULL_AND_SNIPPET_METADATA_VERIFIED','action':'CC0 full and two-person snippet are the same30-person cohort; inspect original native respiratory members with fixed first/middle/last selection and storage guard.'},
           {'priority':3,'source':'PRIMARY_PAPER_SEARCH','status':'RUNNING','action':'Continue useful measured respiratory sources outside GitHub; distinguish original files, conditions, participants and sleep nights.'}]
    dump(cat/'round020/WORKLIST.json',{'status':'RUNNING','batch_completion_is_not_stop':True,'tasks':tasks})
    w=json.loads((cat/'WORKLIST.json').read_text('utf8'));w.update(latest_completed_round='round019/SUMMARY.json',latest_checkpoint='round019/SUMMARY.json',current_round='round020/WORKLIST.json',next_batch=tasks);dump(cat/'WORKLIST.json',w)
    print(json.dumps(summary))


if __name__=='__main__':main()
