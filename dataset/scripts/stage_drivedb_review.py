"""Publish complete DriveDB originals with waveform-level duplicate grouping."""
import json,os
from stage_two_tier_payloads import REPO,dump,sha


def main():
    cat=REPO/'dataset/catalog/two_tier';out=cat/'round016';base=REPO/'dataset/partially_compatible/DRIVEDB';base.mkdir(exist_ok=True)
    a=json.loads((out/'DRIVEDB_native_audit.json').read_text('utf8'));m=json.loads((out/'DRIVEDB_download_manifest.json').read_text('utf8'))
    assert len(a['records'])==18 and a['conservative_groups_after_split_and_cross_view_merging']==16
    files=[]
    for f in m['files']:
        src=REPO/f['cache_path'];dst=base/'data'/f['filename'];dst.parent.mkdir(parents=True,exist_ok=True)
        assert sha(src)==f['sha256']
        if not dst.exists():os.link(src,dst)
        assert sha(dst)==f['sha256'];files.append({**f,'path':dst.relative_to(REPO).as_posix(),'storage':'git_lfs','local_body_verified':True})
    dump(base/'PAYLOADS.json',{'source':'DRIVEDB','files':files,'files_count':len(files),'bytes':sum(f['bytes'] for f in files),
                              'raw_record_segments':18,'conservative_groups':16,'independent_participant_count':None,
                              'remote_body_verification':'See round016/PUBLIC_BODY_READBACK.json after upload.'})
    (base/'.gitattributes').write_text('data/** filter=lfs diff=lfs merge=lfs -text\n',encoding='ascii')
    (base/'NOTICE.md').write_text('''DriveDB original files are from Jennifer Healey / PhysioNet, Stress Recognition in Automobile Drivers v1.0.0, DOI https://doi.org/10.13026/C2SG6B.

The database is available under the Open Data Commons Attribution License v1.0: https://physionet.org/content/drivedb/view-license/1.0.0/ . These original files remain under that license. No original waveform bytes or source headers were modified.

Please cite Healey JA, Picard RW. Detecting stress during real-world driving tasks using physiological sensors. IEEE Transactions in Intelligent Transportation Systems 6(2):156–166 (2005), and the PhysioNet citation requested on https://physionet.org/content/drivedb/1.0.0/ .
''',encoding='utf8')
    dump(base/'RECORD_GROUPS.json',{'mapping':a['conservative_record_group_mapping'],'overlap_evidence':a['cross_view_record_overlap_groups'],
                                   'distinct_person_count':None,'full_training_dedup_completed':False})
    reviews=json.loads((cat/'source_reviews.json').read_text('utf8'))
    reviews['DRIVEDB']={'entry_kind':'adapted_or_downloaded_dataset',
        'reason_labels':['完整18段驾驶原件已核；drive13/14五路整段重复，保守合并16组；无四路PSG及临床事件'],
        'latest_review':{'date':'2026-12-07','round':'catalog/two_tier/round016','evidence':['DRIVEDB_native_audit.json','DRIVEDB_download_manifest.json'],
                        'strict_training_nights_added':0,'full_training_dedup_completed':False},
        'readme_markdown':'''# DriveDB — Stress Recognition in Automobile Drivers

**部分符合：官方全部18段原始波形已下载、逐点核对。发现重复发布的信号视图；按分段和波形重复合并为16个保守记录组，不能当作16名参与者或睡眠夜。**

[PhysioNet 官方来源](https://physionet.org/content/drivedb/1.0.0/) · [数据 DOI](https://doi.org/10.13026/C2SG6B) · [原始研究](https://doi.org/10.1109/TITS.2005.848368) · [许可和引用](NOTICE.md)。Jennifer Healey、Rosalind Picard 的健康志愿者驾驶研究，包含波士顿城市及高速道路条件，原始数据库许可 ODC-By 1.0。

| 核查项目 | 实际结果 |
|---|---|
| 原件 | 全部18组hea/dat及官方RECORDS、SHA256SUMS，共38个文件；有官方哈希的文件全部匹配 |
| 数值读取 | 所有通道全部数字样本与独立WFDB解码一致，头部校验和和初始值通过；原始值未滤波、补齐或重采样 |
| 时轴 | 各路按WFDB帧率×每帧样本数分别展开；呼吸15.5、30或31Hz，心电多数496Hz，但drive12为356.5Hz、drive15为480.5Hz、drive17a为480Hz |
| 通道 | ECG、RESP、部分记录含EMG、手/足皮电、设备HR和marker；各记录通道集合不同，缺模型气流/SpO2/独立胸腹完整组合 |
| 标签 | marker不是临床呼吸事件。官方未发布研究压力评分；也无睡眠分期或人工apnea/hypopnea起止 |
| 质量 | 全部数字样本无WFDB缺失哨兵，但不等于没有采集异常。drive10呼吸存在约171.39秒完全相同值，保留并标记，不认证成因或当作呼吸暂停 |
| 单位 | 保留头部增益；多数通道未显式提供物理单位，不能擅自把呼吸数值解释成流量或容积 |

## 实际去重发现

drive17a/17b是同一次实验的两个分段，不计两个独立实验。进一步逐通道比较发现，drive13与drive14的ECG、EMG、足皮电、marker、RESP共5路完整波形及采样参数相同，持续约80.47分钟；二者其余通道集合不同，完整文件SHA256因此不同。**单靠文件哈希会漏掉这组重复。** 原文件全部保留，实验划分必须使用同组映射。

全部文件合计约22.24小时，包含上述重复；不能把它直接解释为去重后的独立时长。已与本库既有公开原件清单比较完整dat哈希，无额外精确匹配；仍未完成跨库裁剪/平移、受试者及完整训练集去重。

用途是呼吸采样差异、真实驾驶扰动与长平直段研究；严格训练新增、临床监督窗口和新模型实验均为0。

```python
from dataset.scripts.drivedb_native_reader import read_drivedb_native
r = read_drivedb_native('dataset/partially_compatible/DRIVEDB/data/drive10')
# r['signals'] 每路分别保留 digital、values、sampling_hz、relative_seconds。
```

[原件清单](PAYLOADS.json) · [记录组映射](RECORD_GROUPS.json) · [逐记录审计](../../catalog/two_tier/round016/DRIVEDB_native_audit.json) · [读取器](../../scripts/drivedb_native_reader.py) · [来源身份](metadata.json)
'''}
    dump(cat/'source_reviews.json',reviews)
    p=cat/'ADDITIONAL_SOURCES.jsonl';rows=[json.loads(l) for l in p.read_text('utf8').splitlines() if l]
    if not any(r['dataset_id']=='DRIVEDB' for r in rows):rows.append({'dataset_id':'DRIVEDB','record_id':'DRIVEDB','title':'Stress Recognition in Automobile Drivers',
         'source_url':'https://physionet.org/content/drivedb/1.0.0/','status':'COMPLETE_NATIVE_RELEASE_PARTIAL_NO_PSG_EVENTS','license':'ODC-BY-1.0','checked_date':'2026-12-07'})
    p.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf8')
    print('Staged DriveDB: 38 files; 18 segments; 16 conservative groups; strict 0.')


if __name__=='__main__':main()
