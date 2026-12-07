"""Stage licensed aeration originals and retain the exact measurement limitations."""
import json,os,shutil
from stage_two_tier_payloads import REPO,dump,sha


def main():
    cat=REPO/'dataset/catalog/two_tier';out=cat/'round024';key='AERATION_2024'
    audit=json.loads((out/'AERATION_native_audit.json').read_text('utf8'))
    follow=json.loads((out/'AERATION_raw_clock_and_RR_audit.json').read_text('utf8'))
    assert audit['status']=='COMPLETE_FIXED3_PARTIAL_ONLY' and follow['status']=='COMPLETE_RAW_CLOCK_AND_RR_ATTRIBUTION'
    files=[]
    for name in ['AERATION_download_manifest.json','AERATION_clock_followup_download_manifest.json']:
        m=json.loads((out/name).read_text('utf8'));assert not m['errors'];files+=m['files']
    assert len(files)==17
    license_file=REPO/next(f['cache_path'] for f in files if f['path']=='LICENSE.txt')
    assert license_file.read_text().startswith('Creative Commons Attribution 4.0 International Public License')
    base=REPO/'dataset/partially_compatible'/key;payload=[]
    for f in files:
        src=REPO/f['cache_path'];assert src.stat().st_size==f['bytes'] and sha(src)==f['sha256']
        dst=base/'data'/f['path'];dst.resolve().relative_to((base/'data').resolve());dst.parent.mkdir(parents=True,exist_ok=True)
        if not dst.exists():os.link(src,dst)
        assert sha(dst)==f['sha256']
        payload.append({'path':dst.relative_to(REPO).as_posix(),'bytes':f['bytes'],'sha256':f['sha256'],
                        'source_url':f['source_url'],'storage':'git_lfs','local_body_verified':True,'official_sha256_verified':True})
    dump(base/'PAYLOADS.json',{'source':key,'files':payload,'files_count':len(payload),'bytes':sum(f['bytes'] for f in payload),
         'license':'CC-BY-4.0','unique_fixed_pilot_trials':3,'pilot_people':3,
         'raw_calibrated_processed_and_followup_views_not_counted_as_new_trials':True,
         'remote_body_verification':'PENDING_PUSH_AND_PUBLIC_BODY_READBACK'})
    (base/'.gitattributes').write_text('data/** filter=lfs diff=lfs merge=lfs -text\n',encoding='ascii')
    reviews=json.loads((cat/'source_reviews.json').read_text('utf8'))
    reviews[key]={'entry_kind':'adapted_or_downloaded_dataset',
        'reason_labels':['3人3试验压力/气流试读及原始设备回查；分离补零、非均匀时钟与错误RR列，缺目标四路与睡眠事件'],
        'latest_review':{'date':'2026-12-07','round':'catalog/two_tier/round024','evidence':['AERATION_native_audit.json','AERATION_raw_clock_and_RR_audit.json'],
                        'strict_training_nights_added':0,'full_training_dedup_completed':False},
        'readme_markdown':'''# AERATION 2024 — pressure, airflow and independently clocked devices

**部分符合：完成固定3人3次试验的原始压力／校准压力／处理后多设备表核查，并回查对应设备原件。17个原始发布文件共100,535,976字节，按CC BY 4.0保留在本目录。不是17条独立记录，也不是3个睡眠夜。**

[PhysioNet官方发布](https://physionet.org/content/respiratory-heartrate-dataset/1.0.0/) · [数据DOI](https://doi.org/10.13026/e4dt-f689) · [数据论文](https://doi.org/10.1016/j.dib.2024.110386)。Ella F. S. Guy、Isaac L. Flett、Jaimey A. Clifton等在新西兰Canterbury采集20名成人清醒坐位CPAP/PEEP、主动屏气和用力呼气试验，每人3次。采用面罩、Venturi压差流量装置、Dräger PulmoVista 500 EIT、自制ECG/PPG和Garmin心率带。

| 项目 | 本次文件证据 |
|---|---|
| 固定选择 | 全部60个处理表按受试者编号和试验名排序，取首／中／末：1号FEM、10号PEEP_BH、20号PEEP_BH；未取得全部20人的数据 |
| 下载 | 3套ADC原表、校准压力表、处理后表共9个CSV；额外4个同批人员设备原件用于回查，另有2份作者代码、README和许可。17文件均核官方SHA256 |
| 原始压力 | 同一试验的三种发布形式只计1条。ADC→cmH2O校准和Venturi压差→L/s计算与作者公式逐点一致；没有执行作者脚本 |
| 实际有效采集区间 | 原始压力采集跨度58.522、348.520、348.527秒，共755.569秒；文件预分配尾部不计采集时长 |
| 原件中的填充 | 原始ADC表尾部138、98、98行是作者预分配零值，时间变成约−1.48秒；处理后表又把短通道补零至最长通道行数。这些不是已证实的设备掉线或ADC削顶 |
| 时间轴 | 压力名义100Hz，但三条采集区间分别有2、14、57次重复时间戳；最大步长34、114、383ms。保留原时钟，不用等间隔100Hz替换 |
| 多设备 | 压力/气流、EIT总体充气、ECG、PPG、心率带各有时间列；表中同一行不代表同一时刻。PPG不是SpO2，心率带不是胸腹呼吸带 |
| 确认的原始间隔 | 20号ECG/PPG分别有35.508/35.667秒原始时间间隔，处理表完整片段与原始设备文件逐值一致；间隔跨350秒试验边界，末端包含一个380.637秒点，不能声称试验内部发生35秒传感器故障 |
| 确认的错误列 | 10号、20号处理表的HRB RR Interval列实际为原始行号，作者代码第233行也如此赋值。原始rr_ms另有其值；读取器标记该列不可作真实RR间期，不静默替换 |
| 其他边界 | 10号心率带时间从−815.952秒开始；原始心率带使用无日期的12小时式时间文本，压力使用24小时式。当前不自动平移，也不宣称独立硬件同步已核实 |
| 标注 | Inspiratory Indicies是算法呼吸索引，主动屏气是实验任务，没有人工睡眠apnea/hypopnea；临床监督窗口0 |
| 去重 | 同批ADC/校准/处理表及回查文件均合并到原试验；三条同模态整段值未发现精确重复。与其他Canterbury试验的人群重叠及完整训练集去重尚未排除 |

此来源可以研究压力/流量转换、不同设备时间轴及读取阶段的填充识别。没有TimeBase要求的四个目标实测通道和人工睡眠事件，严格准入0、新推理0。原始值与表结构都保留，读取器同时返回带明确填充标记的各模态视图，不把导出补零变成质量标签。

```python
from dataset.scripts.aeration_native_reader import read_pressure, read_processed, read_raw_device
raw = read_pressure('data/PQ_rawData/Subject20_PEEP_BH_raw.csv')
t = raw['acquired_time_seconds']  # 原件时钟，含重复时间点
r = read_processed('data/Processed_Dataset/ProcessedData_Subject20_PEEP_BH.csv')
flow = r['modalities']['pressure_flow']  # 单独time_seconds，不按总表行号对齐
# r['source_matrix']保留原表；临床事件标签为None，错误RR列有明确标志。
```

[文件与官方哈希](PAYLOADS.json) · [原始许可](data/LICENSE.txt) · [逐记录审计](../../catalog/two_tier/round024/AERATION_native_audit.json) · [原设备时间/RR回查](../../catalog/two_tier/round024/AERATION_raw_clock_and_RR_audit.json) · [读取器](../../scripts/aeration_native_reader.py) · [来源身份](metadata.json)
'''}
    dump(cat/'source_reviews.json',reviews)
    p=cat/'ADDITIONAL_SOURCES.jsonl';rows=[json.loads(l) for l in p.read_text('utf8').splitlines() if l]
    if not any(r['dataset_id']==key for r in rows):rows.append({'dataset_id':key,'record_id':key,
       'title':'Respiratory and heart rate monitoring dataset from aeration study',
       'source_url':'https://physionet.org/content/respiratory-heartrate-dataset/1.0.0/',
       'status':'FIXED3_NATIVE_PILOT_PARTIAL_ONLY','license':'CC-BY-4.0','checked_date':'2026-12-07'})
    p.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf8')
    summary={'date':'2026-12-07','status':'CHECKPOINT_COMPLETE_CONTINUE_COLLECTION','batch_completion_is_not_stop':True,
       'new_source_cards':1,'new_sources_with_original_pilot':1,'native_trial_records':3,'pilot_participants':3,
       'original_files_acquired':17,'bytes_acquired':sum(f['bytes'] for f in files),
       'native_pressure_acquired_span_seconds':sum(r['raw_pressure_clock']['span_seconds'] for r in audit['records']),
       'raw_device_followup_files_not_new_people':4,'existing_bistable_source_not_redownloaded':True,
       'archival_restorations':0,'existing_1475_repairs':0,'strict_training_nights_added':0,
       'clinical_supervision_windows_added':0,'new_TimeBase_evaluations':0,'next_round':'round025/WORKLIST.json'}
    dump(out/'SUMMARY.json',summary)
    (out/'README.md').write_text('''# 第24轮：压力/气流与多设备时间轴

新来源AERATION完成3人3试验固定试读，17份原件逐一核官方SHA256。原始ADC校准及气流公式验证通过；分开标注原件预分配尾部、处理表补零、非均匀时钟，以及错误写成行号的RR列。20号的ECG/PPG间隔在原件中也存在，但跨试验边界，原因不能断言为硬件故障。

论文搜索再次命中库内Bistable热敏数据，未重复下载。严格新增、旧1475修复和模型推理均为0。随后恢复曾因缺少睡眠事件而排除的PEEP来源，先复用旧原件再试读。

[来源README](../../../partially_compatible/AERATION_2024/README.md) · [分类统计](SUMMARY.json) · [已有热敏来源去重](NECKER_EXISTING_SOURCE_IDENTITY.json) · [下一队列](../round025/WORKLIST.json)
''',encoding='utf8')
    w=json.loads((out/'WORKLIST.json').read_text('utf8'));w['status']='CHECKPOINT_COMPLETE_ADVANCE';w['tasks'][0]['status']='COMPLETE_FIXED3_AND_RAW_DEVICE_ATTRIBUTION';w['tasks'][1]['status']='CONTINUED_ROUND025';dump(out/'WORKLIST.json',w)
    tasks=[{'priority':1,'source':'PHYSIONET_PEEP_RESPIRATORY','status':'EXISTING_COMPLETE_SUBJECT01_LOCATED',
            'action':'Reuse old official-hash-verified Subject01; fixed first/lower-middle/last among80, inspect raw and processed clocks, restore excluded source as partial with README.'},
           {'priority':2,'source':'PRIMARY_ACQUISITION_SEARCH','status':'RUNNING',
            'action':'Continue beyond GitHub for measured airflow/pressure/respiration and acquisition-quality conditions; dedup DOI and known release before download.'},
           {'priority':3,'source':'AERATION_2024','status':'PILOT_VERIFIED_EXPANSION_DEFERRED',
            'action':'Retain complete pilot and device attribution; expansion requires a specific new acquisition condition and enough storage including LFS peak, not merely additional file counts.'}]
    dump(cat/'round025/WORKLIST.json',{'status':'RUNNING','batch_completion_is_not_stop':True,'tasks':tasks})
    root=json.loads((cat/'WORKLIST.json').read_text('utf8'));root.update(latest_completed_round='round024/SUMMARY.json',latest_checkpoint='round024/SUMMARY.json',current_round='round025/WORKLIST.json',next_batch=tasks);dump(cat/'WORKLIST.json',root)
    print(json.dumps(summary),flush=True)


if __name__=='__main__':main()
