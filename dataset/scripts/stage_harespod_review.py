"""Retain both normal and incomplete author-release branches without unit inflation."""
import json,os
from stage_two_tier_payloads import REPO,dump,sha


def main():
    cat=REPO/'dataset/catalog/two_tier';out=cat/'round020';key='HARESPOD_6623344'
    a=json.loads((out/'HARESPOD_full_release_audit.json').read_text('utf8'));assert a['record_groups']==23
    m=json.loads((out/'HARESPOD_download_manifest.json').read_text('utf8'));base=REPO/'dataset/partially_compatible'/key;base.mkdir(exist_ok=True)
    files=[]
    for f in m['files']:
        if f['filename']=='Codes_Arch.7z':continue
        src=REPO/f['cache_path'];dst=base/'data'/f['filename'];dst.parent.mkdir(parents=True,exist_ok=True);assert sha(src)==f['sha256']
        if not dst.exists():os.link(src,dst)
        assert sha(dst)==f['sha256'];files.append({**f,'path':dst.relative_to(REPO).as_posix(),'storage':'git_lfs','local_body_verified':True})
    dump(base/'PAYLOADS.json',{'source':key,'files':files,'files_count':len(files),'bytes':sum(f['bytes'] for f in files),
         'main_release_groups':15,'incomplete_release_groups':8,'numerically_audited_record_groups':23,
         'author_release_is_processed_not_original_ADC':True,'split_release_is_derivative_not_another_cohort':True})
    dump(base/'AUXILIARY_LOCAL_ONLY.json',{'files':[x for x in m['files'] if x['filename']=='Codes_Arch.7z'],
         'reason':'Auxiliary author programs retained in research cache; preprocessing scripts inspected, no author program or executable run.'})
    (base/'.gitattributes').write_text('data/** filter=lfs diff=lfs merge=lfs -text\n',encoding='ascii')
    (base/'NOTICE.md').write_text('''Harespod: Xi Zhang, Hui Yang and colleagues. Source collection https://doi.org/10.6084/m9.figshare.c.6623344.v1 . The individual Figshare deposits for continuous data, incomplete data and instructions explicitly use CC0: https://creativecommons.org/publicdomain/zero/1.0/ . Please cite https://doi.org/10.1038/s41597-024-03065-x and the original dataset. Original 7z and Markdown bytes are unchanged. Signal processing was performed by the original authors and must not be mistaken for processing-free acquisition.
''',encoding='utf8')
    reviews=json.loads((cat/'source_reviews.json').read_text('utf8'))
    reviews[key]={'entry_kind':'adapted_or_downloaded_dataset',
      'reason_labels':['原排除来源恢复：15主组+8不完整组全部数值已核；发布信号已插值/滤波/归一化，6组高度标记有8小时偏差'],
      'latest_review':{'date':'2026-12-07','round':'catalog/two_tier/round020','evidence':['HARESPOD_full_release_audit.json','HARESPOD_complete_member_hashes.json'],
                       'strict_training_nights_added':0,'full_training_dedup_completed':False},
      'readme_markdown':'''# Harespod — continuous and incomplete released records

**部分符合：此前因通道不足排除的来源已经恢复原件。取得15组主库和8组“不完整”数据，固定3组试读后完成全部23组、115个信号文件的逐点数值检查。它们是作者发布的处理后记录，不是23个睡眠夜。**

[官方集合](https://doi.org/10.6084/m9.figshare.c.6623344.v1) · [论文](https://doi.org/10.1038/s41597-024-03065-x) · [许可和引用](NOTICE.md)。Xi Zhang、Hui Yang等、西北工业大学的低压舱模拟高原实验，使用BerryMed监护设备。原说明列23人、其中8组低质量及2次提前结束；提前结束不额外计成2人。按原始发布分组保留全部数据，不因质量差从目录删除。

## 实际拿到的内容

两个完整7z包和说明文件的官方MD5全部一致。解码得到15组主库各5路CSV及高度时间说明，另有8组不完整记录各5路CSV；共130个文件身份已保存，115个数值CSV逐行复核。先固定113a、310b、328b试读，再以流式方式核查全包，没有全量展开占用磁盘。作者分割版是同一批数据的衍生片段，未重复下载计数；代码附件仅在研究缓存静态审阅，未执行。

| 字段 | 必须保留的区别 |
|---|---|
| rsp | 阻抗呼吸，发布版本已经插值至10ms时间网格并滤波；不是鼻压、热敏或独立胸腹双带 |
| spo | 脉搏波形，不能当成SpO2浓度 |
| spv | 血氧数值。主库5cut版本已按每条原始范围归一化，0–1值不能直接解释成血氧百分数，简单乘100也不能恢复真实SpO2 |
| hr / prt | 心率/脉率；5cut版同样归一化。不完整数据还含1reorg或2resam版本，不能用同一套单位假设读取 |
| 时间 | 波形多数100Hz、数值多数1Hz，均保留实际存储时间；均匀的插值时间轴不能证明原始采集没有丢帧 |

所有115个CSV的读取与独立逐行解析一致。本次完整值哈希未发现同种信号整段重复；这不等于完成跨库裁剪/人员或训练集去重。不完整组保留作者分组，但没有原始逐点故障标签，不能把所有异常都认证成硬件故障。

## 已发现的问题与使用边界

6个主库记录（318a/b/c、321a、328a/b）的高度标记整体比信号晚约8小时，原时轴内没有标记，诊断性减8小时可使5–6个标记进入范围；尚未自动修正。部分其余记录的第一个标记也在裁剪范围外，需保留裁剪与标记时间区别。其他9个主库至少5个标记落入原时间范围。8组不完整数据没有附高度标记文件。

所有呼吸发布文件为3filt或5cut阶段，未取得未经重采样的原始呼吸。因此可研究作者保留的低质量条件、处理版本差异及相对波形，但不能用此版本单独证明真实原始掉线机制、恢复绝对血氧或估计临床AHI。高度变化标记不是人工睡眠呼吸事件。缺完整四路和临床标签，严格训练夜、事件监督窗口及新模型推理仍为0。

```python
from dataset.scripts.harespod_release_reader import read_harespod_csv, read_harespod_markers
r = read_harespod_csv('spv_5cut.csv')
# normalized_spv_must_not_be_used_as_percent_SpO2 为True；不得送作绝对血氧。
# 先用bsdtar等7z读取工具提取所需原始成员；原始压缩包保留不变。
```

[原件清单](PAYLOADS.json) · [全部23组审计](../../catalog/two_tier/round020/HARESPOD_full_release_audit.json) · [130成员身份](../../catalog/two_tier/round020/HARESPOD_complete_member_hashes.json) · [处理代码核查](../../catalog/two_tier/round020/HARESPOD_source_processing_review.json) · [读取器](../../scripts/harespod_release_reader.py) · [来源身份](metadata.json)
'''}
    dump(cat/'source_reviews.json',reviews)
    w=json.loads((out/'WORKLIST.json').read_text('utf8'))
    for task in w['tasks']:
        if task['source']=='HARESPOD':task['status']='COMPLETE23_RELEASE_GROUPS_AUDITED_PARTIAL_ONLY'
        elif task['source']=='CASE':task['status']='RAW_HEADERS_VERIFIED_PENDING_STORAGE_FOR3_PILOT'
    dump(out/'WORKLIST.json',w)
    root=json.loads((cat/'WORKLIST.json').read_text('utf8'));root['next_batch']=w['tasks'];dump(cat/'WORKLIST.json',root)
    dump(out/'HARESPOD_CHECKPOINT.json',{'source':key,'new_source_cards':0,'existing_excluded_source_with_new_acquisition':1,
         'main_groups':15,'incomplete_groups':8,'numerically_audited_groups':23,'numeric_signal_files':115,
         'strict_training_nights_added':0,'existing_1475_repairs':0,'archival_restorations':0,'new_TimeBase_evaluations':0,
         'round020_continues_with_CASE':True})
    print('Harespod restored and fully audited as a partial source; CASE queue continues.')


if __name__=='__main__':main()
