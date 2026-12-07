"""Restore GUARDIAN's complete measured thermal-flow release and advance to clinical radar."""
import json
from stage_two_tier_payloads import REPO,dump,sha

def main():
    cat=REPO/'dataset/catalog/two_tier';out=cat/'round022';key='FIGSHARE_RADAR_9691544'
    a=json.loads((out/'GUARDIAN_full_release_audit.json').read_text('utf8'));assert a['records_numerically_audited']==265 and not a['errors']
    m=json.loads((out/'GUARDIAN_full_download_manifest.json').read_text('utf8'));pilot=json.loads((out/'GUARDIAN_download_manifest.json').read_text('utf8'))
    for f in m['files']+pilot['files']:assert sha(REPO/f['cache_path'])==f['sha256']
    base=REPO/'dataset/partially_compatible'/key
    dump(base/'ORIGINALS_LOCAL_ONLY.json',{'source':key,'files':m['files'],'pilot_extracted_files':pilot['files'],
        'whole_release_member_identity_file':'dataset/catalog/two_tier/round022/GUARDIAN_complete_member_hashes.json',
        'unique_measured_records':265,'unique_source_people':11,'fixed_pilot_included_in_full_release_not_added_again':True,
        'github_raw_body_present':False,'reason':'Official Figshare license fields null; direct public download established, redistribution permission unresolved.'})
    reviews=json.loads((cat/'source_reviews.json').read_text('utf8'))
    reviews[key]={'entry_kind':'adapted_or_downloaded_dataset','reason_labels':['历史排除来源恢复：265段热敏气流与雷达已全点核查；500/2000Hz并存，16段心音长度不同，77段呼吸评级C'],
      'latest_review':{'date':'2026-12-07','round':'catalog/two_tier/round022','evidence':['GUARDIAN_full_release_audit.json','GUARDIAN_quality_table_audit.json'],
          'strict_training_nights_added':0,'full_training_dedup_completed':False},
      'readme_markdown':'''# GUARDIAN phase 0 — measured thermal airflow, radar, ECG and heart sounds

**部分符合：旧目录曾按缺完整PSG排除此来源。现已取得完整作者ZIP，11人的265段记录全部完成六路数值解码核对。包含77段作者评为低质量C的热敏气流，值得用于采集质量研究；不是265名受试者或265个睡眠夜。**

[官方Figshare](https://doi.org/10.6084/m9.figshare.9691544.v1) · [集合](https://doi.org/10.6084/m9.figshare.c.4633958.v1) · [论文](https://doi.org/10.1038/s41597-020-0390-1)。Kilin Shi、Sven Schellenberger等在德国FAU采集24GHz雷达、心电、电子听诊器心音与鼻部被动温敏气流，包含静息、改变位置、说话、运动后和主动屏气等条件。

| 项目 | 全库核查结果 |
|---|---|
| 原件完整性 | 583,572,264字节ZIP与官方MD5一致；265个MAT、265个配对ECG标注CSV及1个评级工作簿共531成员CRC全部通过，保存各成员SHA256；先试读的3段在完整包内哈希完全相同 |
| 数值解码 | 全265段×6路=1590个数组与独立MAT容器/数值解析逐点一致，全部数值有限；不等于没有噪声或故障 |
| 实际通道 | ecg_lead2、ecg_lead3、pcg_audio、radar_I、radar_Q、respiration；最后一项为温敏气流参考。没有SpO2或独立胸腹双带，不构成TimeBase四路 |
| 采样率 | 按文件Fs读取：36段500Hz、229段2000Hz。不能统一套用论文采集系统的2000Hz描述 |
| 时长 | 每段12.082–57.6秒，气流/心电/雷达名义时长合计3.72816小时；这是文件Fs计算的发布数组时长，没有独立逐点硬件时间戳 |
| 不等长 | 16段心音短于同段另外5路，最大相差11.314秒；保存全部原值，不截断其他通道、不补零、不推定缺失发生位置，心音同步需另核 |
| 人工质量评级 | 原表Breathing列有164个A、24个B、77个C，265行与MAT逐条匹配，保留工作表及单元格位置；不使用心音/雷达综合评级代替气流评级 |
| 标签边界 | 配对CSV是R峰和T波末端，不是呼吸事件。10种原始列头均保留；116个CSV共117个零位置值，含非首末行位置，其占位/索引定义未核清，不自动当作有效心搏 |
| 去重 | 六路整段联合哈希及同种信号完整值哈希均未发现精确重复；同人多条件仍按11人分组。跨库裁剪、人员和完整训练集去重未完成 |

作者已同步并裁去部分序列，因此这是作者发布的原件，不等于未处理ADC输出。物理电压/流量标定尚未独立核实，读取器保留原数值。A/B/C是整段主观可辨识质量，不是逐点掉线或削顶真值；主动屏气条件也不是人工睡眠apnea/hypopnea。

可用于热敏气流质量、真实活动条件及读取器稳健性研究。原件许可字段目前为空，完整ZIP留研究缓存，本目录公开证据和读取代码。严格准入、临床监督窗口和新模型推理为0。

```python
import zipfile
from dataset.scripts.guardian_native_reader import read_guardian_bytes
with zipfile.ZipFile('datasets_scidata_vsmdb.zip') as z:
    r = read_guardian_bytes(z.read(member_name), member_name)
# sampling_hz来自该MAT；pcg_alignment_requires_review保留不等长问题。
```

[原件位置与身份](ORIGINALS_LOCAL_ONLY.json) · [265段审计](../../catalog/two_tier/round022/GUARDIAN_full_release_audit.json) · [评级原单元格映射](../../catalog/two_tier/round022/GUARDIAN_quality_table_audit.json) · [ECG零位置复核](../../catalog/two_tier/round022/GUARDIAN_ECG_zero_position_review.json) · [读取器](../../scripts/guardian_native_reader.py) · [来源身份](metadata.json)
'''}
    # Keep existing alias cards, point them to the single already-held cohort.
    three=reviews['THREE_BELT_RESPIRATION']['readme_markdown']
    three=three.replace('51 名接受呼吸检查的患者','51 名接受临床呼吸评估的参与者').replace('分组 0/1 指无症状/患者','分组 0/1 指无症状招募/临床招募')
    if '临床招募不等于确诊疾病' not in three:
        three+='\n补充来源核对（2026-12-07）：[2026论文](https://doi.org/10.1038/s41597-026-08572-7)引用的22101287原包MD5与本库已持有版本一致，未重复下载或新增计数。**临床招募不等于确诊疾病**。概念DOI20597741下的23023871也是同一队列版本，见[旧版本来源卡](../WEARABLE_BELTS_20597741/README.md)。\n'
    reviews['THREE_BELT_RESPIRATION']['readme_markdown']=three
    reviews['WEARABLE_BELTS_20597741']={'entry_kind':'reviewed_source','canonical_source_id':'THREE_BELT_RESPIRATION',
      'reason_labels':['同一概念DOI20597741的版本来源；已持有原件见THREE_BELT_RESPIRATION，不新增队列或104人'],
      'latest_review':{'date':'2026-12-07','round':'catalog/two_tier/round023','evidence':['THREE_BELT_EXISTING_SOURCE_IDENTITY.json'],'new_raw_records':0},
      'readme_markdown':'''# 三种可穿戴呼吸带：版本入口与规范数据目录

**这是已有THREE_BELT_RESPIRATION的版本来源卡，不是新增数据集。**

[实际原件、104工作簿审计与读取器](../THREE_BELT_RESPIRATION/README.md) · [旧核查版本23023871](https://zenodo.org/records/23023871) · [论文指定版本22101287](https://zenodo.org/records/22101287)。二者均属于概念DOI20597741；新检到的2026论文仍引用已持有的22101287，官方包大小及MD5相同，本轮未重复下载。

此前23023871的核查同样发现A_P_23人员ID异常、A_P_39人群列缺失，以及不含气流/SpO2和睡眠呼吸事件。完整历史证据保留在[metadata.json](metadata.json)，版本文件或格式差异不增加独立队列计数。临床招募标签不等于已确诊呼吸疾病。

[本轮身份核对](../../catalog/two_tier/round023/THREE_BELT_EXISTING_SOURCE_IDENTITY.json) · [返回目录](../README.md)
'''}
    reviews['CLINICAL_RADAR_12186516']={'entry_kind':'reviewed_source','reason_labels':['官方原件入口与首包目录已核；健康成人实验含阻抗和干预按钮，固定试读待执行'],
      'latest_review':{'date':'2026-12-07','round':'catalog/two_tier/round022','evidence':['CLINICAL_RADAR_12186516_primary.json','CLINICAL_RADAR_first_archive_inventory.json'],'new_raw_records':0},
      'readme_markdown':'''# GUARDIAN phase 1 — clinical-setting radar and reference sensors

**部分符合／原件试读待执行。当前只核官方发布元数据和首个ZIP目录，下载人数、原始波形数均为0；论文的30人不能计作已取得记录。**

[官方Figshare](https://doi.org/10.6084/m9.figshare.12186516.v2) · [论文](https://doi.org/10.1038/s41597-020-00629-5)。Schellenberger等在Erlangen医院环境对30名健康参与者进行静息、Valsalva、倾斜台及主动屏气实验；“临床环境”不等于患者队列。参考设备为Task Force Monitor，作者说明含ECG、ICG、胸部阻抗、血压及干预按钮。不同参考信号采样率不同，逐搏参数另有不等间隔时间向量。

三个公开ZIP约6GB，本轮仅读取第一个压缩目录（47成员），尚未展开任何受试者波形。后续按固定首/中/末选择完整成员，验证实际采样率、信号、按钮信号和时间轴。主动屏气按钮不作为人工睡眠呼吸事件；没有完整四路或SpO2的文件证据。

此为与phase0相关的后续研究，按论文区分来源，但人员跨期重叠未排除。Figshare许可字段为空，后续原件只进入研究缓存，不能按论文开放许可推断数据可再分发。

[官方元数据](../../catalog/two_tier/round022/CLINICAL_RADAR_12186516_primary.json) · [首包目录](../../catalog/two_tier/round022/CLINICAL_RADAR_first_archive_inventory.json) · [继续队列](../../catalog/two_tier/round023/WORKLIST.json) · [来源身份](metadata.json)
'''}
    dump(cat/'source_reviews.json',reviews)
    p=cat/'ADDITIONAL_SOURCES.jsonl';rows=[json.loads(x) for x in p.read_text('utf8').splitlines() if x]
    if not any(r['dataset_id']=='CLINICAL_RADAR_12186516' for r in rows):rows.append({'dataset_id':'CLINICAL_RADAR_12186516','record_id':'CLINICAL_RADAR_12186516',
       'title':'GUARDIAN phase1 clinically recorded radar vital signs with reference sensors','source_url':'https://doi.org/10.6084/m9.figshare.12186516.v2',
       'status':'NATIVE_PILOT_QUEUED','license':None,'checked_date':'2026-12-07'})
    p.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf8')
    summary={'date':'2026-12-07','status':'CHECKPOINT_COMPLETE_CONTINUE_COLLECTION','batch_completion_is_not_stop':True,
      'new_source_cards':1,'new_raw_source_cards':0,'previously_excluded_sources_with_new_complete_acquisition':1,
      'GUARDIAN_native_records':265,'GUARDIAN_participants':11,'GUARDIAN_nominal_hours':a['nominal_record_hours_with_any_duplicates'],
      'GUARDIAN_six_channel_arrays_verified':1590,'GUARDIAN_author_quality_counts':a['author_breathing_quality_counts'],
      'GUARDIAN_records_with_pcg_length_mismatch':16,'raw_rehosted_files':0,'already_held_three_belt_cohort_not_redownloaded':True,
      'archival_restorations':0,'existing_1475_repairs':0,'strict_training_nights_added':0,'clinical_supervision_windows_added':0,
      'new_TimeBase_evaluations':0,'full_training_dedup_completed':False,'next_round':'round023/WORKLIST.json'}
    dump(out/'SUMMARY.json',summary)
    (out/'README.md').write_text('''# 第22轮：恢复具有人工质量评级的实测热敏气流

GUARDIAN完整原包取得并核官方MD5，265段、11人的1590路数组与独立数值解码一致。作者气流评级164A/24B/77C，36段实际500Hz、229段2000Hz；16段心音较其他通道更短。保留真实不等长和标签零值问题，不改原件。

这是已排除来源的新采集，不是265个睡眠夜。另核临床雷达后续研究的原件入口，固定试读进入下一轮。新检到的104人三带论文归并到已有来源，避免重复下载。严格准入与模型推理仍为0。

[GUARDIAN说明](../../../partially_compatible/FIGSHARE_RADAR_9691544/README.md) · [分类统计](SUMMARY.json) · [下一轮](../round023/WORKLIST.json)
''',encoding='utf8')
    w=json.loads((out/'WORKLIST.json').read_text('utf8'));w['status']='CHECKPOINT_COMPLETE_ADVANCE'
    for t in w['tasks']:t['status']='COMPLETE_FULL265_NUMERIC_AUDIT' if t['source']==key else 'CONTINUED_ROUND023'
    dump(out/'WORKLIST.json',w)
    tasks=[{'priority':1,'source':'CLINICAL_RADAR_12186516','status':'QUEUED_FIXED_PILOT','action':'Inspect all three ZIP inventories, select fixed first/middle/last raw records, then verify measured impedance, button events and separate native clocks; retain licensing hold.'},
           {'priority':2,'source':'THREE_BELT_RESPIRATION','status':'EXISTING_COHORT_CONFIRMED_NO_NEW_DOWNLOAD','action':'Keep canonical and alias README linked; identical paper-cited archive already held, clinical recruitment not confirmed disease.'},
           {'priority':3,'source':'PRIMARY_ACQUISITION_SEARCH','status':'RUNNING','action':'Continue new measured sensor/quality sources beyond GitHub; exclude existing DOI/version identities before any transfer.'}]
    dump(cat/'round023/WORKLIST.json',{'status':'RUNNING','batch_completion_is_not_stop':True,'tasks':tasks})
    root=json.loads((cat/'WORKLIST.json').read_text('utf8'));root.update(latest_completed_round='round022/SUMMARY.json',latest_checkpoint='round022/SUMMARY.json',current_round='round023/WORKLIST.json',next_batch=tasks);dump(cat/'WORKLIST.json',root)
    print(json.dumps(summary))

if __name__=='__main__':main()
