"""Publish auditable source cards for completed BOAS/Cardiorespiratory originals."""
import collections,csv,io,json,os
from pathlib import Path
from stage_two_tier_payloads import REPO,dump,sha
from document_continuous_collection import main as checkpoint

def main():
    checkpoint()
    root=REPO/'dataset';cat=root/'catalog/two_tier';out=cat/'round002'
    reviews=json.loads((cat/'source_reviews.json').read_text('utf8'))
    first=json.loads((cat/'round001/BOAS_pilot.json').read_text('utf8'))['records']
    more=json.loads((out/'BOAS_expansion.json').read_text('utf8'))['records']
    original=json.loads((out/'BOAS_participants_snapshot.json').read_text('utf8'))
    people=list(csv.DictReader(io.StringIO(original['content']),delimiter='\t'));pid={r['participant_id']:r['pid'] for r in people}
    records=sorted(first+more,key=lambda r:int(r['record'].split('-')[1]));byhash=collections.defaultdict(list);bysignal=collections.defaultdict(list);bypid=collections.defaultdict(list)
    rows=[]
    for r in records:
        rid=r['record'];byhash[r.get('source_EDF_sha256',r.get('sha256'))].append(rid);bypid[pid[rid]].append(rid)
        for c in r['channels']:bysignal[(c['label'],c['digital_sha256'])].append(rid)
        stages=REPO/f'private_cache/two_tier_round001/BOAS/{rid}/eeg/{rid}_task-Sleep_acq-psg_events.tsv'
        with stages.open(encoding='utf8',newline='') as f:labels=list(csv.DictReader(f,delimiter='\t'))
        disconnected=sum(float(s['duration']) for s in labels if s['stage_hum']=='8')
        tail=r['duration_seconds']-max(float(s['onset'])+float(s['duration']) for s in labels)
        rows.append({'record':rid,'author_pid':pid[rid],'raw_duration_hours':r['duration_seconds']/3600,'human_disconnection_seconds':disconnected,'unlabelled_tail_seconds':tail,'calibrated_dual_airflow_quartet':rid!='sub-23','apnea_event_windows':0})
    dedup={'scope':'20 downloaded PSG records; author participant grouping and exact whole-file/channel hashes only','records':rows,'distinct_author_pid_count':len(bypid),'paired_airflow_nights':sum(r['calibrated_dual_airflow_quartet'] for r in rows),'paired_airflow_distinct_pid_count':len({r['author_pid'] for r in rows if r['calibrated_dual_airflow_quartet']}),'within_selection_repeated_people':{k:v for k,v in bypid.items() if len(v)>1},'selected_people_other_source_sessions':{k:[r['participant_id'] for r in people if r['pid']==k and r['participant_id'] not in v] for k,v in bypid.items()},'whole_file_duplicate_groups':[v for v in byhash.values() if len(v)>1],'whole_channel_duplicate_groups':[{'channel':k[0],'records':v} for k,v in bysignal.items() if len(v)>1],'full_training_set_dedup_completed':False,'source_participants_blob_sha':original['source_blob_sha']}
    dump(out/'BOAS_selected20_dedup.json',dedup)
    table='\n'.join(f"| {r['record']} | {r['author_pid']} | {r['raw_duration_hours']:.3f} | {r['human_disconnection_seconds']:.0f} | {r['unlabelled_tail_seconds']:.0f} |" for r in rows)
    text=f'''# Bitbrain Open Access Sleep (BOAS)

**部分符合：已下载 20 个完整 PSG 夜，19 夜可读取鼻压/热敏两种四通道输入；没有人工呼吸事件真值，事件监督和 AHI ACC 尚不可评。**

[OpenNeuro ds005555](https://openneuro.org/datasets/ds005555) · [作者说明](https://github.com/OpenNeuroDatasets/ds005555/blob/main/README) · CC0，无需申请。作者元数据 DOI：10.18112/openneuro.ds005555.v1.1.3，下载体以 SHA256/MD5 固定。

作者使用 Micromed Brain Quick Plus Evolution PSG 与 Bitbrain EEG 头带同步采集；全库 128 个采集夜来自 100 人。本目录实际持有 20 夜、{len(bypid)} 个作者 pid，其中双气流的 19 夜来自 {dedup['paired_airflow_distinct_pid_count']} 人。多夜来自同一个人的情况必须按 pid 分组；鼻压、热敏和同步头带不增加独立夜数。

| 记录 | 作者 pid | 原始小时 | 人工标记断开秒数 | 尾部未分期秒数 |
|---|---|---:|---:|---:|
{table}

## 核查结论

- 模型输入始终是气流、SpO2、胸带、腹带四路。`PSG_CAN` 与 `PSG_THER` 是同一夜的两种气流测量，分别读取；存储频率 256 Hz 不能当成硬件有效带宽。
- 首批 3 夜后，其余 17 个双气流候选逐夜通过头部、完整字节数、全文件 MD5/固定 HTTP ETag、SHA256 校验。有效导联定标与 MNE 首/中/末片段对照通过。表中只报告原始跨度，尚不是训练质控有效时长。
- sub-23 的 SpO2 物理上下限均为 0，原数字恒定；保留原件但拒绝作为有效四路输入。其余 19 夜具有有效标定，仍须后续按模型窗口做质量检查。
- `stage_hum` 为人工共识分期；`stage_ai` 是模型输出。人工代码 8 表示 PSG 断开，保持该条件，不能改成清醒或呼吸阴性。未分期尾部保持 unknown。
- 人工分期不是 apnea/hypopnea 起止真值，因此事件监督时长、窗口、严格训练新增均为 0。没有在本批运行 TimeBase 或产生新的模型性能。
- 20 夜内没有完整 EDF 字节重复；逐通道哈希和同人多夜分组见去重审计。未完成完整训练集、时移、裁剪重叠去重，不能写成“与训练集无重复”。数字端点占比也不直接证明硬件削顶。

## 文件与读取

所有取得的原始 EDF 和配套文件就在 `data/`，Git LFS 保存实际内容；[逐文件清单与哈希](PAYLOADS.json)。

```python
from dataset.scripts.partial_signal_readers import load_boa_native
r = load_boa_native('dataset/partially_compatible/BOAS/data', 'sub-103', airflow='PSG_CAN')
# 改用 PSG_THER 读取同夜热敏；sub-23 因无有效血氧而拒绝四路读取。
```

读取器保留原生波形和分期，尚不执行 TimeBase 的重采样、监督窗口或 AHI 计算。当前用途是配对气流波形、分期和人工断开条件研究。

[新增 17 夜逐夜结果](../../catalog/two_tier/round002/BOAS_expansion.json) · [20 夜去重与人员分组](../../catalog/two_tier/round002/BOAS_selected20_dedup.json) · [首批原件核验](../../catalog/two_tier/round001/BOAS_pilot.json) · [返回目录](../README.md)
'''
    folder=root/'partially_compatible/BOAS';(folder/'README.md').write_text(text,encoding='utf8')
    reviews['BOAS']={'entry_kind':'adapted_or_downloaded_dataset','reason_labels':['20 夜原件核验，19 夜双气流、12 人；缺人工呼吸事件，完整训练去重待办'],'latest_review':{'round':'catalog/two_tier/round002','date':'2026-12-06','evidence':['BOAS_expansion.json','BOAS_selected20_dedup.json'],'strict_training_nights_added':0},'readme_markdown':text}
    audit=json.loads((out/'CARDIO_native_audit.json').read_text('utf8'));receipt=json.loads((out/'CARDIO_download.json').read_text('utf8'))
    folder=root/'partially_compatible/CARDIORESPIRATORY_DB_V3';dest=folder/'data'/receipt['filename'];dest.parent.mkdir(exist_ok=True)
    src=REPO/'private_cache/two_tier_round002/CARDIORESPIRATORY_DB_V3'/receipt['filename']
    if not dest.exists():os.link(src,dest)
    assert sha(dest)==receipt['sha256'];(folder/'.gitattributes').write_text('data/** filter=lfs diff=lfs merge=lfs -text\n',encoding='ascii')
    dump(folder/'PAYLOADS.json',{'source':'CARDIORESPIRATORY_DB_V3','files_count':1,'bytes':receipt['bytes'],'files':[{'path':dest.relative_to(REPO).as_posix(),'bytes':receipt['bytes'],'sha256':receipt['sha256'],'source_url':receipt['url'],'storage':'git_lfs','role':'original_publisher_archive_of_released_arrays'}]})
    text='''# Cardiorespiratory DB v3 — 原呼吸实验子集

**部分符合：原始 1.12 GB 发布包已完整下载，132 个 MAT 全部读取核查；实际 41 人有呼吸波形，任务标注的单位存在冲突。**

[Mendeley 官方来源](https://data.mendeley.com/datasets/y7vs4yby9y/3) · DOI 10.17632/y7vs4yby9y.3 · CC-BY-4.0，无需申请。采集方为意大利马尔凯理工大学心血管生物工程实验室；[原始论文](https://doi.org/10.1016/j.dib.2024.110406)。

| 项目 | 实际核查结果 |
|---|---|
| 场景 | 50 名健康志愿者，清醒状态正常呼吸、深呼吸、主动屏气；不是 50 个睡眠夜 |
| 原件 | Cardiorespiratory DB.zip，1,119,740,599 字节；作者 SHA256 和全包 CRC 均通过 |
| 通道 | 50 人有临床 12 导 ECG；41 人另有可穿戴单导 ECG 和 RESP。缺气流、SpO2、独立胸腹两路 |
| 缺失者 | S_1、2、3、4、5、12、13、17、25 无可穿戴 RESP/ECG1 原件；不补造 |
| 设备与时钟 | M12 Holter 与 BioHarness 3.0。论文规定发布频率 250 Hz，临床 ECG 由 1000 Hz 重采样；作者报告相关法同步。没有独立重估其跨设备时延 |
| 实际时长 | 每人发布数组 710.552–1330.520 秒；同人各流长度一致，所有数值有限，不代表全部通过质量标准 |
| 任务标签 | DBInfo.xlsx 共 500 个深呼吸/屏气条目。论文称秒，但原值均无法按秒落入记录；按采样点假设有 499 条在界内。S_32 的首个屏气是 -1/-1，保留缺失 |
| 监督边界 | 任务标注保持原值，单位与索引起点未证实，不输出转换后的事件；主动屏气也不是睡眠呼吸暂停真值 |
| 去重 | 132 个 MAT 没有完全相同的文件；没有完成跨训练集/同人跨研究的波形去重 |
| 准入 | 睡眠事件监督窗口 0，严格训练新增 0；可用于部分呼吸/ECG 传感器方法研究 |

v3 另收录的 1,500 个电极位置 ECG 短记录属于不同实验，未作为呼吸原件下载，也没有并入本表。旧版本镜像不是新的独立数据集。

## 文件与读取

`data/Cardiorespiratory DB.zip` 保存作者发布包，使用 Git LFS；[文件与哈希](PAYLOADS.json)。不解压执行任何代码，不把临床发布的重采样数组称为未经处理的 ADC 数据。

```python
from dataset.scripts.cardiorespiratory_native_reader import read_cardio_mat, read_cardio_task_metadata
archive = 'dataset/partially_compatible/CARDIORESPIRATORY_DB_V3/data/Cardiorespiratory DB.zip'
r = read_cardio_mat(archive, 'Cardiorespiratory DB/S_10/Wearable/RESP.mat')
task = read_cardio_task_metadata(archive, 10)  # 保留原值，converted_intervals_seconds=None
```

[132 个文件与 50 人逐条审计](../../catalog/two_tier/round002/CARDIO_native_audit.json) · [读取器](../../scripts/cardiorespiratory_native_reader.py) · [返回目录](../README.md)
'''
    (folder/'README.md').write_text(text,encoding='utf8')
    reviews['CARDIORESPIRATORY_DB_V3']={'entry_kind':'adapted_or_downloaded_dataset','reason_labels':['原呼吸包 132 MAT 全核；41 人有 RESP，标注单位冲突，缺四通道及睡眠事件'],'latest_review':{'date':'2026-12-06','round':'catalog/two_tier/round002','evidence':['CARDIO_download.json','CARDIO_native_audit.json'],'strict_training_nights_added':0},'readme_markdown':text}
    dump(cat/'source_reviews.json',reviews)
    summary=json.loads((out/'SUMMARY.json').read_text('utf8'));summary.update(BOAS_total_downloaded_nights=20,BOAS_dual_flow_nights=19,BOAS_selected_author_people=len(bypid),BOAS_dual_flow_author_people=12,CARDIO_original_mat_files=132,CARDIO_source_people=50,CARDIO_people_with_respiration=41,CARDIO_task_unit_status='HOLD',next_running_round='round003',status='SOURCE_AUDITS_COMPLETE_CONTINUING_NEXT_ROUND')
    dump(out/'SUMMARY.json',summary)
    (out/'README.md').write_text('''# 连续收集与原件归档 · 第二批

本批是检查点，完成后继续下一来源；持续执行规则见 [WORKLIST](../WORKLIST.json)。

| 工作 | 已完成 | 不应混淆的口径 |
|---|---|---|
| 归档恢复 | 上一批 356 个文件真实上传；历史公开 5,338 个载荷文件归入 14 个来源目录 | 路径整理不增加原始夜，原始与预处理角色在 PAYLOADS 分开标识 |
| BOAS 扩展 | 新增 17 夜全核；累计 20 夜，19 夜有双气流，来自 12 人 | 双气流不是两夜，多夜同人须分组；缺人工呼吸事件 |
| WoW 新来源 | 整包及 120 原始 CSV 全核，30 采集组，作者 4 人 | 短时清醒实验；48 个 CSV 有非递增时刻；不算睡眠夜 |
| Cardiorespiratory 恢复 | 132 MAT 全核，50 人中 41 人有 RESP | 清醒屏气实验；标签单位冲突，转换暂停 |
| 严格新增/旧池修复 | 均为 0 | 归档和诊断读取不等于最终训练准入 |

上述源分别有独立 README、读取代码、逐文件哈希和原件。文件位于 `partially_compatible/<来源>/data/`，原件通过 Git LFS 发布。APSAA 等不允许再分发的源保留说明与合法获取方式。缺少当前 Git 原件的历史条目没有被凭空恢复。

两个服务器 SSH 路由不可达，DCSM 已有 153 GB 原件等待转移重试，不重复下载。下一批 PhysioNet 部分模态核查已启动，不等待服务器。

[统计](SUMMARY.json) · [BOAS](../../../partially_compatible/BOAS/README.md) · [WoW](../../../partially_compatible/WOW_RESPIRATION/README.md) · [Cardiorespiratory](../../../partially_compatible/CARDIORESPIRATORY_DB_V3/README.md) · [旧文件迁移审计](legacy_payload_regrouping.json)
''',encoding='utf8')
    dump(out/'WORKLIST.json',{'status':'VERIFIED_SOURCES_CONTINUE_NEXT_ROUND','batch_completion_is_not_stop':True,'tasks':[{'id':'publish_round001_bodies','status':'PUBLISHED_FULL_BODY_SAMPLE_READBACK_PASS'},{'id':'BOAS_remaining17_dual_flow','status':'17_COMPLETE_AUDITED'},{'id':'old_sources_payload_migration','status':'5338_FILES_14_SOURCES_PUBLISHED'},{'id':'WOW_RESPIRATION','status':'COMPLETE_PUBLISHED_PARTIAL'},{'id':'CARDIORESPIRATORY_DB_V3','status':'COMPLETE_AUDITED_PUBLICATION_PENDING'},{'id':'non_github_supplement_search','status':'CONTINUING_ROUND003'}]})
    work=json.loads((cat/'WORKLIST.json').read_text('utf8'));work.update(current_round='round003/WORKLIST.json',latest_completed_round='round002/SUMMARY.json',latest_checkpoint='round002/SUMMARY.json')
    work['next_batch']=[{'priority':1,'source':'CEBSDB_and_SLEEP_EDF','action':'Complete fixed three-record partial-signal pilots, native clocks, labels, hashes, README and publish originals; no apnea labels inferred.'},{'priority':2,'source':'paper_and_institutional_supplements','action':'Continue source identity check, prioritizing measured respiration, sensor differences and original annotations. Advance each useful accessible source after bounded pilot.'},{'priority':3,'source':'DCSM','action':'Retry established server route after state changes; reuse existing 255 EDF, never duplicate 153 GB download.'}]
    dump(cat/'WORKLIST.json',work)
    w=cat/'WORKLIST.md';old=w.read_text('utf8');a=old.index('## 下一批执行顺序');b=old.index('## 运行与发布状态');old=old[:a]+'''## 当前执行顺序

1. BOAS 17 夜扩展、WoW 全包和 Cardiorespiratory 原呼吸包已完成核查，发布原件及逐来源 README。
2. PhysioNet CEBSDB、Sleep-EDF 固定各 3 条原始记录正在下载、核查和归档。
3. 持续检索论文与机构原件，优先不同传感器、真实缺损；按用途分流，单源缺项时转查其他来源。
4. DCSM 复用服务器已取得 255 条 EDF；已有连接恢复前不重下 153 GB。

SIM_APNOEA、CPAP_CIRCUM 等待新的时钟依据。先导检查合格且用途明确后扩量；每轮结束立即进入下一项。

'''+old[b:];w.write_text(old,encoding='utf8')
    dump(cat/'round003/WORKLIST.json',{'status':'RUNNING','batch_completion_is_not_stop':True,'tasks':[{'id':'CEBSDB_fixed_three','status':'DOWNLOADED_NATIVE_AUDIT_NEXT'},{'id':'Sleep_EDF_fixed_three','status':'TWO_PSG_COMPLETE_ONE_TRANSIENT_502_RETRY'},{'id':'further_non_github_search','status':'CONTINUING'}]})
    print(json.dumps({'BOAS_nights':20,'BOAS_people':len(bypid),'BOAS_dual_nights':19,'BOAS_dual_people':12,'CARDIO_people_with_resp':41,'strict_training_added':0}),flush=True)

if __name__=='__main__':main()
