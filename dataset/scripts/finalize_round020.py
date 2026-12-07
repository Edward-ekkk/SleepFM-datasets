"""Publish CASE native pilot and checkpoint Harespod; retain strict admission boundaries."""
import json,os,shutil
from stage_two_tier_payloads import REPO,dump,sha

def main():
    cat=REPO/'dataset/catalog/two_tier';out=cat/'round020'
    m=json.loads((out/'CASE_download_manifest.json').read_text('utf8'));a=json.loads((out/'CASE_native_audit.json').read_text('utf8'))
    assert m['status']=='COMPLETE_FIXED_THREE_PEOPLE_NATIVE_PILOT' and a['participants_acquired']==3
    assert all(r['independent_complete_numeric_file_comparison'] for r in a['records'])
    official=json.loads((out/'CASE_8869157_primary.json').read_text('utf8'));assert 'CC0' in json.dumps(official['license'])
    docs=json.loads((out/'CASE_document_manifest.json').read_text('utf8'));files=m['files']+docs['files']
    assert shutil.disk_usage(REPO).free-sum(f['bytes'] for f in files)>=1_000_000_000,'LFS cache peak guard'
    base=REPO/'dataset/partially_compatible/CASE';base.mkdir(exist_ok=True);payload=[]
    for f in files:
        src=REPO/f['cache_path'];assert sha(src)==f['sha256'];dst=base/'data'/f['member'];dst.parent.mkdir(parents=True,exist_ok=True)
        if not dst.exists():os.link(src,dst)
        assert sha(dst)==f['sha256'];payload.append({**f,'path':dst.relative_to(REPO).as_posix(),'storage':'git_lfs','local_body_verified':True})
    dump(base/'PAYLOADS.json',{'source':'CASE','files':payload,'files_count':len(payload),'bytes':sum(f['bytes'] for f in payload),
         'participants_acquired':3,'native_physiological_recordings':3,'paired_joystick_files':3,'documentation_files':5,
         'full_snippet_and_interpolated_variants_are_same_cohort':True})
    (base/'.gitattributes').write_text('data/** filter=lfs diff=lfs merge=lfs -text\n',encoding='ascii')
    (base/'NOTICE.md').write_text('CASE — Karan Sharma, Claudio Castellini, Egon L. van den Broek, Alin Albu-Schäffer and Friedhelm Schwenker. Full original deposit: https://doi.org/10.6084/m9.figshare.8869157.v1 ; collection https://doi.org/10.6084/m9.figshare.c.4260668.v1 . The full deposit explicitly applies CC0: https://creativecommons.org/publicdomain/zero/1.0/ . Please cite the dataset and https://doi.org/10.1038/s41597-019-0209-0 . Selected complete original ZIP members are reproduced unchanged; parent ZIP not fully downloaded.\n',encoding='utf8')
    reviews=json.loads((cat/'source_reviews.json').read_text('utf8'))
    reviews['CASE']={'entry_kind':'adapted_or_downloaded_dataset',
        'reason_labels':['固定3人原始八路生理与摇杆评分全点核对；评分时钟不均匀，无SpO2/四路和临床事件'],
        'latest_review':{'date':'2026-12-07','round':'catalog/two_tier/round020','evidence':['CASE_native_audit.json','CASE_download_manifest.json'],
                         'strict_training_nights_added':0,'full_training_dedup_completed':False},
        'readme_markdown':'''# CASE — original physiological recordings and continuous emotion ratings

**部分符合：固定sub1、sub15、sub30三人，取得3段完整原始生理记录、3个配套摇杆评分文件和5个说明文件。约2.043小时生理数据，不是睡眠夜或呼吸事件监督样本。**

[官方集合](https://doi.org/10.6084/m9.figshare.c.4260668.v1) · [完整原包](https://doi.org/10.6084/m9.figshare.8869157.v1) · [论文](https://doi.org/10.1038/s41597-019-0209-0) · [CC0和引用](NOTICE.md)。Sharma、Castellini等收集30人观看视频时的生理信号和连续情绪评分；本次只计算实际取得的3人。完整包、两人示例包及插值版本属于同一队列。

| 核查项 | 实测结果与使用限制 |
|---|---|
| 生理输入 | ECG、BVP、GSR、呼吸、皮温和三路EMG，共8路。原始列全部为电压；BVP不是SpO2，呼吸不是独立的气流、胸带和腹带三路 |
| 生理时间 | 原始LabVIEW秒钟保留；每人约2451.6秒、1000Hz。全部时差约1ms，无逆序或超过1.5ms的间隙；这不构成运动伪迹不存在的证明 |
| 标注时间 | 摇杆名义20Hz，实测并非均匀网格。三人各有22/32/35个间隔超过75ms，最大分别212/304/199ms；sub15、sub30的首个评分早于DAQ起点，分别约1ms和2ms，不自动裁剪或平移 |
| 标注含义 | 两轴为情绪效价和唤醒度，原始整数范围−26225至26225；全部值在范围内，不是apnea/hypopnea或睡眠分期 |
| 数值校验 | 三人的8路生理与两路评分全部有限；两种独立文本解析全点一致。所有取得成员CRC通过，下载前后官方原包文件ID、大小、MD5元数据一致；未下载4.55GB完整ZIP，不能宣称整包MD5已验证 |
| 去重 | 三人同种信号整段值哈希无精确重复。配对文件和处理版本不另计人；尚未完成跨库裁剪/人员及完整训练集去重 |

用于原始呼吸采集、情绪条件及不等间隔人工评分的处理研究。不能直接用于当前四通道TimeBase或整夜AHI评估；本次严格准入、临床监督窗口和模型推理均为0。

```python
from dataset.scripts.case_native_reader import read_case_physiology, read_case_joystick
r = read_case_physiology('sub1_DAQ.txt')
j = read_case_joystick('sub1_joystick.txt')
# 两套原始秒钟保留；读取器不做插值、滤波或标签扩展。
```

[公开原件清单](PAYLOADS.json) · [逐人完整审计](../../catalog/two_tier/round020/CASE_native_audit.json) · [下载校验](../../catalog/two_tier/round020/CASE_download_manifest.json) · [读取器](../../scripts/case_native_reader.py) · [来源身份](metadata.json)
'''}
    dump(cat/'source_reviews.json',reviews)
    p=cat/'ADDITIONAL_SOURCES.jsonl';sources=[json.loads(l) for l in p.read_text('utf8').splitlines() if l]
    if not any(r['dataset_id']=='CASE' for r in sources):sources.append({'dataset_id':'CASE','record_id':'CASE',
       'title':'CASE original physiological recordings and continuous affect ratings','source_url':'https://doi.org/10.6084/m9.figshare.c.4260668.v1',
       'status':'THREE_NATIVE_PARTICIPANTS_AUDITED_PARTIAL_ONLY','license':'CC0-1.0','checked_date':'2026-12-07'})
    p.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in sources),encoding='utf8')
    summary={'date':'2026-12-07','status':'CHECKPOINT_COMPLETE_CONTINUE_COLLECTION','batch_completion_is_not_stop':True,
       'new_source_cards':1,'sources_with_new_original_acquisition':2,'previously_excluded_source_restored':'HARESPOD_6623344',
       'CASE_native_participants':3,'CASE_native_physiology_nominal_hours':sum(r['physiology_samples'] for r in a['records'])/1000/3600,
       'HARESPOD_author_processed_record_groups':23,'HARESPOD_main_groups':15,'HARESPOD_incomplete_groups':8,
       'HARESPOD_numeric_files_audited':115,'archival_restorations':0,'existing_1475_repairs':0,'strict_training_nights_added':0,
       'clinical_supervision_windows_added':0,'new_TimeBase_evaluations':0,'full_training_dedup_completed':False,'next_round':'round021/WORKLIST.json'}
    dump(out/'SUMMARY.json',summary)
    (out/'README.md').write_text('''# 第20轮：Harespod完整发布与CASE原始试读

恢复此前排除的Harespod主库15组及不完整8组，全量核对115个信号文件；确认作者插值/滤波/归一化、SpO2单位及6组标记时差限制。新增CASE固定3人的原始八路生理及人工情绪评分，约2.043小时，核对全部值和两套时间轴。

二者均为部分符合：不增加严格训练夜，不将情绪评分或高度标记冒充呼吸事件。来源卡片、文件、参与者和睡眠夜分别统计。

[Harespod说明](../../../partially_compatible/HARESPOD_6623344/README.md) · [CASE说明](../../../partially_compatible/CASE/README.md) · [分类计数](SUMMARY.json) · [继续队列](../round021/WORKLIST.json)
''',encoding='utf8')
    w=json.loads((out/'WORKLIST.json').read_text('utf8'));w['status']='CHECKPOINT_COMPLETE_ADVANCE'
    for t in w['tasks']:
        if t['source']=='CASE':t['status']='COMPLETE_THREE_NATIVE_PARTICIPANTS_AUDITED'
        elif t['source']=='PRIMARY_PAPER_SEARCH':t['status']='CONTINUED_OSV_HAPP'
    dump(out/'WORKLIST.json',w)
    nxt=json.loads((cat/'round021/WORKLIST.json').read_text('utf8'));nxt['status']='RUNNING';dump(cat/'round021/WORKLIST.json',nxt)
    root=json.loads((cat/'WORKLIST.json').read_text('utf8'));root.update(latest_completed_round='round020/SUMMARY.json',latest_checkpoint='round020/SUMMARY.json',current_round='round021/WORKLIST.json',next_batch=nxt['tasks']);dump(cat/'WORKLIST.json',root)
    print(json.dumps(summary))

if __name__=='__main__':main()
