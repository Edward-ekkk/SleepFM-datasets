"""Preserve a rejected phase-only source, then advance to measured partial data."""
import json
import os
from stage_two_tier_payloads import REPO, dump, sha


def main():
    cat = REPO/'dataset/catalog/two_tier'; out = cat/'round027'
    root = json.loads((cat/'WORKLIST.json').read_text('utf8'))
    assert root['current_round'] == 'round027/WORKLIST.json', 'Do not rewind the live queue'
    key = 'PUPIL_RESP_OSF_NK7ZH'; base = REPO/'dataset/partially_compatible'/key
    a = json.loads((out/'PUPIL_RESP_SCHEMA_GATE.json').read_text('utf8'))
    assert a['status'] == 'SCHEMA_GATE_DERIVED_PHASE_ONLY_STOP_BULK'
    m = json.loads((out/'PUPIL_RESP_schema_preflight_manifest.json').read_text('utf8'))
    primary = json.loads((out/'PUPIL_RESP_primary_author_link.json').read_text('utf8'))
    license = json.loads((out/'PUPIL_RESP_license.json').read_text('utf8'))
    assert primary['data']['relationships']['license']['data']['id'] == license['data']['id']
    assert license['data']['attributes']['name'] == 'CC-By Attribution 4.0 International'
    assert len(m['files']) == 2 and m['author_published_view_link_used']
    payload = []
    for f in m['files']:
        src = REPO/f['cache_path']; assert sha(src) == f['sha256'] and f['official_sha256_verified']
        dst = base/'data'/f['name']; dst.resolve().relative_to((base/'data').resolve())
        dst.parent.mkdir(parents=True, exist_ok=True)
        if not dst.exists(): os.link(src, dst)
        assert sha(dst) == f['sha256']
        payload.append({'path':dst.relative_to(REPO).as_posix(), 'bytes':f['bytes'],
                        'sha256':f['sha256'], 'source_url':f['source_download_link'],
                        'storage':'git_lfs', 'local_body_verified':True,
                        'content_scope':'Author-preprocessed container or author analysis code, not raw waveforms'})
    dump(base/'PAYLOADS.json', {'source':key,'files':payload,'files_count':2,
        'bytes':sum(f['bytes'] for f in payload), 'license':'CC-BY-4.0',
        'remote_body_verification':'PENDING_PUSH_AND_SELECTED_COMPLETE_BODY_READBACK',
        'original_record_count':0,'source_preprocessed_container_count':1})
    (base/'.gitattributes').write_text('data/** filter=lfs diff=lfs merge=lfs -text\n',encoding='ascii')
    reviews = json.loads((cat/'source_reviews.json').read_text('utf8'))
    reviews[key] = {'entry_kind':'reviewed_source',
      'reason_labels':['已保留预处理容器；只有呼吸相位，没有实测呼吸波形，停止扩容'],
      'latest_review':{'date':'2026-12-07','round':'catalog/two_tier/round027',
                      'evidence':['PUPIL_RESP_SCHEMA_GATE.json'],'strict_training_nights_added':0},
      'readme_markdown':'''# The Pupillary Respiratory-Phase Response — 派生数据

**部分符合／派生指标来源：取得第1个实验的预处理MAT和分析代码。没有实测气流波形，不能直接输入TimeBase，不计新增临床原始记录。**

Martin Schaefer等，[论文](https://doi.org/10.1113/JP287205)及[论文全文中的数据声明](https://pmc.ncbi.nlm.nih.gov/articles/PMC11908488/)公开了[OSF只读共享链接](https://osf.io/nk7zh/?view_only=cc85090d703e4c98be421e2bcfe31b6b)。普通OSF入口返回401，使用的是论文公开的共享链接；项目本身的public字段仍为false，不把它写成普通公开节点。论文明确：公开预处理数据及代码，原始数据需向作者申请。

| 项目 | 文件核查结果 |
|---|---|
| 实际取得 | data_exp1.mat和analyses_and_figures.m，共26,448,995字节，与OSF提供的SHA256一致；代码只读未执行 |
| 数据内容 | nose和mouth两组，均为pupilSize、respPhase、subject、pupilSizemm、time；respPhase是角度，不是气流波形 |
| 人员去重 | 鼻呼吸视图41个编号、口呼吸视图44个，交集38个、并集47个；不能相加为85人，更不等于47条已验证原始临床记录 |
| 长度与对齐 | 鼻组相位/瞳孔/人员645,821点，独立的瞳孔毫米/时间655,939点；口组分别618,860和677,738点。没有对应掩码，不能把时间列直接配给相位 |
| 时钟 | 时间字段混有不同人员/试次，不能据此当连续整夜或计算临床监督时长 |
| 缺项 | 无实测气流、独立胸腹带、SpO2和人工睡眠呼吸事件；相位不能合成后冒充实测气流 |
| 核查范围 | 完成首容器结构预检；未完成整个发布集的首/中/末人员试读，也未运行独立MAT数值解码。发现缺波形后停止其余大文件下载 |

这些数据可用于呼吸相位与瞳孔关系的复现。临床监督窗口不适用，严格准入、旧1475条修复和新TimeBase推理均为0。整文件哈希及容器内编号已核；完整训练集去重未完成。

原件按项目所附[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)许可保留两份未修改文件，作者、来源及既有预处理性质如上。[许可证据](../../catalog/two_tier/round027/PUPIL_RESP_license.json)与[项目许可关联](../../catalog/two_tier/round027/PUPIL_RESP_primary_author_link.json)可核对；数据无担保。

```python
from dataset.scripts.pupil_resp_derived_reader import read_derived_experiment
r = read_derived_experiment('data/data_exp1.mat')
# 保留两组原数组；phase_time_seconds、measured_respiration_waveform均为None。
```

[原件清单](PAYLOADS.json) · [结构审计](../../catalog/two_tier/round027/PUPIL_RESP_SCHEMA_GATE.json) · [读取器](../../scripts/pupil_resp_derived_reader.py) · [来源身份](metadata.json)
'''}
    dump(cat/'source_reviews.json',reviews)
    p = cat/'ADDITIONAL_SOURCES.jsonl'; rows = [json.loads(l) for l in p.read_text('utf8').splitlines() if l]
    if not any(v['dataset_id'] == key for v in rows):
        rows.append({'dataset_id':key,'record_id':key,'title':'Pupillary respiratory-phase response — derived phase and pupil data',
                     'source_url':'https://pmc.ncbi.nlm.nih.gov/articles/PMC11908488/',
                     'status':a['status'],'license':'CC-BY-4.0','checked_date':'2026-12-07'})
    p.write_text(''.join(json.dumps(v,ensure_ascii=False)+'\n' for v in rows),encoding='utf8')
    summary={'date':'2026-12-07','status':'CHECKPOINT_COMPLETE_CONTINUE_COLLECTION',
        'new_source_cards':1,'new_original_clinical_records':0,'author_preprocessed_containers_acquired':1,
        'raw_waveform_records_acquired':0,'published_source_files':2,'payload_bytes':sum(v['bytes'] for v in payload),
        'container_participant_id_union_not_admitted_records':47,'existing_1475_repairs':0,
        'strict_training_nights_added':0,'new_TimeBase_evaluations':0,'next_round':'round028/WORKLIST.json'}
    dump(out/'SUMMARY.json',summary)
    (out/'README.md').write_text('''# 第27轮：保留相位数据来源，停止无波形扩容

论文公开共享链接可取得OSF预处理资料；首个MAT只有相位与瞳孔指标，时间数组与相位数组长度不一致。保存文件、读取器和证据，停止后续大文件下载，不增加原始波形或临床监督记录。

[来源README](../../../partially_compatible/PUPIL_RESP_OSF_NK7ZH/README.md) · [统计](SUMMARY.json) · [下一轮](../round028/WORKLIST.json)
''',encoding='utf8')
    w=json.loads((out/'WORKLIST.json').read_text('utf8'));w['status']='CHECKPOINT_COMPLETE_ADVANCE'
    w['tasks'][0]['status']=a['status'];w['tasks'][1]['status']='CONTINUED_ROUND028';dump(out/'WORKLIST.json',w)
    tasks=[{'priority':1,'source':'VITALDB','status':'METADATA_VERIFIED_FIXED3_CAPNOGRAPHY_SPO2_PILOT',
            'action':'Cases 1/3200/6388 selected numerically first/lower-middle/last among CO2+SpO2 tracks. CO2 is not airflow. Recover valid BOM clinical table locally; inspect native clocks, missingness and person IDs. No bulk expansion without pilot.'},
           {'priority':2,'source':'PRIMARY_ACQUISITION_SEARCH','status':'RUNNING',
            'action':'Continue primary sources beyond GitHub, prioritize actual respiratory waveforms, real acquisition faults and paired sensors; retain reviewed exclusions without counting samples.'}]
    dump(cat/'round028/WORKLIST.json',{'status':'RUNNING','batch_completion_is_not_stop':True,'tasks':tasks})
    root.update(latest_completed_round='round027/SUMMARY.json',latest_checkpoint='round027/SUMMARY.json',current_round='round028/WORKLIST.json',next_batch=tasks);dump(cat/'WORKLIST.json',root)
    print(json.dumps(summary),flush=True)


if __name__=='__main__': main()
