"""Restore the full small AGH release and document storage/unreleased-source holds."""
import json
import os
from stage_two_tier_payloads import REPO,dump,sha


def main():
    cat=REPO/'dataset/catalog/two_tier';out=cat/'round029'
    root=json.loads((cat/'WORKLIST.json').read_text('utf8'));assert root['current_round']=='round029/WORKLIST.json'
    a=json.loads((out/'AGH_full_native_audit.json').read_text('utf8'))
    assert a['status']=='COMPLETE_ALL24_PARTIAL_NATIVE_AUDIT' and a['audited_sessions']==24
    assert all(x['complete_csv_independent_decode_equal'] for x in a['files'])
    manifests=[json.loads((out/f).read_text('utf8')) for f in ['AGH_full_manifest.json','AGH_document_manifest.json']]
    files=[x for m in manifests for x in m['files']];assert len(files)==77 and all(x.get('md5_verified') for x in files)
    key='DC-a8b925363e18';base=REPO/'dataset/partially_compatible'/key;payload=[]
    for f in files:
        src=REPO/f['cache_path'];assert sha(src)==f['sha256'] and src.stat().st_size==f['bytes']
        dst=base/'data'/f['filename'];dst.resolve().relative_to((base/'data').resolve());dst.parent.mkdir(parents=True,exist_ok=True)
        if not dst.exists():os.link(src,dst)
        assert sha(dst)==f['sha256']
        payload.append({'path':dst.relative_to(REPO).as_posix(),'bytes':f['bytes'],'sha256':f['sha256'],
                        'source_url':f['source_url'],'official_md5':f['official_md5'],
                        'storage':'git_lfs','local_body_verified':True})
    dump(base/'PAYLOADS.json',{'source':key,'files':payload,'files_count':77,'bytes':sum(x['bytes'] for x in payload),
        'license':'CC-BY-4.0','source_sessions':24,'source_participants':12,
        'remote_body_verification':'PENDING_PUSH_AND_SELECTED_COMPLETE_BODY_READBACK'})
    (base/'.gitattributes').write_text('data/** filter=lfs diff=lfs merge=lfs -text\n',encoding='ascii')
    reviews=json.loads((cat/'source_reviews.json').read_text('utf8'))
    reviews[key]={'entry_kind':'adapted_or_downloaded_dataset',
      'reason_labels':['完整24会话/12人胸带与相机导出已核；派生屏息标注，无目标四路/人工睡眠事件，跨设备对齐未认证'],
      'latest_review':{'date':'2026-12-07','round':'catalog/two_tier/round029',
                      'evidence':['AGH_full_native_audit.json'],'strict_training_nights_added':0,'full_training_dedup_completed':False},
      'readme_markdown':'''# AGH RGB / ToF respiratory recordings — 全部24会话

**部分符合：12名成人、每人RGB和ToF各一次，共24次会话；72个信号CSV和5份说明/清单已全部取得并核查。主动屏息与算法标注不能当成人工睡眠事件，尚不能直接用于当前TimeBase监督训练。**

[AGH官方数据](https://doi.org/10.58032/AGH/EGVPXQ)，Molina Arias、Jasiówka、Ciężarek、Zyznawska，2026年发布。Neurobit Optima+ 4 BLE压阻胸带作为参考，MaixSense A075V记录RGB或ToF胸部运动。两种相机模式在不同会话采集；RGB的三种光流算法属于同一会话，不能增加记录或人员数。

先固定数字人员编号、模态顺序中的首/下中位/末三次会话S01-rgb、S06-tof、S12-tof，原值读取通过后扩展到完整发布。所有77份文件匹配官方MD5并保存SHA256；72个信号CSV的全部数值与独立CSV解析一致。

| 核查项 | 全量结果 |
|---|---|
| 胸带 | 原始电阻Resistance_kOhm、发布者滤波列、参考呼吸率；15.625Hz，Time_s从首样本起计。0.064秒轴完全规则，不据此宣称已检验硬件采样抖动 |
| 记录长度 | 胸带首末跨度278.464–376.768秒；24会话N×0.064秒合计7,660.544秒，约2.128小时，是原样本支持时长，不是质量合格或监督时长 |
| 相机 | RGB为三种算法计算的光流，不是视频原帧；ToF包含Distance_mm及滤波距离。原视频和图像未公开 |
| 相机时钟 | 保留TimeUnix_s和Elapsed_s；单次跨度约241.685–248.958秒，最大相邻间隔0.164秒，不能强制固定采样率 |
| 数值与去重 | 全部数值有限；完整数值表和同名原始信号列的整体哈希无精确重复。没有做裁剪/错位匹配、完整训练集或跨库人员去重 |
| 算法版本 | 同一次RGB会话三文件行数一致，但Unix时间可能差约1ms；保留各自时间，不据此增加会话，也不把同行自动认定为已认证同一帧 |
| 跨设备对齐 | 胸带相对轴和相机Unix轴不同；session_start无时区标记，长度也不同。未验证偏移，不能把两路起点直接对齐或跨设备套用屏息标签 |
| 标签 | 作者把主动屏息期间参考RR设为0，再用最长零段等规则重建协议阶段；IsApnea是设备自动输出，二者均非人工临床呼吸事件 |
| 标签端点 | 全24个屏息阶段的起止等于最长零RR段首、末样本时间。末点与半开区间右边界相差一个0.064秒采样；原值保留，不擅自改标签 |
| 缺项 | 无目标气流、独立腹带和SpO2，无人工睡眠分期与临床事件；不能计算整夜AHI ACC |

可用于胸带/深度传感器读取、呼吸运动及主动屏息研究。临床监督窗口不适用，严格准入、旧1475条修复和新TimeBase推理均为0。24会话、12人、72信号文件分别统计；不是72个独立sample。

```python
from dataset.scripts.agh_native_reader import read_signal, read_protocol
b = read_signal('data/RR_Belt_S06_Tof_20260505.csv')
c = read_signal('data/RR_Tof_S06_20260505.csv')
p = read_protocol('data/03_protocol-phases.csv', 'S06', 'tof')
# b和c保留各自时钟；p仅为胸带轴上的派生协议阶段。
```

原件按[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)保留，内容未改；上述作者、数据DOI及作者[原说明](data/00_readme.txt)共同提供归属信息。[原件清单](PAYLOADS.json) · [完整审计](../../catalog/two_tier/round029/AGH_full_native_audit.json) · [先行三会话审计](../../catalog/two_tier/round029/AGH_pilot_native_audit.json) · [读取器](../../scripts/agh_native_reader.py) · [来源身份](metadata.json)
'''}
    resp='DC-2cab17f231dd';rb=REPO/'dataset/partially_compatible'/resp
    receipt=json.loads((out/'RESPDB_README_RECEIPT.json').read_text('utf8'));src=REPO/receipt['cache_path'];assert sha(src)==receipt['sha256']
    dest=rb/'documentation/source_README.md';dest.parent.mkdir(parents=True,exist_ok=True)
    if not dest.exists():os.link(src,dest)
    dump(rb/'SOURCE_DOCUMENTS.json',{'source':resp,'files':[{'path':dest.relative_to(REPO).as_posix(),**receipt}],
                                  'raw_signal_files_acquired':0})
    reviews[resp]={'entry_kind':'reviewed_source','reason_labels':['官方说明已核，613.5MB数据库超当前保留空间预算；无实际波形入库，元数据CC BY与README MIT范围需区分'],
      'latest_review':{'date':'2026-12-07','round':'catalog/two_tier/round029','evidence':['RESPDB_STORAGE_GATE.json'],'strict_training_nights_added':0},
      'readme_markdown':'''# RespDB — 放疗胸壁运动，原数据库待取得

**部分符合／来源与说明已核：已取得官方README并校验MD5，尚未下载数据库或任何实际波形。作者公布的数量不计本库已取得sample。**

[汉堡大学官方仓库](https://doi.org/10.25592/uhhfdm.17691)，Wimmert、Madesta、Gauer、Werner；[研究论文](https://doi.org/10.1002/mp.17038)。Varian RPM红外相机跟踪胸壁标记块，发布单轴位移。应用为放疗前CT、CBCT和剂量递送，不是自然睡眠PSG；没有目标四通道或人工睡眠事件证据。

| 项目 | 目前证据范围 |
|---|---|
| 作者公布规模 | 2,510条信号、419人；按人员划分的训练/验证/测试表使用2,502条、416人，作者明确剔除8条损坏信号。未通过实际数据库复核这些数字 |
| 采样 | 官方说明CT为25Hz，CBCT/剂量递送为66Hz；原始时间轴、实际采样与损坏机制未核 |
| 文件 | open_access_rpm_signals_master.db，613,515,264字节；官方MD5已记清单，本地未取得，因此不能写成哈希通过 |
| 当前阻碍 | C盘可用空间不足以下载后仍保留至少1GiB；D盘也不足。停止大型传输，继续其他小型来源，并保留可恢复入口 |
| 许可 | 平台元数据CC BY 4.0；作者README又链接MIT。保留两项原证据，未把代码或文档许可自动扩大为整个数据库的唯一许可 |

下一步在存储条件满足后，先按固定首/中/末记录核表结构、人员分组和实际位移，特别检查作者排除的8条记录能否提供真实采集异常证据。当前原始记录、临床监督窗口、严格准入和新模型推理均为0。

[官方原说明](documentation/source_README.md) · [说明文件身份](SOURCE_DOCUMENTS.json) · [空间与范围证据](../../catalog/two_tier/round029/RESPDB_STORAGE_GATE.json) · [官方文件清单](../../catalog/two_tier/round029/RESPDB_file_bucket.json) · [来源身份](metadata.json)
'''}
    clinical='VITALSENSE_CLINICAL_ANNOUNCED'
    reviews[clinical]={'entry_kind':'reviewed_source','reason_labels':['作者仅预告15人临床队列；Figshare入口尚未公布，无原始文件可验证'],
      'latest_review':{'date':'2026-12-07','round':'catalog/two_tier/round029','evidence':['VITALSENSE_SOURCE_IDENTITY.json'],'strict_training_nights_added':0},
      'readme_markdown':'''# VitalSense cardiovascular inpatient cohort — 尚未发布

**部分符合／预告线索：没有下载到数据，也不增加人员或原始记录数。**

[作者临床队列说明](https://github.com/Rc-W024/VS_DATASET/blob/main/PATIENT.md)报告15名心血管住院者、多次10分钟观察，拟发布约87GB雷达与参考记录。但Figshare位置仍标为“COMING SOON”，研究处于审稿阶段，没有DOI或可下载原件入口。作者提到运动/说话等条件，尚无文件可核其具体标注与时间轴。

同仓库的健康人数据已作为[既有来源](../DC-99f0ff27f77f/README.md)收录，IEEE DOI和CORA备用入口是同源，不重复计数。不能把健康人数据的CC0许可或GitHub代码MIT许可当作尚未发布临床原件的许可。

等待作者公开实际入口；不联系作者、不绕过访问条件、不反复尝试不存在的下载。四通道、人工睡眠事件、人员重叠、原始波形与模型可用性均未核。严格准入和新模型推理为0。

[官方声明与来源去重证据](../../catalog/two_tier/round029/VITALSENSE_SOURCE_IDENTITY.json) · [来源身份](metadata.json)
'''}
    if '[2026年作者来源关联核查]' not in reviews['DC-99f0ff27f77f']['readme_markdown']:
        reviews['DC-99f0ff27f77f']['readme_markdown']+='\n[2026年作者来源关联核查](../../catalog/two_tier/round029/VITALSENSE_SOURCE_IDENTITY.json)：论文DOI、IEEE入口与CORA为同一健康队列；新临床队列仍未发布。\n'
    rr=json.loads((cat/'round028/PUBLIC_BODY_READBACK.json').read_text('utf8'));assert len(rr['files'])==3 and all(x['matches_local_verified_original'] for x in rr['files'])
    p=REPO/'dataset/partially_compatible/VITALDB/PAYLOADS.json';pm=json.loads(p.read_text('utf8'))
    pm['remote_body_verification']='Three selected complete files anonymously read back at08ac5491 and SHA256 matched; round028/PUBLIC_BODY_READBACK.json. Remaining five not reread by this receipt.';dump(p,pm)
    reviews['VITALDB']['readme_markdown']+='\n[公开文件体核验](../../catalog/two_tier/round028/PUBLIC_BODY_READBACK.json)：固定提交08ac5491的3个完整代表文件SHA256通过；范围不扩大为全部8个。\n'
    dump(cat/'source_reviews.json',reviews)
    p=cat/'ADDITIONAL_SOURCES.jsonl';rows=[json.loads(l) for l in p.read_text('utf8').splitlines() if l]
    if not any(x['dataset_id']==clinical for x in rows):rows.append({'dataset_id':clinical,'record_id':clinical,
        'title':'VitalSense cardiovascular inpatient cohort — author announcement, files not released',
        'source_url':'https://github.com/Rc-W024/VS_DATASET/blob/main/PATIENT.md','license':None,
        'status':'HOLD_AUTHOR_RELEASE_COMING_SOON','checked_date':'2026-12-07'})
    p.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows),encoding='utf8')
    summary={'date':'2026-12-07','status':'CHECKPOINT_COMPLETE_CONTINUE_COLLECTION',
        'existing_source_cards_restored_with_actual_signals':1,'new_source_cards_metadata_only':1,
        'new_original_partial_sessions_acquired':24,'new_unique_participants_within_source':12,
        'fixed_pilot_sessions_included_not_extra':3,'pilot_signal_files':8,'full_signal_files':72,
        'published_original_files':77,'payload_bytes':sum(x['bytes'] for x in payload),
        'RespDB_actual_waveform_records_acquired':0,'unreleased_clinical_actual_records_acquired':0,
        'existing_1475_repairs':0,'strict_training_nights_added':0,'new_TimeBase_evaluations':0,
        'next_round':'round030/WORKLIST.json'};dump(out/'SUMMARY.json',summary)
    (out/'README.md').write_text('''# 第29轮：恢复AGH全量部分模态，明确未下载与未发布来源

固定3会话核查后扩展到AGH完整12人/24会话，共72信号CSV及5说明文件，全部官方MD5和独立数值核查通过。胸带电阻和ToF距离保留原值；RGB算法版本不计新会话，派生屏息/设备标志不计人工睡眠事件，跨设备时间偏移未认证。

RespDB只取得说明，数据库因当前可用空间不足暂缓；作者报告8条损坏记录值得后续核查，目前不是已取得波形。120GHz健康雷达的新论文入口与既有来源同源，另15人临床队列仍未发布。前轮VitalDB3份完整公开文件回读通过。

[AGH说明](../../../partially_compatible/DC-a8b925363e18/README.md) · [RespDB说明](../../../partially_compatible/DC-2cab17f231dd/README.md) · [分类计数](SUMMARY.json) · [下一轮](../round030/WORKLIST.json)
''',encoding='utf8')
    w=json.loads((out/'WORKLIST.json').read_text('utf8'));w['status']='CHECKPOINT_COMPLETE_ADVANCE'
    w['tasks'][0]['status']=a['status'];w['tasks'][1]['status']='HOLD_CONTAINER_STORAGE_BUDGET';w['tasks'][2]['status']='CONTINUED_ROUND030';dump(out/'WORKLIST.json',w)
    tasks=[{'priority':1,'source':'DC-99f0ff27f77f','status':'EXISTING_PILOT_REUSE_AND_SMALL_RELEASE_EXPANSION',
            'action':'Official CORA v1.3 and CC0 rechecked; reuse prior6pairedconditions/3people and verify unchanged MD5 before downloading remaining21people/42conditions. Preserve native clocks and PPG versus SpO2 distinction.'},
           {'priority':2,'source':'DC-2cab17f231dd','status':'HOLD_STORAGE_UNTIL_AVAILABLE',
            'action':'Keep613.5MB database pending; do not repeat transfers while free-space guard fails.'},
           {'priority':3,'source':'PRIMARY_ACQUISITION_SEARCH','status':'RUNNING',
            'action':'Search primary human respiratory waveform releases and differing sensors; same-source versions and unreleased clinical cohorts do not increase record count.'}]
    dump(cat/'round030/WORKLIST.json',{'status':'RUNNING','batch_completion_is_not_stop':True,'tasks':tasks})
    root.update(latest_completed_round='round029/SUMMARY.json',latest_checkpoint='round029/SUMMARY.json',current_round='round030/WORKLIST.json',next_batch=tasks);dump(cat/'WORKLIST.json',root)
    print(json.dumps(summary),flush=True)


if __name__=='__main__':main()
