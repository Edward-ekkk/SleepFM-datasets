"""Restore the PEEP source under the broader partial-modality policy."""
import json,os
from stage_two_tier_payloads import REPO,dump,sha


def main():
    cat=REPO/'dataset/catalog/two_tier';out=cat/'round025';key='PHYSIONET_PEEP_RESPIRATORY'
    a=json.loads((out/'PEEP_native_audit.json').read_text('utf8'));assert a['status']=='COMPLETE_FIXED3_PARTIAL_ONLY'
    manifest=json.loads((out/'PEEP_download_manifest.json').read_text('utf8'));assert len(manifest['files'])==14 and not manifest['errors']
    license_item=next(f for f in manifest['files'] if f['path']=='LICENSE.txt')
    assert (REPO/license_item['cache_path']).read_text().startswith('Creative Commons Attribution 4.0 International Public License')
    base=REPO/'dataset/partially_compatible'/key;payload=[]
    for f in manifest['files']:
        src=REPO/f['cache_path'];assert sha(src)==f['sha256'] and src.stat().st_size==f['bytes']
        dst=base/'data'/f['path'];dst.resolve().relative_to((base/'data').resolve());dst.parent.mkdir(parents=True,exist_ok=True)
        if not dst.exists():os.link(src,dst)
        assert sha(dst)==f['sha256']
        payload.append({'path':dst.relative_to(REPO).as_posix(),'bytes':f['bytes'],'sha256':f['sha256'],
                        'source_url':f['source_url'],'storage':'git_lfs','official_sha256_verified':True,'local_body_verified':True})
    dump(base/'PAYLOADS.json',{'source':key,'files':payload,'files_count':len(payload),'bytes':sum(f['bytes'] for f in payload),
        'license':'CC-BY-4.0','pilot_participant_records':3,'existing_record_restored':1,'new_participant_records':2,
        'remote_body_verification':'PENDING_PUSH_AND_PUBLIC_BODY_READBACK'})
    (base/'.gitattributes').write_text('data/** filter=lfs diff=lfs merge=lfs -text\n',encoding='ascii')
    reviews=json.loads((cat/'source_reviews.json').read_text('utf8'))
    reviews[key]={'entry_kind':'adapted_or_downloaded_dataset',
      'reason_labels':['历史排除来源恢复：3条压力/流量/胸腹围记录已核，1旧2新；缺SpO2与睡眠事件，处理时间轴为作者重建'],
      'latest_review':{'date':'2026-12-07','round':'catalog/two_tier/round025','evidence':['PEEP_native_audit.json','PEEP_EXISTING_RECORD_RESTORATION.json'],
                      'strict_training_nights_added':0,'full_training_dedup_completed':False},
      'readme_markdown':'''# PEEP expiratory occlusion — pressure, flow and chest/abdomen circumference

**部分符合：恢复此前因缺SpO2和人工睡眠事件而排除的来源。已核固定1、40、80号三人的3条记录；1号复用旧原件，真正新增原始参与者记录为2条。不能把9个波形CSV、呼吸索引或不同发布形式累计成9条记录。**

[PhysioNet](https://physionet.org/content/respiratory-dataset/1.0.0/) · [数据DOI](https://doi.org/10.13026/d767-e709) · [论文](https://doi.org/10.1016/j.dib.2023.109874)。Ella F. S. Guy等在Canterbury对80名成人进行清醒坐位CPAP/PEEP和快速呼气阻断试验，记录Venturi压力/流量、机械卷尺式胸腹围和EIT充气信号。实验阻断不是睡眠呼吸暂停诊断。

| 项目 | 固定三条核查 |
|---|---|
| 原件范围 | 3套ADC/编码器原表、校准单位表、处理后表，共9个CSV；另3份作者代码、README和许可，共14文件89,321,338字节，均与官方SHA256一致；其他77人的文件未下载 |
| 旧件复用 | 1号旧处理表13,175,069字节与当前官方哈希相同，从已有D盘档案复用，没有重新下载；新增的是40号和80号记录以及试读所需的其他发布形式 |
| 真实通道 | 压力、吸/呼气压差、胸腹围编码器；由压差计算流量、编码器计算围长。胸腹运动是机械卷尺测量，不是RIP；没有SpO2 |
| 原始采集跨度 | 1/40/80号分别1198.517、1198.520、1198.521秒，约20分钟/人；没有睡眠时长或整夜AHI依据 |
| 数值/单位转换 | 9个CSV全数组与独立CSV解析一致；ADC→压力、编码器→围长、作者偏置校正后的Venturi气流计算均验证通过；未执行作者脚本 |
| 原始时间 | 有31、0、23次重复时间点；最大步长34、20、66ms，均保留。尾部120、124、119行是未写入的预分配区，不是采集掉线；采集区未发现0/16383压力ADC端点 |
| 处理后时间 | 作者用100Hz重建轴，再做EIT对齐及裁剪；三条处理表分别裁去前43、64、73个原样本，压力和胸腹围与剩余原表逐值相同 |
| 时间差 | 去除起点偏移后，原时钟与重建时钟的最大偏差约0.268、0.231、0.271秒；处理表规则采样不能证明原始采集无抖动 |
| EIT | 这里只取得处理后的总体充气信号，51,000、50,200、50,150点；50Hz单独时间轴，表尾补零不计真实信号。原始EIT二进制未下载，不宣称重新核过硬件同步 |
| 标签/单位边界 | Inspiratory Indicies为算法生成的呼吸索引，不是人工睡眠事件。胸部深度/宽度列头写mm而作者代码注释写cm，保留原值并标记单位冲突，不自动改倍率 |
| 去重 | 同人ADC/校准/处理版本合并计数，3条五路原始数值整体哈希无精确重复；与其他Canterbury队列的人员交集及完整训练集去重未解决 |

可以用于气流与胸腹机械传感器差异、原始时钟和作者导出流程研究。缺少完整目标四路和人工睡眠事件，当前不能直接用于TimeBase既定监督训练。严格准入、旧1475条修复、新模型推理均为0。

```python
from dataset.scripts.peep_native_reader import read_native, read_processed
r = read_native('data/PQ_rawData/Subject40_raw.csv')
t = r['acquired_time_seconds']  # 保留原始时钟；source_matrix保留预分配尾部
p = read_processed('data/Processed_Dataset/ProcessedData_Subject40.csv')
# p的100Hz轴为作者生成，EIT另有时间列；不能把算法吸气索引当作临床事件。
```

原件采用CC BY 4.0，保留作者README、许可及未修改文件。[原件清单](PAYLOADS.json) · [许可](data/LICENSE.txt) · [逐记录审计](../../catalog/two_tier/round025/PEEP_native_audit.json) · [旧文件复用](../../catalog/two_tier/round025/PEEP_EXISTING_RECORD_RESTORATION.json) · [读取器](../../scripts/peep_native_reader.py) · [历史排除证据](metadata.json)
'''}
    # Bind the already-published AERATION selected full-body checks without claiming all 17 were reread.
    receipt=cat/'round024/PUBLIC_BODY_READBACK.json';readback=json.loads(receipt.read_text('utf8'));assert len(readback['files'])==3 and all(f['matches_local_verified_original'] for f in readback['files'])
    ap=REPO/'dataset/partially_compatible/AERATION_2024/PAYLOADS.json';am=json.loads(ap.read_text('utf8'))
    am['remote_body_verification']='Three selected complete files anonymously read back at b8fa472e and SHA256 matched; see round024/PUBLIC_BODY_READBACK.json. Other files not independently reread in this receipt.';dump(ap,am)
    if '[公开文件体回读]' not in reviews['AERATION_2024']['readme_markdown']:
        reviews['AERATION_2024']['readme_markdown']+='\n[公开文件体回读](../../catalog/two_tier/round024/PUBLIC_BODY_READBACK.json)：在固定发布提交b8fa472e匿名下载3个完整文件，与官方哈希一致；范围是3个所选文件，不是全17文件的新一轮回读。\n'
    stanford='STANFORD_OLFACTORY_2026';access=json.loads((cat/'round026/STANFORD_OLFACTORY_access.json').read_text('utf8'))
    assert access['status']=='HOLD_PRIMARY_ACCESS'
    reviews[stanford]={'entry_kind':'reviewed_source','reason_labels':['论文说明公开的是17人的预处理呼吸/EEG；原始整段不公开，Stanford原件入口当前TLS失败，尚未下载'],
      'latest_review':{'date':'2026-12-07','round':'catalog/two_tier/round026','evidence':['STANFORD_OLFACTORY_access.json'],'new_raw_records':0},
      'readme_markdown':'''# Stanford olfactory respiration — processed-data lead

**部分符合／待文件核实：目前仅论文和来源入口证据，没有下载到任何参与者原件。17人是作者报告的分析人数，不计本库已取得记录。**

[论文](https://pmc.ncbi.nlm.nih.gov/articles/PMC13751646/) · [Stanford数据DOI](https://doi.org/10.25740/gs394xq8865)。Alisa Y. Hathaway、Todd P. Coleman，2026年PNAS论文，清醒嗅觉任务中的鼻呼吸与EEG。论文说明公开的是预处理呼吸/EEG和派生分析结果，原始EEG及完整连续呼吸未公开，需向作者申请。当前任务不把这些完整原件描述成可直接下载。

论文将数据许可描述为CC BY-NC 4.0，尚未在原文件入口复核；网页工具无法打开，独立直连一次加一次重试均出现TLS EOF，保存[访问回执](../../catalog/two_tier/round026/STANFORD_OLFACTORY_access.json)。这是当前连接失败，不能据此断言来源永久下线或要求资质。暂不重复同一路由。

如取得公开预处理文件，可再核鼻呼吸传感器、片段长度和真实时间字段；目前未核文件格式、实际通道、原始噪声是否保留，也没有人工睡眠事件证据。严格准入、新增原始记录及模型推理均为0。

[来源身份](metadata.json) · [返回目录](../README.md)
'''}
    dump(cat/'source_reviews.json',reviews)
    extra=cat/'ADDITIONAL_SOURCES.jsonl';items=[json.loads(x) for x in extra.read_text('utf8').splitlines() if x]
    if not any(x['dataset_id']==stanford for x in items):items.append({'dataset_id':stanford,'record_id':stanford,
        'title':'Respiratory phase orchestrates human olfactory cortical dynamics — processed release',
        'source_url':'https://doi.org/10.25740/gs394xq8865','status':'HOLD_PRIMARY_ACCESS_PREPROCESSED_ONLY','license':None,'checked_date':'2026-12-07'})
    extra.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in items),encoding='utf8')
    summary={'date':'2026-12-07','status':'CHECKPOINT_COMPLETE_CONTINUE_COLLECTION','batch_completion_is_not_stop':True,
      'previously_excluded_sources_restored_under_partial_policy':1,'new_source_cards':1,
      'fixed_pilot_records':3,'existing_record_restorations':1,'new_participant_records_downloaded':2,
      'native_CSV_files_audited':9,'original_payload_files':14,'original_payload_bytes':sum(f['bytes'] for f in payload),
      'existing_1475_repairs':0,'strict_training_nights_added':0,'clinical_supervision_windows_added':0,'new_TimeBase_evaluations':0,
      'new_Stanford_source_actual_downloaded_records':0,'next_round':'round026/WORKLIST.json'}
    dump(out/'SUMMARY.json',summary)
    (out/'README.md').write_text('''# 第25轮：复用旧件并恢复PEEP部分模态来源

固定1、40、80号3条记录完成原始ADC/胸腹编码器、校准表和处理表的全数组核查。1号复用旧原件，新增原始参与者记录2条。作者重建的100Hz轴与原始采集时钟分开保留；预分配尾部、EIT补零和算法呼吸索引不计临床监督。

新增Stanford论文来源卡，但原件访问失败且整段原始呼吸本就未公开，不增加已下载数。AERATION上轮公开原件的3个完整文件回读通过。下一轮继续BreathMetrics官方样例文件，先分清实测、模拟和派生标注。

[PEEP说明](../../../partially_compatible/PHYSIONET_PEEP_RESPIRATORY/README.md) · [分类统计](SUMMARY.json) · [下一轮](../round026/WORKLIST.json)
''',encoding='utf8')
    w=json.loads((out/'WORKLIST.json').read_text('utf8'));w['status']='CHECKPOINT_COMPLETE_ADVANCE';w['tasks'][0]['status']='COMPLETE_FIXED3_ONE_RESTORED_TWO_NEW';w['tasks'][1]['status']='CONTINUED_ROUND026';dump(out/'WORKLIST.json',w)
    tasks=[{'priority':1,'source':'BREATHMETRICS_SAMPLE','status':'OFFICIAL_SMALL_MAT_ACQUIRED_NUMERIC_AUDIT_PENDING',
            'action':'Inspect actual sample_data.mat, distinguish measured human trace from simulated/rodent examples, verify clock and labels; no assumed dataset license or clinical events.'},
           {'priority':2,'source':'STANFORD_OLFACTORY_2026','status':'HOLD_TLS_EOF_AFTER_ONE_RETRY',
            'action':'Keep paper-level processed-only lead; do not repeat unchanged failing route or claim full-session original data public.'},
           {'priority':3,'source':'PRIMARY_ACQUISITION_SEARCH','status':'RUNNING',
            'action':'Continue primary paper supplements and non-GitHub sources; skip existing DOI identities and unchanged documented access holds before transferring data.'}]
    dump(cat/'round026/WORKLIST.json',{'status':'RUNNING','batch_completion_is_not_stop':True,'tasks':tasks})
    root=json.loads((cat/'WORKLIST.json').read_text('utf8'));root.update(latest_completed_round='round025/SUMMARY.json',latest_checkpoint='round025/SUMMARY.json',current_round='round026/WORKLIST.json',next_batch=tasks);dump(cat/'WORKLIST.json',root)
    print(json.dumps(summary),flush=True)


if __name__=='__main__':main()
