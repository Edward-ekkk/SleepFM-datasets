"""Complete the three source audits and advance the persistent acquisition queue."""
import json
import os
from pathlib import Path
from stage_two_tier_payloads import REPO, dump, sha


def main():
    cat = REPO / 'dataset/catalog/two_tier'
    out = cat / 'round012'
    source = 'DC-acb04cc12c51'
    base = REPO / 'dataset/partially_compatible' / source
    item = json.loads((out / 'WWBS_download_manifest.json').read_text('utf8'))['files'][0]
    src = REPO / item['cache_path']
    dst = base / 'data' / item['filename']
    assert src.stat().st_size == item['bytes'] and sha(src) == item['sha256']
    dst.parent.mkdir(parents=True, exist_ok=True)
    if not dst.exists():
        os.link(src, dst)
    assert sha(dst) == item['sha256']
    dump(base / 'PAYLOADS.json', {
        'source': source, 'files_count': 1, 'bytes': item['bytes'],
        'files': [{'path': dst.relative_to(REPO).as_posix(), 'bytes': item['bytes'],
                   'sha256': item['sha256'], 'source_url': item['url'],
                   'storage': 'git_lfs', 'local_body_verified': True,
                   'publisher_md5_verified': True}],
        'remote_body_verification': 'See round012/PUBLIC_BODY_READBACK.json after upload.'})
    (base / '.gitattributes').write_text('data/** filter=lfs diff=lfs merge=lfs -text\n', encoding='ascii')
    reviews = json.loads((cat / 'source_reviews.json').read_text('utf8'))
    reviews[source] = {
        'entry_kind': 'adapted_or_downloaded_dataset',
        'reason_labels': ['30 个背心原始文件已取得，3 条完整数值抽样已核；无气流/血氧/独立腹带及临床事件'],
        'latest_review': {'date': '2026-12-07', 'round': 'catalog/two_tier/round012',
                          'evidence': ['WWBS_download_manifest.json', 'WWBS_native_audit.json'],
                          'strict_training_nights_added': 0, 'full_training_dedup_completed': False},
        'readme_markdown': '''# WWBS Metrics — older adults smart-vest recordings

**部分符合：完整原始 RAR 已下载，30 个 CSV 在包内保留；固定 3 条已完整读取核查，不能把其余 27 条写成验证通过。**

[Zenodo 官方发布](https://zenodo.org/records/2671608)，Roberto Orselli / SMARTEX 等，CC-BY-4.0。老年人日常活动的智能背心采集，不是鼻气流 PSG。

| 项目 | 核查结果 |
|---|---|
| 原件 | 1,086,722,597 字节 RAR，官方 MD5 通过；包含 30 个 CSV，解压总量约 20.05 GB，本库按成员流式读取 |
| 固定抽样 | 按文件名排序首/中/末：1084.csv、2082.csv、2584.csv；三个成员均完整读完，解压字节数及 SHA256 留存 |
| 文件格式 | UTF-16、制表符分隔；首行是设备与日期，次行 60 列即 30 路时间/数值对 |
| 实测呼吸 | RespPiezo 25 Hz；首末点跨度 9217.28、10302.04、20039.96 秒，均有限值、时间递增 |
| ECG / 时钟 | 官方 ECG 250 Hz、呼吸 25 Hz；原始时戳步长分别 4 和 40，据此按毫秒解释，保留原始 ticks |
| 不同频率 | 通道按各自序号并排列出；尾部空格是较短通道的填充，不是同一时刻掉线，不能按表格行同步 |
| 呼吸率 BR | 实际每 15 秒更新，和描述中的 5 秒不同；三条分别有 491/542、6/603、582/1336 个零，不能当人工呼吸事件 |
| 信号质量 | RespQuality 与 Markers 三条均为空；1084 呼吸有约 197.16 秒连续相同值，不据此断言为已确认硬件削顶 |

胸部传感器在作者描述中同时出现 piezoresistive / piezoelectric 措辞，具体技术未独立认证。该通道不是鼻压或热敏气流；缺少 SpO2、独立腹部呼吸带和人工 apnea/hypopnea，不能直接输入当前 TimeBase 或计算受验证的整夜 AHI。

三条完整呼吸时间/数值数组没有精确重复；跨来源、人员和完整训练集去重尚未完成。30 个文件不是已确认的 30 人或 30 夜。新增严格准入夜、临床监督窗口、旧 1475 池修复、新模型实验均为 0。

## 文件与读取

原始压缩包保留在 data/，通过 Git LFS 分发。[文件与哈希](PAYLOADS.json)。读取器需要 Python、NumPy 和支持 RAR 的 tar；不展开全部 20 GB。

```python
from dataset.scripts.wwbs_native_reader import read_wwbs_channels
r = read_wwbs_channels(
    'dataset/partially_compatible/DC-acb04cc12c51/data/WWBS Metrics Datasets.rar',
    '1084.csv', channels=('RespPiezo', 'BR'))
# 各通道使用各自时间向量；不自动插值或生成临床标签。
```

[读取器](../../scripts/wwbs_native_reader.py) · [逐条核查](../../catalog/two_tier/round012/WWBS_native_audit.json) · [官方元数据](../../catalog/two_tier/round011/WWBS_primary.json) · [来源身份](metadata.json)
'''}
    dump(cat / 'source_reviews.json', reviews)
    summary = {
        'status': 'NATIVE_AUDITS_COMPLETE_PUBLICATION_CHECKPOINT',
        'batch_completion_is_not_stop': True, 'date': '2026-12-07',
        'new_source_identities': 2, 'existing_source_cards_with_first_raw_acquisition': 1,
        'new_EmoWear_participants_piloted': 3,
        'new_WWBS_raw_members_acquired': 30, 'WWBS_raw_members_fully_audited': 3,
        'verified_table_sources': 1, 'table_rows_not_records': True,
        'public_original_archive_or_table_files_staged': 9,
        'strict_training_nights_added': 0, 'existing_1475_repairs': 0,
        'archived_source_restorations_this_round': 0, 'new_TimeBase_evaluations': 0,
        'full_training_dedup_completed': False,
        'record_counts_not_summed_across_people_trials_archives_tables': True,
        'next_round': 'round013/WORKLIST.json'}
    dump(out / 'SUMMARY.json', summary)
    w12 = json.loads((out / 'WORKLIST.json').read_text('utf8'))
    w12['status'] = 'COMPLETE_ADVANCE_TO_ROUND013'
    for task in w12['tasks']:
        task['status'] = 'COMPLETE_PARTIAL_ONLY' if task['source'] != 'PUBLIC_RESPIRATION_SEARCH' else 'CONTINUE_ROUND013'
        if task['source'] == 'RESPIRATOR_TRAINING':
            task['action'] = 'Two tables and primary paper audited; ICU-derived formulations and healthy awake control demonstration are not raw PSG.'
    dump(out / 'WORKLIST.json', w12)
    (out / 'README.md').write_text('''# 第 12 轮：原生数据核查与原件归档

2026-12-07。本轮核查完成，随后继续第 13 轮；不是任务停止点。

| 来源 | 实际取得和核查 | 分类 |
|---|---|---|
| [EmoWear](../../../partially_compatible/EMOWEAR/README.md) | 3 人胸带/腕带，6 个完整 ZIP 成员；RESP、ECG、BVP 时钟及数值已核 | 部分符合，缺模型四路与临床事件 |
| [Human Respiration tables](../../../partially_compatible/RESPIRATOR_TRAINING/README.md) | 2 个原始 CSV，1000 行训练参数及 10 行演示；不计作原始波形记录 | 部分符合，仅参数/控制表 |
| [WWBS](../../../partially_compatible/DC-acb04cc12c51/README.md) | 30 个原始文件完整压缩包；固定 3 条流式数值核查 | 部分符合，胸带/ECG，无临床事件 |

新增原件获取、既有源首次下载和表格行分别统计；没有新增严格训练夜、旧池修复或 TimeBase 实验。完整训练集去重未完成。

[计数](SUMMARY.json) · [工作清单](WORKLIST.json) · [继续第 13 轮](../round013/WORKLIST.json)
''', encoding='utf8')
    tasks = [
        {'priority': 1, 'source': 'SHAFIQ_CHEST', 'canonical_source': 'DC-d9b36b9171bd', 'status': 'PILOT_DOWNLOADED_AUDIT_IN_PROGRESS', 'action': 'Confirm nasal thermal/belt mapping, actual MAT event fields and original timing; group four Figshare packages under one cohort.'},
        {'priority': 2, 'source': 'MMW_REFERENCE', 'canonical_source': 'DC-99f0ff27f77f', 'status': 'PILOT_DOWNLOADED_AUDIT_IN_PROGRESS', 'action': 'Audit fixed three participants and six paired conditions; clinical reference pleth is not SpO2; do not treat instructed apnea as clinical annotations.'},
        {'priority': 3, 'source': 'RF_PSG20', 'status': 'ACCESS_FAILED_SWITCH_SOURCE', 'action': 'Retain earlier channel evidence; official day08 request failed 403, no unchanged repeated attempts.'},
        {'priority': 4, 'source': 'PAPER_AND_INSTITUTIONAL_SEARCH', 'status': 'QUEUED', 'action': 'Search nasal pressure/thermal, measured thoracic/abdominal respiration and acquisition artifacts in primary paper attachments and official repositories.'}]
    dump(cat / 'round013/WORKLIST.json', {'status': 'RUNNING', 'batch_completion_is_not_stop': True, 'tasks': tasks})
    w = json.loads((cat / 'WORKLIST.json').read_text('utf8'))
    w.update(updated_date='2026-12-07', latest_completed_round='round012/SUMMARY.json', latest_checkpoint='round012/SUMMARY.json',
             current_round='round013/WORKLIST.json', next_batch=tasks,
             application_goal_state_at_edit='none', application_goal_status_observed='none',
             execution_status='FOREGROUND_CONTINUOUS_COLLECTION',
             engine_note='get_goal returned null on 2026-12-07. User requested implementation of the plan; execution continues in this foreground task. No application goal or background service was created.')
    w['implementation_policy'] = {
        'priority': 'TWO_TIER_DATASET_LIBRARY', 'max_concurrent_downloads': 2,
        'pilot_selection': 'Fixed first/middle/last at most three original records before bulk expansion; paired modalities belong to the same selected record.',
        'retry_limit': 'One reasonable retry, then persist reason and switch source.',
        'disk_guard': 'Account for download, extraction and Git LFS cache peak; retain at least 1 GB free.',
        'partial_is_not_ready': True, 'new_model_inference_by_default': False,
        'publication': 'After evidence and README checkpoint, push originals allowed for redistribution and metadata; verify selected public bodies by full SHA256; continue queue.',
        'counts': ['new acquisition', 'archival restoration', 'existing record repair', 'strict admission', 'new inference']}
    dump(cat / 'WORKLIST.json', w)
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
