"""Add a verified author example with explicitly incomplete acquisition provenance."""
import json
from stage_two_tier_payloads import REPO,dump,sha


def main():
    cat=REPO/'dataset/catalog/two_tier';out=cat/'round026';key='BREATHMETRICS_SAMPLE'
    audit=json.loads((out/'BREATHMETRICS_native_audit.json').read_text('utf8'));assert audit['independent_complete_numeric_MAT_decode_equal']
    manifest=json.loads((out/'BREATHMETRICS_download_manifest.json').read_text('utf8'))
    for f in manifest['files']:assert sha(REPO/f['cache_path'])==f['sha256']
    base=REPO/'dataset/partially_compatible'/key
    dump(base/'ORIGINALS_LOCAL_ONLY.json',{'source':key,'files':manifest['files'],
        'author_example_waveform_files':1,'independent_original_participant_records_not_established':True,
        'github_raw_body_present':False,'reason':'Repository license null and no root license file; local example audit does not authorize rehosting.'})
    reviews=json.loads((cat/'source_reviews.json').read_text('utf8'))
    reviews[key]={'entry_kind':'adapted_or_downloaded_dataset',
      'reason_labels':['660001点作者呼吸样例已逐点解码；样例未给设备/单位/人员身份或标注，不计独立临床记录'],
      'latest_review':{'date':'2026-12-07','round':'catalog/two_tier/round026','evidence':['BREATHMETRICS_native_audit.json'],
                      'strict_training_nights_added':0,'full_training_dedup_completed':False},
      'readme_markdown':'''# BreathMetrics — author respiratory waveform example

**部分符合／工具箱样例：已取得并完整读取1个作者发布MAT，1000Hz、660,001点，时间跨度660秒。没有足够信息把它认定为新增1名独立受试者或1条完整临床记录。**

[作者GitHub](https://github.com/zelanolab/breathmetrics) · [方法论文](https://doi.org/10.1093/chemse/bjy045)。Torben Noto、Guangyu Zhou及Northwestern Human Neuroscience Lab等维护的呼吸分析工具箱。作者README和demo将本样例指定为humanAirflow；这不是文件级传感器型号或人员身份证明。

| 项目 | 实际文件核查 |
|---|---|
| 原件 | sample_data.mat 811,734字节，另取README和demo用于核对；均与GitHub文件清单的Git blob SHA1一致，并保存SHA256 |
| MAT内容 | 仅resp向量与srate标量，两者均与独立MAT解析逐点一致；不是已存储的BreathMetrics特征对象 |
| 时间 | 文件srate=1000Hz，660,001点，首末样本跨度660秒、N/fs名义长度660.001秒；没有独立逐样本时钟 |
| 数值 | 全部有限，最长完全相同数值连续13点；原件没有ADC量程或故障标签，不能用数值极值断言削顶 |
| 真实/模拟边界 | demo前段读取这个既有MAT；模拟呼吸在另一段代码中生成。本次未执行作者脚本、滤波、特征提取或模拟，但不能仅凭变量名独立证明样例的完整采集来源 |
| 缺项 | 无传感器型号、物理单位、采集日期、人员ID、独立胸腹带、SpO2、人工呼吸周期或睡眠事件标签 |
| 去重 | 保存整文件及完整resp值哈希；无法据此排除与其他来源的裁剪/人员重叠，完整训练集去重未完成 |

可用于MAT读取和呼吸波形方法的样例核查。文件数、660秒和后续可生成的呼吸周期都不增加独立临床sample；严格准入、临床事件监督窗口、新模型推理均为0。GitHub许可为空，根目录没有许可文件，原件保留研究缓存，不将论文许可替代数据再分发许可。

```python
from dataset.scripts.breathmetrics_sample_reader import read_breathmetrics_sample
r = read_breathmetrics_sample('sample_data.mat')
# resp、sampling_hz、relative_seconds；physical_units和clinical_event_labels均为None。
```

[原件位置和身份](ORIGINALS_LOCAL_ONLY.json) · [完整数值审计](../../catalog/two_tier/round026/BREATHMETRICS_native_audit.json) · [GitHub原件清单](../../catalog/two_tier/round026/BREATHMETRICS_primary.json) · [读取器](../../scripts/breathmetrics_sample_reader.py) · [来源身份](metadata.json)
'''}
    # Record selected public PEEP file-body checks accurately.
    rr=json.loads((cat/'round025/PUBLIC_BODY_READBACK.json').read_text('utf8'));assert len(rr['files'])==3 and all(f['matches_local_verified_original'] for f in rr['files'])
    pp=REPO/'dataset/partially_compatible/PHYSIONET_PEEP_RESPIRATORY/PAYLOADS.json';payload=json.loads(pp.read_text('utf8'))
    payload['remote_body_verification']='Three selected complete files anonymously read back at 6c0b6652 and SHA256 matched; see round025/PUBLIC_BODY_READBACK.json. Other files not independently reread in this receipt.';dump(pp,payload)
    if '[公开文件体回读]' not in reviews['PHYSIONET_PEEP_RESPIRATORY']['readme_markdown']:
        reviews['PHYSIONET_PEEP_RESPIRATORY']['readme_markdown']+='\n[公开文件体回读](../../catalog/two_tier/round025/PUBLIC_BODY_READBACK.json)：固定提交6c0b6652的3个完整文件匿名下载后核官方SHA256通过，包含复用的1号处理表及80号原始/处理表。\n'
    dump(cat/'source_reviews.json',reviews)
    p=cat/'ADDITIONAL_SOURCES.jsonl';rows=[json.loads(l) for l in p.read_text('utf8').splitlines() if l]
    if not any(r['dataset_id']==key for r in rows):rows.append({'dataset_id':key,'record_id':key,'title':'BreathMetrics author humanAirflow example vector',
       'source_url':'https://github.com/zelanolab/breathmetrics','status':'NUMERIC_EXAMPLE_VERIFIED_ACQUISITION_PROVENANCE_PARTIAL','license':None,'checked_date':'2026-12-07'})
    p.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf8')
    dump(out/'PRIMARY_SEARCH_REVIEW.json',{'date':'2026-12-07','search_scope':'Primary paper supplements, Mendeley, Stanford, OSF and author GitHub',
      'items':[{'source':'MENDELEY_THERMISTOR7','source_url':'https://data.mendeley.com/datasets/xzjbv2h943/2','decision':'Existing thermistor source; known API/page access hold, no unchanged-route retries.'},
               {'source':'NEURAL_BREATHING','source_url':'https://doi.org/10.5281/zenodo.19502572','decision':'Existing source; published coherence results do not make protected original recordings public.'},
               {'source':'WOW_RESPIRATION / TEXHYPE','source_url':'https://www.mdpi.com/2079-9292/15/8/1646','decision':'Paper returns two already-held sources; no duplicate source/participant increments.'},
               {'source':'STANFORD_OLFACTORY_2026','source_url':'https://doi.org/10.25740/gs394xq8865','decision':'New processed-only paper lead, native endpoint TLS hold persisted; actual files zero.'},
               {'source':key,'source_url':'https://github.com/zelanolab/breathmetrics','decision':'One author MAT numerically verified, acquisition identity unresolved, no clinical record count.'},
               {'source':'PUPIL_RESP_OSF_NK7ZH','source_url':'https://pmc.ncbi.nlm.nih.gov/articles/PMC11908488/','decision':'Ordinary OSF endpoint401; exact paper-published read-only link allows metadata/file listing. Preprocessed first-container schema inspection continues in round027; not yet admitted.'}],
      'unique_new_clinical_supervised_records':0})
    summary={'date':'2026-12-07','status':'CHECKPOINT_COMPLETE_CONTINUE_COLLECTION','batch_completion_is_not_stop':True,
       'new_source_cards':1,'new_author_waveform_examples_acquired':1,'waveform_samples':660001,
       'example_time_span_seconds':660.0,'independent_participant_records_newly_confirmed':0,
       'raw_rehosted_files':0,'existing_record_restorations':0,'existing_1475_repairs':0,
       'strict_training_nights_added':0,'clinical_supervision_windows_added':0,'new_TimeBase_evaluations':0,'next_round':'round027/WORKLIST.json'}
    dump(out/'SUMMARY.json',summary)
    (out/'README.md').write_text('''# 第26轮：核查作者呼吸样例，避免把工具箱例子当新队列

BreathMetrics作者MAT仅含resp和srate，660,001点、1000Hz的全部原值通过独立解码。作者把它用作humanAirflow例子，但MAT没有人员、传感器型号或物理单位，因此仅登记1个波形样例，不登记新增独立临床记录。许可未明确，原件留研究缓存。

前轮PEEP的3个完整公开文件回读核哈希通过。论文搜索命中已有来源时不重复采集；新的OSF论文共享链接可以访问预处理数据清单，下一轮先核首个容器实际是否含呼吸波形。

[样例README](../../../partially_compatible/BREATHMETRICS_SAMPLE/README.md) · [搜索去重记录](PRIMARY_SEARCH_REVIEW.json) · [分类统计](SUMMARY.json) · [下一轮](../round027/WORKLIST.json)
''',encoding='utf8')
    w=json.loads((out/'WORKLIST.json').read_text('utf8'));w['status']='CHECKPOINT_COMPLETE_ADVANCE';w['tasks'][0]['status']='COMPLETE_EXAMPLE_NUMERIC_AUDIT_PROVENANCE_PARTIAL';w['tasks'][-1]['status']='CONTINUED_ROUND027';dump(out/'WORKLIST.json',w)
    tasks=[{'priority':1,'source':'PUPIL_RESP_OSF_NK7ZH','status':'FIRST_CONTAINER_SCHEMA_PREFLIGHT_RUNNING',
            'action':'Inspect first experiment container before any expansion; raw data require request per paper, public-share files are preprocessed. If actual waveforms exist, fixed first/middle/last participants within disclosed container; retain whole-release pilot incomplete.'},
           {'priority':2,'source':'PRIMARY_ACQUISITION_SEARCH','status':'RUNNING',
            'action':'Continue small primary human airflow and acquisition-condition sources; provenance, waveform versus feature distinction, and known DOI/hold checks before bulk downloads.'}]
    dump(cat/'round027/WORKLIST.json',{'status':'RUNNING','batch_completion_is_not_stop':True,'tasks':tasks})
    root=json.loads((cat/'WORKLIST.json').read_text('utf8'));root.update(latest_completed_round='round026/SUMMARY.json',latest_checkpoint='round026/SUMMARY.json',current_round='round027/WORKLIST.json',next_batch=tasks);dump(cat/'WORKLIST.json',root)
    print(json.dumps(summary),flush=True)


if __name__=='__main__':main()
