"""Save completed native pilot work while the larger WWBS acquisition continues."""
import json,os
from pathlib import Path
from stage_two_tier_payloads import REPO,dump,sha


def main():
    cat=REPO/'dataset/catalog/two_tier';out=cat/'round012'
    for source,mfile in [('EMOWEAR','EMOWEAR_download_manifest.json'),('RESPIRATOR_TRAINING','RESPIRATOR_TRAINING_download_manifest.json')]:
        m=json.loads((out/mfile).read_text('utf8'));base=REPO/'dataset/partially_compatible'/source;files=[]
        for item in m['files']:
            src=REPO/item['cache_path'];assert src.stat().st_size==item['bytes'] and sha(src)==item['sha256']
            rel=Path(item['member']).relative_to('raw') if source=='EMOWEAR' else Path(item['filename']);dst=(base/'data'/rel).resolve();dst.relative_to((base/'data').resolve());dst.parent.mkdir(parents=True,exist_ok=True)
            if not dst.exists():os.link(src,dst)
            assert sha(dst)==item['sha256']
            files.append({'path':dst.relative_to(REPO).as_posix(),'bytes':item['bytes'],'sha256':item['sha256'],'source_url':m.get('source_url',item.get('url')),'storage':'git_lfs','local_body_verified':True,'source_archive_member':item.get('member')})
        dump(base/'PAYLOADS.json',{'source':source,'files':files,'files_count':len(files),'bytes':sum(x['bytes'] for x in files),'remote_body_verification':'Local staging; see public readback after upload.'})
        (base/'.gitattributes').write_text('data/** filter=lfs diff=lfs merge=lfs -text\n',encoding='ascii',newline='\n')
    content={
    'EMOWEAR':('原生胸带呼吸/ECG 与腕带 BVP 三人配对已核，缺模型气流/血氧/独立腹带及临床事件','EMOWEAR_native_audit.json','''# EmoWear — native chest and wrist sensor pilot

**部分符合：3 人的原生胸带与腕带 ZIP 已取得并核查；没有当前 TimeBase 所需四通道和人工睡眠呼吸事件。**

[Zenodo 官方发布](https://zenodo.org/records/10407279) · [原论文](https://doi.org/10.1038/s41597-024-03429-3)，Rahmani、Symons、Sobhani、Berkvens、Weyn，University of Antwerp / imec，CC-BY-4.0。

| 项目 | 来源和实测结果 |
|---|---|
| 全库背景 | 49 人观看情绪视频，另含走路、说话、饮水任务；清醒实验，不是整夜 PSG |
| 固定抽样 | 原始 BH3 目录排序首/中/末：01-9TZK、25-9VNK、49-9WEW；每人 bh3.zip、e4.zip，共 6 个完整成员 |
| 胸带原生采集 | Zephyr BioHarness 3：RESP 25 Hz，ECG 250 Hz；CSV 带逐点设备时间戳 |
| 实际呼吸时长 | 首末点跨度 5200.96、6319.96、7009.96 秒；分别 130025、158000、175250 点 |
| 时间与数值 | 三条 RESP 步长均 40 ms，ECG 均 4 ms，没有逆序或重复时间；RESP 未出现作者声明的无效哨兵 0 或 16777216 |
| 腕带 | Empatica E4 BVP 64 Hz，326810、385946、447678 点；仅起点 UTC 与名义采样率，没有逐点实际时钟，BVP 不是 SpO2 |
| 标注含义 | BH3 Event_Data 是自检、佩戴、算法或按钮日志，不是人工 apnea/hypopnea；BB 是设备估计的呼吸间期且时间列全部为空，不擅自补造事件时间 |

三人原生 RESP/ECG/BVP 的完整数组组合无精确重复；未完成跨队列或完整训练集去重。BH3 本地时钟未声明时区，E4 使用 UTC，**本轮没有强行同步两台设备**。作者另发布的清洗同步版和 MAT 版是同一批采集的衍生版本，未重复计数。

原件来自 6.49 GB raw.zip 的指定完整成员：核对固定发布前后文件 ID/体积/作者校验信息，所有选定成员 CRC 和内部 ZIP 全部 CRC 通过，保存 SHA256；整份父压缩包 MD5 未验证。数值核查覆盖 RESP、ECG、BVP，其他原包模态保留，不宣称逐路标定完成。

本次获得 3 人原生配对片段；严格训练夜、临床事件监督窗口及新模型实验均为 0。缺少实测气流、SpO2、独立腹带和临床呼吸事件，不能直接作为当前模型评估集。

## 文件与读取

data/ 保留参与者目录和原始两个 ZIP，不重复展开大文件。[原件清单](PAYLOADS.json)。

```python
from dataset.scripts.emowear_native_reader import read_bh3_waveform, read_e4_bvp
r = read_bh3_waveform('dataset/partially_compatible/EMOWEAR/data/01-9TZK/bh3.zip', 'RESP')
# 原生设备时轴、原 ADC 值及无效样本掩码；不生成临床事件。
```

[逐记录核查](../../catalog/two_tier/round012/EMOWEAR_native_audit.json) · [获取依据](../../catalog/two_tier/round012/EMOWEAR_download_manifest.json) · [来源身份](metadata.json)
'''),
    'RESPIRATOR_TRAINING':('公开两份生理参数/控制表已核；没有原始波形，1000 行不能计作1000个sample','RESPIRATOR_TRAINING_table_audit.json','''# Human Respiration Dataset — ventilator control tables

**部分符合、仅参数表：2 个公开 CSV 已下载核验，不是原始 PSG 或原生呼吸波形。**

[Zenodo 来源](https://zenodo.org/records/7324274) · [论文](https://f1000research.com/articles/11-1570/v1)，Pulido Morales、Buitrago Romero、Ardila Sanchez、Yepes-Calderon；CC-BY-4.0。

| 文件 | 实际内容 | 计数边界 |
|---|---|---|
| trainingDS.csv | 1000 行 id、hr、ox、pp、ctrl 参数/控制配方 | 论文称来自 Genesis S.A.S 的 ICU 记录；未提供可确认独立人数的 ID，不能计成 1000 人或原始夜 |
| patientA_30secs.csv | 10 行心率、血氧、压力和控制频率 | 作者描述为一位清醒健康志愿作者的 5 分钟演示，每 30 秒更新；不是连续原始信号 |

两个文件均与作者 MD5 一致，完整行未发现精确重复。没有逐点波形时间戳、睡眠分期或人工呼吸暂停区间。仅凭四个数字字段，不能把它映射为气流、SpO2、胸带、腹带四通道。

可用于了解论文的参数与控制变量，临床效能未在本库验证。原始波形记录、严格训练夜、事件监督窗口、新 TimeBase 实验均为 0；跨源和完整训练集去重未完成。

## 文件与读取

原件在 data/，标准 Python csv.DictReader 即可读取；保留原列名，不把表格行转成生理窗口。

[文件与哈希](PAYLOADS.json) · [表格核查](../../catalog/two_tier/round012/RESPIRATOR_TRAINING_table_audit.json) · [来源身份](metadata.json)
''')}
    reviews=json.loads((cat/'source_reviews.json').read_text('utf8'))
    for key,(reason,evidence,txt) in content.items():reviews[key]={'entry_kind':'adapted_or_downloaded_dataset','reason_labels':[reason],'latest_review':{'date':'2026-12-06','round':'catalog/two_tier/round012','evidence':[evidence],'strict_training_nights_added':0,'full_training_dedup_completed':False},'readme_markdown':txt}
    dump(cat/'source_reviews.json',reviews)
    p=cat/'ADDITIONAL_SOURCES.jsonl';rows=[json.loads(x) for x in p.read_text('utf8').splitlines() if x]
    for key,title,url in [('EMOWEAR','EmoWear native chest and wrist sensor pilot','https://zenodo.org/records/10407279'),('RESPIRATOR_TRAINING','Human Respiration Dataset - ventilator control tables','https://zenodo.org/records/7324274')]:
        if not any(x['dataset_id']==key for x in rows):rows.append({'dataset_id':key,'record_id':key,'title':title,'source_url':url,'license':'CC-BY-4.0','status':'PARTIAL_PILOT_AUDITED' if key=='EMOWEAR' else 'PARAMETER_TABLES_ONLY_NO_RAW_WAVEFORM','checked_date':'2026-12-06'})
    p.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf8')
    dump(out/'SUMMARY.json',{'status':'INTERMEDIATE_CHECKPOINT_WWBS_DOWNLOAD_CONTINUES','batch_completion_is_not_stop':True,'new_source_identities':2,'native_paired_participant_pilots_added':3,'tabular_sources_verified':1,'public_original_archive_or_table_files_staged':8,'table_rows_not_records':True,'strict_training_nights_added':0,'existing_1475_repairs':0,'new_TimeBase_evaluations':0,'full_training_dedup_completed':False,'WWBS_raw_status':'DOWNLOAD_IN_PROGRESS_NOT_COUNTED'})
    w=json.loads((cat/'WORKLIST.json').read_text('utf8'));w['latest_checkpoint']='round012/SUMMARY.json';dump(cat/'WORKLIST.json',w)
    print('Round012 intermediate checkpoint; remaining WWBS and broader search continue.')


if __name__=='__main__':main()
