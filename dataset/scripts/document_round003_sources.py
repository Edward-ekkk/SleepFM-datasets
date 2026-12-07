"""Stage inspected PhysioNet pilot originals and keep the continuous queue moving."""
import json,os
from pathlib import Path
from stage_two_tier_payloads import REPO,dump,sha

def main():
    root=REPO/'dataset';cat=root/'catalog/two_tier';out=cat/'round003';cache=REPO/'private_cache/two_tier_round003'
    manifest=json.loads((out/'DOWNLOAD_MANIFEST.json').read_text('utf8'));assert not manifest['errors']
    for source,folderid in [('cebsdb','github_1359042545'),('sleep-edfx','SLEEP_EDF')]:
        folder=root/'partially_compatible'/folderid;files=[]
        for r in [r for r in manifest['files'] if r['source']==source]:
            p=cache/r['path'];assert sha(p)==r['sha256'];dest=folder/'data'/Path(*Path(r['path']).parts[1:]);dest.parent.mkdir(parents=True,exist_ok=True)
            if not dest.exists():os.link(p,dest)
            files.append({'path':dest.relative_to(REPO).as_posix(),'bytes':r['bytes'],'sha256':r['sha256'],'source_url':r['url'],'storage':'git_lfs','role':'original_published_signal_annotation_or_support_file'})
        # Retain complete official checksums so users can reproduce the same selection.
        p=cache/(source+'_SHA256SUMS.txt');dest=folder/'data/SHA256SUMS.txt'
        if not dest.exists():os.link(p,dest)
        files.append({'path':dest.relative_to(REPO).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p),'source_url':f'https://physionet.org/files/{source}/1.0.0/SHA256SUMS.txt','storage':'git_lfs','role':'publisher_checksum_manifest'})
        dump(folder/'PAYLOADS.json',{'source':folderid,'files':files,'files_count':len(files),'bytes':sum(r['bytes'] for r in files)})
        (folder/'.gitattributes').write_text('data/** filter=lfs diff=lfs merge=lfs -text\n',encoding='ascii')
    reviews=json.loads((cat/'source_reviews.json').read_text('utf8'))
    text='''# CEBSDB — ECG、呼吸带与心震图

**部分符合：固定选取的 3 条原始记录和配套心搏标注已下载并核查；属于清醒实验，缺少 TimeBase 所需四通道及呼吸事件真值。**

[PhysioNet 原始来源](https://physionet.org/content/cebsdb/1.0.0/) · 官方 DOI 10.13026/C2KW23 · ODC-By-1.0，无需申请。Miguel Ángel García-González、Ariadna Argelagós-Palau 等在西班牙加泰罗尼亚理工大学采集。此目录沿用最初 GitHub 线索编号；本次下载来自 PhysioNet，不把镜像另算队列。

作者全库 20 人、60 条记录，每人基线/听音乐/结束三个阶段，仰卧且保持清醒。当前只下载 b001、m018、p020，分别是作者 1、18、20 号受试者，不能写成已下载全库。

| 记录 | 实际秒数 | 心搏标记数 | 采集条件 |
|---|---:|---:|---|
| b001 | 272.01 | 596 | 基线 |
| m018 | 3000 | 8210 | 听音乐；作者记录第 34–38 分钟 ECG II 接触不良 |
| p020 | 300 | 676 | 音乐结束 |

Biopac MP36 同步记录 ECG I、ECG II、SS5LB 胸部压阻呼吸带和 LIS344ALH 心震图，存储 5 kHz。虽然恰好有四列，它们并非气流、SpO2、胸带、腹带。`.atr` 是心搏标记，不能当呼吸暂停标注。接触不良是 ECG 条件，也不能自动解释为气流掉线。

完整文件 SHA256 与官方清单一致；字节数和每通道 WFDB 校验和通过。三条头部的初值字段均写 0，与实际首样本不同，保留这项源头不一致；诊断读取不修改头部、不移动样本。独立 WFDB 6.1.0 对照首/中/末数值一致，心搏轴递增且在范围内。逐通道全长哈希未发现抽样三条中的同通道完全重复；训练全集和同人跨队列去重尚未完成。

## 原件与读取

`data/` 内含原始 `.dat/.hea/.atr` 和作者说明、官方校验表；使用 Git LFS 获取实际文件。[PAYLOADS.json](PAYLOADS.json)。

```python
from dataset.scripts.partial_signal_readers import read_wfdb16
r = read_wfdb16('dataset/partially_compatible/github_1359042545/data/b001',
                require_initial_sample=False)  # 诊断模式，返回 initial_sample_mismatches
```

默认严格模式会拒绝上述初值不一致；诊断模式仍强制完整字节数与通道校验和。当前用途是呼吸带/心震图/ECG 方法及已记录接触问题研究。睡眠事件监督窗口、严格训练新增为 0；未运行 TimeBase。

[逐记录证据](../../catalog/two_tier/round003/CEBSDB_native_audit.json) · [读取核查脚本](../../scripts/audit_physionet_partial_round003.py) · [返回目录](../README.md)
'''
    (root/'partially_compatible/github_1359042545/README.md').write_text(text,encoding='utf8')
    reviews['github:1359042545']={'entry_kind':'adapted_or_downloaded_dataset','reason_labels':['原源 3 条清醒 ECG/呼吸带/心震图核验；非模型四通道，缺呼吸事件'],'latest_review':{'date':'2026-12-06','round':'catalog/two_tier/round003','evidence':['CEBSDB_native_audit.json'],'strict_training_nights_added':0},'readme_markdown':text}
    text='''# Sleep-EDF Expanded — 低采样率口鼻呼吸与人工分期

**部分符合：3 个固定抽样 PSG 与人工分期配对已完整下载、核查；口鼻呼吸原始存储仅 1 Hz，缺完整四通道和人工呼吸事件。**

[PhysioNet 原始来源](https://physionet.org/content/sleep-edfx/1.0.0/) · Bob Kemp 等 · ODC-By-1.0，无需申请。全库发布 197 条记录，不是 197 人；本目录只持有下表 3 条 Sleep Cassette 记录及配套标注，不代表全库已验证。

| 记录 | 实际波形小时 | 呼吸存储频率 | 波形结束后的未知分期 |
|---|---:|---:|---:|
| SC4001E0 | 22.083 | 1 Hz | 6900 秒 |
| SC4401E0 | 21.917 | 1 Hz | 7500 秒 |
| SC4822G0 | 23.417 | 1 Hz | 2100 秒 |

作者研究包含家庭磁带记录及另一组医院实验，本次只核查家庭磁带部分。原始通道有 EEG、EOG、口鼻呼吸、下颏肌电包络、体温和事件标记；缺 SpO2 及独立胸腹两带。1 Hz 呼吸不具有 32 Hz 的原始信息，插值不能补回高频内容。

所有下载体均匹配官方 SHA256；经典 EDF 完整字节数、原生定标与独立 pyEDFlib 首/中/末对照通过。PSG 与 hypnogram 的头部起点相同，分期不重叠；作者未知分期可延伸至整日 24 小时，波形已经结束的部分保留原标注并在覆盖统计中明确截取交集，不能填造波形。R&K 分期 1–4、REM、清醒、运动或未知不是 apnea/hypopnea 真值。

本次未发现 3 个 PSG 的完整文件重复；原始通道哈希已保存。完整训练集、同人多夜和局部重叠去重未完成。表中是整段记录跨度，包括清醒，不是人工睡眠时长或可监督时长。

## 原件与读取

原始 EDF、hypnogram 和官方说明表位于 `data/`，通过 Git LFS 保存；[文件与校验值](PAYLOADS.json)。

```python
from dataset.scripts.sleep_edf_partial_reader import read_sleep_edf_partial
r = read_sleep_edf_partial(
    'dataset/partially_compatible/SLEEP_EDF/data/sleep-cassette/SC4001E0-PSG.edf',
    'dataset/partially_compatible/SLEEP_EDF/data/sleep-cassette/SC4001EC-Hypnogram.edf')
```

读取器保留实际 1 Hz 呼吸和完整分期原表；起点不一致、不同记录配对或缺原始呼吸导联会报错。当前用途是低采样率信号和分期方法研究；事件监督窗口、严格训练新增为 0，不能直接评估当前四通道 TimeBase 的 AHI ACC。

[逐记录核查](../../catalog/two_tier/round003/SLEEP_EDF_native_audit.json) · [读取器](../../scripts/sleep_edf_partial_reader.py) · [返回目录](../README.md)
'''
    (root/'partially_compatible/SLEEP_EDF/README.md').write_text(text,encoding='utf8')
    reviews['SLEEP_EDF']={'entry_kind':'adapted_or_downloaded_dataset','reason_labels':['3 条 PSG/人工分期配对原件核验；呼吸 1 Hz，缺血氧/胸腹带/呼吸事件'],'latest_review':{'date':'2026-12-06','round':'catalog/two_tier/round003','evidence':['SLEEP_EDF_native_audit.json'],'strict_training_nights_added':0},'readme_markdown':text}
    dump(cat/'source_reviews.json',reviews)
    additional=cat/'ADDITIONAL_SOURCES.jsonl';rows=[json.loads(l) for l in additional.read_text('utf8').splitlines() if l]
    item={'dataset_id':'github:1359042545','record_id':'PHYSIONET-CEBSDB-1.0.0','title':'Combined measurement of ECG, Breathing and Seismocardiograms (CEBSDB)','source_url':'https://physionet.org/content/cebsdb/1.0.0/','doi':'10.13026/C2KW23','known_source_aliases':[{'source_url':'https://github.com/biometric-community/MIT-BIH-Combined-measurement-of-ECG-Breathing-and-Seismocardiograms'}],'license':'ODC-By-1.0','status':'THREE_ORIGINALS_DOWNLOADED_NATIVE_AUDITED_PARTIAL_ONLY'}
    rows=[r for r in rows if r.get('record_id')!=item['record_id']]+[item];additional.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf8')
    dump(out/'SUMMARY.json',{'status':'PILOTS_VERIFIED_CONTINUE_ROUND004','batch_completion_is_not_stop':True,'existing_source_cards_reopened':2,'new_independent_dataset_discoveries':0,'CEBSDB_original_records':3,'CEBSDB_sleep_nights':0,'SLEEP_EDF_original_PSG_records':3,'files_staged_including_checksums':23,'new_strict_training_nights':0,'existing_1475_pool_repairs':0,'full_training_dedup_completed':False,'model_inference_performed':False,'next_round':'round004'})
    (out/'README.md').write_text('''# 第三批检查点：PhysioNet 部分来源

CEBSDB 固定 3 条清醒记录、Sleep-EDF 固定 3 条 PSG/分期配对完成下载和原生读取核验，均归入部分符合。23 个文件包括波形、标注、作者说明和校验清单，不是 23 夜。严格准入、旧池修复和模型新实验均为 0。

[CEBSDB](../../../partially_compatible/github_1359042545/README.md) 保留头部初值与实际样本不一致；[Sleep-EDF](../../../partially_compatible/SLEEP_EDF/README.md) 保留 1 Hz 呼吸限制及超出波形范围的未知分期。读取器不伪造呼吸事件。

本轮完成不停止，第四批 Zenodo 传感器原件已取得并继续逐条检查。

[统计](SUMMARY.json) · [下载体清单](DOWNLOAD_MANIFEST.json) · [连续工作清单](../WORKLIST.json)
''',encoding='utf8')
    dump(out/'WORKLIST.json',{'status':'NATIVE_PILOTS_COMPLETE_CONTINUE_NEXT_ROUND','batch_completion_is_not_stop':True,'tasks':[{'id':'CEBSDB_fixed_three','status':'VERIFIED_PARTIAL'},{'id':'Sleep_EDF_fixed_three','status':'VERIFIED_PARTIAL'},{'id':'further_non_github_search','status':'RUNNING_ROUND004'}]})
    work=json.loads((cat/'WORKLIST.json').read_text('utf8'));work.update(current_round='round004/WORKLIST.json',latest_completed_round='round003/SUMMARY.json',latest_checkpoint='round003/SUMMARY.json');dump(cat/'WORKLIST.json',work)
    dump(cat/'round004/WORKLIST.json',{'status':'RUNNING','batch_completion_is_not_stop':True,'tasks':[{'id':'LIG_89_original_signals','status':'PILOT_PASS_EXPANSION_RUNNING'},{'id':'THREE_BELT_104','status':'PILOT_PASS_ALL_WORKBOOK_AUDIT_RUNNING'},{'id':'next_source_search','status':'CONTINUE_AFTER_CHECKPOINT'}]})
    print('Two partial-source cards staged; queue continues to round004.',flush=True)

if __name__=='__main__':main()
