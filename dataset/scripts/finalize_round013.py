"""Publish completed native partial-use sources and preserve alias/count boundaries."""
import json
import os
from pathlib import Path
from stage_two_tier_payloads import REPO, dump, sha


def main():
    cat = REPO / 'dataset/catalog/two_tier'; out = cat / 'round013'
    sr = json.loads((out / 'SHAFIQ_native_audit.json').read_text('utf8'))
    mm = json.loads((out / 'MMW_REFERENCE_native_audit.json').read_text('utf8'))
    assert sr['stored_trial_members_audited'] > 0 and mm['paired_records'] == 6
    manifests = {}
    m = json.loads((out / 'MMW_REFERENCE_download_manifest.json').read_text('utf8'))
    book = json.loads((out / 'MMW_REFERENCE_parameter_workbook_receipt.json').read_text('utf8'))
    if not any(f['filename'] == 'Subject Information.xlsx' for f in m['files']):
        m['files'].append({'filename': 'Subject Information.xlsx', 'source_directory': '',
                           'bytes': book['bytes'], 'sha256': book['sha256'], 'url': book['url'],
                           'publisher_md5_verified': book['publisher_checksum_match'], 'cache_path': book['cache_path']})
        dump(out / 'MMW_REFERENCE_download_manifest.json', m)
    for source, manifest in [('DC-d9b36b9171bd', 'SHAFIQ_download_manifest.json'), ('DC-99f0ff27f77f', 'MMW_REFERENCE_download_manifest.json')]:
        m = json.loads((out / manifest).read_text('utf8')); base = REPO / 'dataset/partially_compatible' / source; files = []
        for f in m['files']:
            src = REPO / f['cache_path']; dst = (base / 'data' / f.get('source_directory', '') / f['filename']).resolve()
            dst.relative_to((base / 'data').resolve())
            assert src.stat().st_size == f['bytes'] and sha(src) == f['sha256']
            dst.parent.mkdir(parents=True, exist_ok=True)
            if not dst.exists(): os.link(src, dst)
            assert sha(dst) == f['sha256']
            files.append({'path': dst.relative_to(REPO).as_posix(), 'bytes': f['bytes'], 'sha256': f['sha256'],
                          'source_url': f['url'], 'storage': 'git_lfs', 'local_body_verified': True, 'publisher_md5_verified': True})
        dump(base / 'PAYLOADS.json', {'source': source, 'files': files, 'files_count': len(files), 'bytes': sum(f['bytes'] for f in files),
                                    'remote_body_verification': 'See round013/PUBLIC_BODY_READBACK.json after upload.'})
        (base / '.gitattributes').write_text('data/** filter=lfs diff=lfs merge=lfs -text\n', encoding='ascii')
        manifests[source] = files
    trials = sr['stored_trial_members_audited']
    archive_text = '、'.join(a['archive'] + '：' + str(a['mat_members']) + ' 条' for a in sr['archives'])
    duration = [r['duration_samples_over_fs_seconds'] for r in sr['records']]
    unusual = [(r['record'], r['vicon_shape'][0]) for r in sr['records'] if not r['vicon_documented_60_row_layout_matches']]
    missing_offset = sum('ofst' in r['missing_documented_fields'] for r in sr['records'])
    hold_missing = sum('s_pos' in r['missing_documented_fields'] or 'e_pos' in r['missing_documented_fields'] for r in sr['records'])
    reviews = json.loads((cat / 'source_reviews.json').read_text('utf8'))
    text = f'''# Shafiq chest-motion dataset — nasal thermal, strain belt and optical motion

**部分符合：当前实际取得 {len(sr['archives'])} 个原始 ZIP，共 {trials} 个 MAT 实验片段，均完成数组和成员 CRC 核查。没有临床睡眠事件监督，不能直接作为当前 TimeBase 的完整输入。**

[Figshare 官方合集](https://springernature.figshare.com/collections/3258022) · [论文](https://doi.org/10.1038/sdata.2017.52) · [作者代码](https://github.com/gshafiq/SData_CDM)，Ghufran Shafiq、Kalyana C. Veluvolu，Kyungpook National University。原始数据发布许可 CC0；代码另有自身许可。

| 项目 | 取得和核查结果 |
|---|---|
| 采集背景 | 论文报告 11 名男性完成清醒仰卧、自由呼吸、主动屏气、不规则呼吸和运动后恢复；不是整夜睡眠 PSG |
| 本库原件 | {archive_text}；四个条件包属于同一队列，不计为四个独立数据集 |
| 生理数组 | mp36_s 四行依次为手持按钮、胸部应变带、ECG Lead II、鼻部热敏；这四行不等于模型的气流/SpO2/胸/腹四路 |
| 采样和时长 | 原生 100 Hz，实际片段 {min(duration):.2f}–{max(duration):.2f} 秒；名义相对时间从首个存储点设为零，没有原始逐点时戳 |
| 运动坐标 | vicon_s 保留全部原始行；{len(unusual)} 条不符合论文描述的 60 行布局，具体文件见审计，读取器不强行映射这些行的标记身份 |
| 实际缺失 | 72 条生理四行均为有限值；Free_T14 的光学坐标约 2.03% 为非有限值，保留原始缺口，未认证其硬件成因 |
| 事件/同步缺项 | {missing_offset}/{trials} 条缺少文中 ofst；已取的 {hold_missing} 条屏气片段缺 s_pos/e_pos。按钮仍是原始信号，未自动生成事件区间 |

已核片段的数值、原数组哈希和形状逐条保存在审计；读取器与独立直接 MAT 读取的生理四行逐点一致。论文描述某些松带片段失真，本库保留作者所述条件和原值，不将其直接标成已认证的削顶或掉线。热敏只有一条，没有同步鼻压，不能单独据此评估鼻压与热敏替换的差异。

当前完整组合数组精确重复组 {len(sr['whole_array_exact_duplicate_groups'])}；这不是完整训练集、时移裁剪或人员去重。原论文说明 S1–S9 与其早期工作重合，不能把前后论文重复计人。缺少 SpO2、独立腹带、人工临床事件及已核整夜分期；严格准入夜和临床监督窗口新增为 0，没有运行 TimeBase。

## 原件与读取

data/ 保存作者 ZIP 原字节，不另生成大量解压副本；均与官方 MD5 匹配。[文件清单](PAYLOADS.json)。

```python
from dataset.scripts.shafiq_native_reader import read_shafiq_trial
r = read_shafiq_trial(
    'dataset/partially_compatible/DC-d9b36b9171bd/data/Breath Hold.zip',
    'Breath Hold/Hold_T1.mat')
# r['signals']['nasal_thermal'] 与 r['signals']['sternal_effort_belt']
# 原幅值、名义时间和缺项标记；不补造人工事件。
```

[完整审计](../../catalog/two_tier/round013/SHAFIQ_native_audit.json) · [读取器](../../scripts/shafiq_native_reader.py) · [作者通道映射代码依据](../../catalog/two_tier/round013/SHAFIQ_author_reader_evidence.json) · [来源身份](metadata.json)
'''
    reviews['DC-d9b36b9171bd'] = {'entry_kind': 'adapted_or_downloaded_dataset', 'catalog_title': 'Shafiq multimodal chest motion and nasal thermal dataset',
        'reason_labels': [f'{trials} 个原始短实验片段已核；热敏/胸带有实际波形，缺血氧/腹带和临床事件'],
        'latest_review': {'date': '2026-12-07', 'round': 'catalog/two_tier/round013', 'evidence': ['SHAFIQ_native_audit.json'], 'strict_training_nights_added': 0, 'full_training_dedup_completed': False}, 'readme_markdown': text}
    for alias, title in [('DC-af2cd075d038', 'Irregular Breathing.zip'), ('DC-d25db6fd73d2', 'Post Exercise.zip')]:
        reviews[alias] = {'entry_kind': 'non_dataset_or_derivative_search_hit', 'canonical_source_id': 'DC-d9b36b9171bd',
            'reason_labels': ['同一 Shafiq 队列的条件子包；原件和核查集中归档，不另计来源或参与者'],
            'latest_review': {'date': '2026-12-07', 'round': 'catalog/two_tier/round013', 'evidence': ['SHAFIQ_native_audit.json'], 'strict_training_nights_added': 0, 'full_training_dedup_completed': False},
            'readme_markdown': f'''# {title} — 同一队列的条件子包

该 Figshare 条目属于 [Shafiq 胸部运动和鼻部热敏数据集](../DC-d9b36b9171bd/README.md)。原始 ZIP、文件哈希、读取代码、通道/时间和缺项核查集中保存于该主目录；这不是被删除的来源，也不单独重复计算人数或数据集。

部分符合。实验条件为清醒呼吸任务，没有已核临床睡眠呼吸事件，严格训练准入为 0。历史来源链接保留在 [metadata.json](metadata.json)。
'''}
    reviews['DC-99f0ff27f77f'] = {'entry_kind': 'adapted_or_downloaded_dataset',
        'reason_labels': ['3 人6个雷达/监护配对片段已核；pleth不是SpO2、屏气条件不是临床事件，缺模型四路'],
        'latest_review': {'date': '2026-12-07', 'round': 'catalog/two_tier/round013', 'evidence': ['MMW_REFERENCE_native_audit.json'], 'strict_training_nights_added': 0, 'full_training_dedup_completed': False},
        'readme_markdown': '''# Millimeter-wave vital sensing with clinical reference — VS dataset

**部分符合：固定抽取 3 人的静息与主动屏气条件，共 6 组配对记录、12 个 MAT，以及作者说明和参数工作簿；原件完整性、数值和读取器已核。**

[CORA 官方发布](https://doi.org/10.34810/DATA2962)，版本 1.3，CC0；Ruochen Wu、Laura Miró、Albert Aguasca 等，UPC / Hospital Germans Trias i Pujol。作者 [VS_DATASET](https://github.com/Rc-W024/VS_DATASET) 和早期 DOI 10.21227/wq68-sv85 指向相同来源，不重复计为新队列。

| 项目 | 实际取得和核查 |
|---|---|
| 全库和抽样 | 作者称 24 名健康人，由临床人员按静息和屏气协议采集；按 ID 排序首/中/末 VS01、VS13、VS24 |
| 雷达 | 自研 120 GHz FMCW；发布的 VitalSig 是胸部位移处理结果 mm，每条 40000 点，333.333 Hz；不是原始 ADC 回波 |
| 参考波形 | Mindray ECG 三导联 500 Hz、respiration 256 Hz、pleth 60 Hz；保留原始幅值，未按猜测缩放 |
| 时间轴 | 雷达有实际 t_frame（0.003–120 秒）；参考按作者 PlotVS.m 用 1/fs 到 N/fs 的名义时间，没有逐点时戳，跨设备偏移未独立认证 |
| 长度差异 | VS24_Resting 的 respiration 为 30600 点，即 119.53125 秒；其余五条呼吸均 30720 点、120 秒，不补齐尾部 |
| 数字指标 | HR 和 RR 是监护仪估值；BPS/BPM/BPD 是收缩压/平均压/舒张压，BPM 不是心率 |
| 单位缺项 | 作者工作簿称 ECG 为 mV、pleth 为 %；实测 ECG 幅值达数百且 pleth 有负数，物理标定未独立核验；pleth 不能当作 SpO2 |
| 标签 | Apnea 仅实验条件名，没有人工事件起止或睡眠分期；不能拿整段当临床阳性窗口 |

全部下载文件通过官方 MD5，原参数工作簿按 format=original 取得，和服务端转换的 tab 文件大小不同。六组完整数组无精确重复；参考波形与直接 MAT 读取逐点一致。原件可以支持雷达与参考波形研究，不能直接输入当前四通道 TimeBase；未核独立胸/腹带、实测气流和连续 SpO2。

本库获得 3 人、6 个短条件片段；不计整夜 PSG、人工事件监督窗口或新增严格训练夜。没有完成跨来源/完整训练集去重，也没有运行模型。

## 文件与读取

[原件清单及 SHA256](PAYLOADS.json)，data/ 保留作者参与者目录、README.txt 和 Subject Information.xlsx。

```python
from dataset.scripts.mmw_reference_native_reader import read_mmw_reference_pair
r = read_mmw_reference_pair(
    'dataset/partially_compatible/DC-99f0ff27f77f/data/VS01/VS01_Apnea.mat',
    'dataset/partially_compatible/DC-99f0ff27f77f/data/VS01/VS01_Apnea_Mindray.mat')
# 各路保留自身时轴、长度和幅值，不强制对齐。
```

[逐条审计](../../catalog/two_tier/round013/MMW_REFERENCE_native_audit.json) · [读取器](../../scripts/mmw_reference_native_reader.py) · [作者时间构造依据](../../catalog/two_tier/round013/MMW_author_plot_evidence.json) · [来源身份](metadata.json)
'''}
    dump(cat / 'source_reviews.json', reviews)
    summary = {'date': '2026-12-07', 'status': 'NATIVE_PARTIAL_SOURCE_AUDITS_COMPLETE_PUBLICATION_CHECKPOINT', 'batch_completion_is_not_stop': True,
        'new_independent_source_discoveries': 0, 'existing_source_cards_with_first_raw_acquisition': 2,
        'Shafiq_original_archives': len(sr['archives']), 'Shafiq_original_trials_fully_audited': trials,
        'MMW_pilot_participants': 3, 'MMW_paired_condition_records_audited': 6,
        'public_original_files_staged': sum(len(v) for v in manifests.values()),
        'clinical_event_supervision_windows_added': 0, 'strict_training_nights_added': 0,
        'existing_1475_repairs': 0, 'archival_restorations_this_round': 0, 'new_TimeBase_evaluations': 0,
        'full_training_dedup_completed': False, 'record_counts_not_summed_across_people_trials_archives': True,
        'RF_PSG20': 'OFFICIAL_DAY08_403_RECORDED_SWITCHED_SOURCE', 'next_round': 'round014/WORKLIST.json'}
    dump(out / 'SUMMARY.json', summary)
    (out / 'README.md').write_text(f'''# 第 13 轮：鼻部热敏/胸部运动与雷达参考数据

2026-12-07，继续搜集与适配部分用途原件，未增加模型实验。

| 来源 | 原件与核查 | 结论 |
|---|---|---|
| [Shafiq 胸部运动](../../../partially_compatible/DC-d9b36b9171bd/README.md) | {len(sr['archives'])} ZIP、{trials} MAT 片段全部数值核查；条件包同一队列归档 | 鼻热敏+胸带有波形，缺血氧/腹带/临床事件；保留论文与实物差异 |
| [雷达及临床参考](../../../partially_compatible/DC-99f0ff27f77f/README.md) | 3 人6组条件、12 MAT 加2份说明，逐组时间与数值已核 | 缺四路及临床事件；不将 pleth、平均血压或主动屏气误当所需标签/通道 |
| RF_PSG20 | 新一次官方 day08 请求 403 | 保存已知通道证据后换源，不重复耗时 |

新增获取、已持有原件归档恢复、旧池修复、严格准入和模型实验分别计数；没有新增严格训练夜。完整训练集去重未完成。

[计数](SUMMARY.json) · [工作清单](WORKLIST.json) · [下一轮](../round014/WORKLIST.json)
''', encoding='utf8')
    old = json.loads((out / 'WORKLIST.json').read_text('utf8')); old['status'] = 'COMPLETE_ADVANCE_TO_ROUND014'
    for task in old['tasks']:
        if task['source'] in ('SHAFIQ_CHEST', 'MMW_REFERENCE'): task['status'] = 'COMPLETE_PARTIAL_ONLY'
        elif task['source'] == 'PAPER_AND_INSTITUTIONAL_SEARCH': task['status'] = 'CONTINUE_ROUND014'
    dump(out / 'WORKLIST.json', old)
    tasks = [
        {'priority': 1, 'source': 'WESTRO_COPD_AUTHOR_RELEASE', 'status': 'AUTHOR_DRIVE_FILES_IDENTIFIED', 'action': 'Check actual author-linked EDF/NPY originals, anonymous access, channel and label semantics, and redistribution terms; paper alone says request but author README names downloads.'},
        {'priority': 2, 'source': 'DREEM_DOD', 'status': 'LOCATE_EXISTING_NATIVE_FILES_NO_REDUNDANT_DOWNLOAD', 'action': 'Reuse prior 74-file schema audits and locate held originals for partial library restoration. No quartet/clinical-event claim from staging signals.'},
        {'priority': 3, 'source': 'VORTAL', 'status': 'OFFICIAL_ACCESS_AGREEMENT_NO_FILES', 'action': 'Retain partial relevance and official agreement evidence; no public files in institutional release, no bypass or repeated identical probe.'},
        {'priority': 4, 'source': 'SWALLOWING_THERMAL', 'status': 'SUPPLEMENT_PDFS_IDENTIFIED', 'action': 'Inspect two small author supplements to distinguish protocols/summary tables from raw thermal respiration; do not count 95 described participants as downloaded waves.'},
        {'priority': 5, 'source': 'PRIMARY_REPOSITORY_SEARCH', 'status': 'RUNNING', 'action': 'Continue paper attachments and institutional repositories; measured airway, effort and real acquisition limitations first.'}]
    dump(cat / 'round014/WORKLIST.json', {'status': 'RUNNING', 'batch_completion_is_not_stop': True, 'tasks': tasks})
    w = json.loads((cat / 'WORKLIST.json').read_text('utf8'))
    w.update(updated_date='2026-12-07', latest_completed_round='round013/SUMMARY.json', latest_checkpoint='round013/SUMMARY.json', current_round='round014/WORKLIST.json', next_batch=tasks)
    dump(cat / 'WORKLIST.json', w)
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
