"""Stage two distinct oximetry releases without treating parameters as PSG channels."""
import json,os
from stage_two_tier_payloads import REPO,dump,sha

def main():
    cat=REPO/'dataset/catalog/two_tier';out=cat/'round021'
    oa=json.loads((out/'OSV_native_audit.json').read_text('utf8'));ha=json.loads((out/'HAPP_native_audit.json').read_text('utf8'))
    assert oa['records_audited']==36 and ha['records_audited']==20
    assert oa['all_ASCII_within_one_LSB']
    om=json.loads((out/'OSV_download_manifest.json').read_text('utf8'));hm=json.loads((out/'HAPP_download_manifest.json').read_text('utf8'))
    base=REPO/'dataset/partially_compatible/OSV';base.mkdir(exist_ok=True);files=[]
    for f in om['files']:
        src=REPO/f['cache_path'];assert sha(src)==f['sha256'];dst=base/'data'/f['filename'];dst.parent.mkdir(exist_ok=True)
        if not dst.exists():os.link(src,dst)
        assert sha(dst)==f['sha256'];files.append({**f,'path':dst.relative_to(REPO).as_posix(),'storage':'git_lfs','local_body_verified':True})
    dump(base/'PAYLOADS.json',{'source':'OSV','files':files,'files_count':len(files),'bytes':sum(f['bytes'] for f in files),
         'participants_and_original_published_records':36,'text_and_WFDB_are_same_records':True,'native_acquisition_rate_raw_body_present':False})
    (base/'.gitattributes').write_text('data/** filter=lfs diff=lfs merge=lfs -text\n',encoding='ascii')
    (base/'NOTICE.md').write_text('Pattern Analysis of Oxygen Saturation Variability (OSV), Amar S. Bhogal and Ali R. Mani, UCL Division of Medicine. Source: https://physionet.org/content/osv/1.0.0/ ; DOI https://doi.org/10.13026/C2TH47 . Public release under the Open Data Commons Attribution License v1.0: https://opendatacommons.org/licenses/by/1-0/ . Cite the dataset, original paper https://doi.org/10.3389/fphys.2017.00555 and PhysioNet. Original selected files are unchanged; paired formats describe the same recordings.\n',encoding='utf8')
    base=REPO/'dataset/partially_compatible/HAPP';base.mkdir(exist_ok=True)
    for f in hm['files']:assert sha(REPO/f['cache_path'])==f['sha256']
    dump(base/'ORIGINALS_LOCAL_ONLY.json',{'source':'HAPP','files':hm['files'],'complete_released_parameter_records':20,
         'github_raw_body_present':False,'reason':'Official Figshare license fields are null; public download established, raw redistribution permission not established. Paper license is not substituted for dataset license.'})
    reviews=json.loads((cat/'source_reviews.json').read_text('utf8'))
    reviews['OSV']={'entry_kind':'adapted_or_downloaded_dataset','reason_labels':['36条发布版SpO2全点已核；8条原始文本含230个>100%点，无呼吸波形及临床事件'],
      'latest_review':{'date':'2026-12-07','round':'catalog/two_tier/round021','evidence':['OSV_native_audit.json','OSV_download_manifest.json'],
          'strict_training_nights_added':0,'full_training_dedup_completed':False},
      'readme_markdown':'''# OSV — Pattern Analysis of Oxygen Saturation Variability

**部分符合：36名参与者的36条公开血氧记录已完整取得并逐点核查，约36.079小时。只有SpO2发布波形；WFDB和ASCII为同一记录的格式副本，不计成72条。**

[PhysioNet原始来源](https://physionet.org/content/osv/1.0.0/) · [原始论文](https://doi.org/10.3389/fphys.2017.00555) · [许可与引用](NOTICE.md)。Amar S. Bhogal、Ali R. Mani，UCL。健康成年人静坐采集，原实验包含血氧、脉搏及脐部呼吸带，但此公开库仅发布降采样到1Hz的SpO2，不能从实验设备描述推断其余信号也已取得。论文说明曾替换伪迹，并剔除伪迹超过5%的记录；没有公开逐点替换掩码，不能把发布版当作原始故障真值。

| 项目 | 实际核查 |
|---|---|
| 抽样与扩展 | 固定010217A、140317A、301116B先试读，再扩展到全部36条；文件对应关系由RECORDS及participants.csv核对 |
| 原件 | 36组hea/dat/txt，另有3个索引/参与者文件，共111文件；所有具有官方SHA256条目的文件均一致 |
| 时间轴 | 3587–3648点，按头部1Hz形成名义时轴；没有独立每点采集时间戳，不能据此检验原始硬件丢帧 |
| 解码 | 独立WFDB读取器与自有读取器的全部数字值一致、物理值一致；文本与WFDB最大差约0.00015412个百分点，全部在各自一个量化步以内。不是逐值完全相同，最初半量化步检验不通过的证据保留 |
| 超范围值 | 8条原始ASCII记录共230个值超过100%，最高100.6%；WFDB亦存在，不能用量化差异解释。原因未核实，不静默截断，也不将其认证为具体设备故障 |
| 数字端点 | WFDB的整型端点可能来自文件转换缩放，不等于血氧仪真实削顶；全部36条未见WFDB缺失哨兵 |
| 去重 | 完整ASCII数值哈希无整段重复；多格式归于一条。跨来源局部重叠、人员身份及完整训练集去重未完成 |

超范围记录为080217A、080217B、121216B、210217C、230117B、250117A、250117B、300117A。可用于血氧读取、单位转换及发布数据质量研究；没有气流、胸腹波形或人工呼吸事件，不能直接训练当前四通道模型或计算临床AHI。本次严格准入、临床监督窗口和推理为0。

```python
from dataset.scripts.osv_native_reader import read_osv
r = read_osv('010217A')  # 同目录必须有.hea及.dat
# 血氧物理值和原始整数都保留；不裁掉超范围值，不补造临床标签。
```

[公开原件](PAYLOADS.json) · [36条审计](../../catalog/two_tier/round021/OSV_native_audit.json) · [初始格式差异证据](../../catalog/two_tier/round021/OSV_initial_half_LSB_check.json) · [读取器](../../scripts/osv_native_reader.py) · [来源身份](metadata.json)
'''}
    reviews['HAPP']={'entry_kind':'adapted_or_downloaded_dataset','reason_labels':['20人1Hz参数发布版共44.05小时；呼吸率不是气流波形，作者已填缺失，许可未明不再分发'],
      'latest_review':{'date':'2026-12-07','round':'catalog/two_tier/round021','evidence':['HAPP_native_audit.json','HAPP_figshare_primary.json'],
          'strict_training_nights_added':0,'full_training_dedup_completed':False},
      'readme_markdown':'''# HAPP — High-Altitude Pilot Physiological Monitoring Dataset

**部分符合：固定0609b、0626b、0728b三条先核，再取得全部20人的20个公开参数CSV，44.05小时。呼吸率不是呼吸波形，不能填入气流通道。**

[官方Figshare](https://doi.org/10.6084/m9.figshare.29947679.v1) · [论文](https://doi.org/10.1038/s41597-025-06508-1)。Chunyang Jia、Meng Yang、Chuangang Zhao等开展低压舱飞行模拟任务。论文报告招募30名健康男性，仅20人的有效记录入库；没有取得另外10人的原件，不能把他们计入。

作者使用TE-4000监护系统与Yanpai9500指夹模块，以及面罩内气体监测，生理参数1Hz。官方发布版在有接触缺失时使用前向填充，原始故障点掩码未发布。HAPP与Harespod是不同论文和发布集合，不能把相互引用当作同一数据版本；目前也没有完成二者人员级重叠排除。

| 项目 | 实际核查 |
|---|---|
| 字段 | 高度、时分秒、SpO2、心率、呼吸率、O2/N2/CO2/其他气体浓度；缺少呼吸、独立胸腹及气流波形 |
| 时间 | 每条6220–10436行，时分秒连续增加1秒，20条无逆序/存储间隙；上午小时允许单个数字。原字符串保留，不推造日期或时区 |
| 完整性 | 20个完整文件与官方MD5一致，并保存SHA256；两种解析的全部8个数值参数及时间一致，数值均有限 |
| 血氧范围 | 70–100%；连续存储时轴不能证明原始采集无掉线，因为作者已填补缺失 |
| 标签 | 高度与气体环境参数，不是人工apnea/hypopnea起止或睡眠分期 |
| 去重 | 20条完整数值数组无精确重复；固定三条属于这20条，未另计。尚未完成跨库裁剪、人员及训练集去重 |
| 许可 | Figshare许可字段为空，原件只保留在研究缓存；不以论文许可替代数据再分发许可 |

可用于不同氧环境下血氧数值及参数分布研究，不能认证原始掉线机制或直接用于当前四通道TimeBase。严格训练夜、临床监督窗口、新推理均为0。

```python
from dataset.scripts.happ_release_reader import read_happ
r = read_happ('0609b.csv')
# parameters['Respiratory rate']为呼吸率；不把它重命名成气流。
```

[本地原件清单](ORIGINALS_LOCAL_ONLY.json) · [20条审计](../../catalog/two_tier/round021/HAPP_native_audit.json) · [固定三条证据](../../catalog/two_tier/round021/HAPP_fixed_pilot_audit.json) · [读取器](../../scripts/happ_release_reader.py) · [来源身份](metadata.json)
'''}
    dump(cat/'source_reviews.json',reviews)
    p=cat/'ADDITIONAL_SOURCES.jsonl';rows=[json.loads(l) for l in p.read_text('utf8').splitlines() if l]
    for key,title,url,lic in [('OSV','Pattern Analysis of Oxygen Saturation Variability','https://physionet.org/content/osv/1.0.0/','ODC-By-1.0'),
         ('HAPP','High-Altitude Pilot Physiological Monitoring Dataset','https://doi.org/10.6084/m9.figshare.29947679.v1',None)]:
        if not any(r['dataset_id']==key for r in rows):rows.append({'dataset_id':key,'record_id':key,'title':title,'source_url':url,
            'status':'COMPLETE_PUBLISHED_RELEASE_AUDITED_PARTIAL_ONLY','license':lic,'checked_date':'2026-12-07'})
    p.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf8')
    summary={'date':'2026-12-07','status':'CHECKPOINT_COMPLETE_CONTINUE_COLLECTION','batch_completion_is_not_stop':True,
       'new_source_cards':2,'sources_with_new_original_acquisition':2,'OSV_published_oximetry_records':36,
       'OSV_nominal_hours':sum(r['nominal_duration_seconds'] for r in oa['records'])/3600,
       'OSV_original_ASCII_records_with_out_of_range_values':sum(r['ASCII_outside0to100']>0 for r in oa['records']),
       'OSV_original_ASCII_out_of_range_points':sum(r['ASCII_outside0to100'] for r in oa['records']),
       'HAPP_published_parameter_records':20,'HAPP_nominal_hours':sum(r['samples'] for r in ha['records'])/3600,
       'HAPP_raw_rehosted_files':0,'archival_restorations':0,'existing_1475_repairs':0,'strict_training_nights_added':0,
       'clinical_supervision_windows_added':0,'new_TimeBase_evaluations':0,'full_training_dedup_completed':False,'next_round':'round022/WORKLIST.json'}
    dump(out/'SUMMARY.json',summary)
    (out/'README.md').write_text('''# 第21轮：两类血氧发布数据及真实读取边界

OSV全36条、36.079小时发布版血氧完成独立WFDB及ASCII对照。8条原始文本有230个超过100%的值，最高100.6%，与格式量化差异分开记录。HAPP全20条、44.05小时参数CSV完成核查；呼吸率不能替代呼吸波形，作者前向填充后的连续时轴不能证明原始无掉线。

两来源均归部分符合；56条是不同类型的公开实验记录，不是56个事件监督睡眠夜。临床监督和严格准入仍为0。HAPP许可字段为空，原件留研究缓存；OSV依官方ODC-By许可归档。

[OSV说明](../../../partially_compatible/OSV/README.md) · [HAPP说明](../../../partially_compatible/HAPP/README.md) · [分类统计](SUMMARY.json) · [继续队列](../round022/WORKLIST.json)
''',encoding='utf8')
    w=json.loads((out/'WORKLIST.json').read_text('utf8'));w['status']='CHECKPOINT_COMPLETE_ADVANCE'
    for t in w['tasks']:t['status']='COMPLETE_RELEASE_AUDIT' if t['source'] in ['OSV','HAPP'] else 'CONTINUED_GUARDIAN'
    dump(out/'WORKLIST.json',w)
    tasks=[{'priority':1,'source':'FIGSHARE_RADAR_9691544','status':'PRIMARY_COLLECTION_AND_THERMAL_FLOW_CONFIRMED',
      'action':'Restore existing excluded card: inspect fixed first/middle/last complete thermal-airflow records and author signal-quality table; no PSG or clinical-event claim; no raw rehosting without license evidence.'},
      {'priority':2,'source':'CLINICAL_RADAR_12186516','status':'PRIMARY_PAPER_IDENTIFIED',
       'action':'Inspect paper and archive schema for actual respiratory reference waveforms, storage and cohort identity before any download.'},
      {'priority':3,'source':'PRIMARY_AIRFLOW_SEARCH','status':'RUNNING',
       'action':'Continue paper/institutional sources; distinguish new cohorts from already held SLEEP_PPG43, APSAA and OSASUD; no repeat download of matching originals.'}]
    dump(cat/'round022/WORKLIST.json',{'status':'RUNNING','batch_completion_is_not_stop':True,'tasks':tasks})
    root=json.loads((cat/'WORKLIST.json').read_text('utf8'));root.update(latest_completed_round='round021/SUMMARY.json',latest_checkpoint='round021/SUMMARY.json',current_round='round022/WORKLIST.json',next_batch=tasks);dump(cat/'WORKLIST.json',root)
    print(json.dumps(summary))

if __name__=='__main__':main()
