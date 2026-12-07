"""Persist one actual four-channel recording, table-only supplements, and blocked routes."""
import json
import os
from stage_two_tier_payloads import REPO, dump, sha


def main():
    cat = REPO / 'dataset/catalog/two_tier'; out = cat / 'round014'
    audit = json.loads((out / 'WESTRO_native_audit.json').read_text('utf8'))
    original = json.loads((out / 'WESTRO_EDF_download_manifest.json').read_text('utf8'))
    assert audit['source_contains_four_named_required_channels'] and original['publisher_file_metadata_md5_match']
    dump(out / 'WESTRO_EDF_download_progress.json', {'status': 'COMPLETE_MD5_VERIFIED_NATIVE_QUARTET_AUDITED',
         'bytes_received': original['bytes'], 'expected_bytes': original['bytes'], 'anonymous': True,
         'full_receipt': 'WESTRO_EDF_download_manifest.json'})
    westro = REPO / 'dataset/partially_compatible/WESTRO_COPD_AUTHOR_SAMPLE'; westro.mkdir(exist_ok=True)
    dump(westro / 'ORIGINALS_LOCAL_ONLY.json', {
        'source': 'WESTRO_COPD_AUTHOR_SAMPLE', 'original_recordings': 1, 'files': [original],
        'github_raw_body_present': False, 'reason': 'No explicit source data redistribution license established; author public download remains accessible.',
        'public_metadata_and_reading_code': True})
    source = 'DC-2e72cab440c1'; base = REPO / 'dataset/partially_compatible' / source
    pdf = json.loads((out / 'SWALLOWING_supplement_audit.json').read_text('utf8')); files = []
    for f in pdf['files']:
        src = REPO / f['cache_path']; dst = base / 'data' / f['filename']; dst.parent.mkdir(parents=True, exist_ok=True)
        assert sha(src) == f['sha256']
        if not dst.exists(): os.link(src, dst)
        assert sha(dst) == f['sha256']
        files.append({'path': dst.relative_to(REPO).as_posix(), 'bytes': f['bytes'], 'sha256': f['sha256'],
                      'source_url': f['url'], 'storage': 'git_lfs', 'local_body_verified': True, 'publisher_md5_verified': True,
                      'role': 'published_patient_parameter_table_not_raw_waveform'})
    dump(base / 'PAYLOADS.json', {'source': source, 'files': files, 'files_count': len(files), 'bytes': sum(f['bytes'] for f in files),
                                 'raw_waveform_records': 0, 'remote_body_verification': 'See round014/PUBLIC_BODY_READBACK.json after upload.'})
    (base / '.gitattributes').write_text('data/** filter=lfs diff=lfs merge=lfs -text\n', encoding='ascii')
    # All three original pages were rendered and visually inspected, including footnotes.
    pdf.update(visual_pages_checked=3, S1_patient_rows=32, S2_patient_rows=65,
               S1_patients_subset_of_S2=True, raw_time_series_present=False,
               clinical_sleep_apnea_event_intervals_present=False,
               table_spo2_column_is_checkmark_not_continuous_oximetry=True,
               swallowing_duration_units_not_inferred_from_pdf_numbers=True)
    dump(out / 'SWALLOWING_supplement_audit.json', pdf)
    reviews = json.loads((cat / 'source_reviews.json').read_text('utf8'))
    def review(key, kind, reason, evidence, body):
        reviews[key] = {'entry_kind': kind, 'reason_labels': [reason],
            'latest_review': {'date': '2026-12-07', 'round': 'catalog/two_tier/round014', 'evidence': evidence,
                             'strict_training_nights_added': 0, 'full_training_dedup_completed': False}, 'readme_markdown': body}
    review('WESTRO_COPD_AUTHOR_SAMPLE', 'adapted_or_downloaded_dataset',
           '1 条13.5小时原始四路已完整下载及独立解码；无人工事件/分期，再分发许可待明确',
           ['WESTRO_native_audit.json', 'WESTRO_EDF_download_manifest.json'], '''# WestRo COPD — author-released native EDF example

**部分符合：1 条 13.50 小时 EDF 已匿名公开下载，四个实际通道已逐点核对。没有人工呼吸事件或分期，当前不能用于事件监督或整夜 AHI ACC。**

[论文](https://doi.org/10.1002/advs.202203485) · [作者代码与数据入口](https://github.com/chenzhoy/Fractional-dynamics-foster-deep-learning-of-COPDstage-prediction) · [作者 EDF 文件夹](https://drive.google.com/drive/folders/15VuS5EbrmnktFh9dsAX1NRQX-t-eGzV_)。

Chenzhong Yin、Mihai Udrescu 等公开的 COPD 研究示例，作者说明为轻度 COPD 患者记录。论文介绍 WestRo 队列采用 NOX T3 等设备；本次仅核查作者实际提供的 1_test_00.edf，不能把整个论文队列的规模计成已下载。

| 核查项目 | 结果 |
|---|---|
| 原件完整性 | 864,291,944 字节，与作者云盘文件 MD5 一致；本地 SHA256 留存；完整 EDF 字节数与头部参数严格一致 |
| 实测四路 | Nasal Pressure 200 Hz、SpO2 3 Hz、Thorax 20 Hz、Abdomen 20 Hz；均为实际存储通道 |
| 时间 | 4861 个 10 秒数据块，48610 秒；连续 EDF 的名义采样时轴，记录时长不是人工睡眠时长 |
| 独立读取检查 | 自编读取器和 pyEDFlib 的四路全部数字样本相同，物理值标定差异小于数值容差；未重采样或补齐 |
| 实际质量问题 | SpO2 范围 0–127，约 1.498% 超出 0–100，不能把 127 当正常血氧；保留原值与异常统计 |
| 边界与平直 | 鼻压有少量数字上下界样本，最长完全相同值跨度 8.7 秒；胸腹各有约11.15秒相同值。未认证其硬件成因或将其标为呼吸暂停 |
| 标签 | EDF 无 annotation 通道，作者示例目录没有配套事件或分期文件；COPD 疾病等级不是睡眠呼吸事件标签 |

已与本库现有公开 PAYLOADS 的完整文件 SHA256 比较，没有精确文件匹配；未完成完整训练集、跨来源裁剪/平移或受试者去重。可研究真实鼻压/胸腹/血氧采集和读取，但严格训练夜、可用临床监督窗口及新模型实验均为 0。

## 存储、许可与读取

**原件已取得，仅保存在研究缓存；本目录公开 README、哈希、审计和读取器。** 作者公开下载可访问，但尚未确认外部云盘数据的再分发许可；不把论文开放许可或代码仓库存在当作原始数据再分发授权。原件位置及完整性见 [本地原件清单](ORIGINALS_LOCAL_ONLY.json)，可从上方作者入口下载同一文件。

```python
from dataset.scripts.westro_native_reader import read_westro_native
r = read_westro_native('你从作者处取得的1_test_00.edf')
# r['signals'] 分别保留原始采样率、数字值、物理值和相对时间。
# 读取器拒绝把不连续 EDF+D 强行解释成均匀时轴。
```

[完整核查](../../catalog/two_tier/round014/WESTRO_native_audit.json) · [读取器](../../scripts/westro_native_reader.py) · [来源追溯](../../catalog/two_tier/round014/WESTRO_author_source_review.json) · [来源身份](metadata.json)
''')
    review(source, 'adapted_or_downloaded_dataset', '2份公开PDF参数表已核；65人表格不等于65条原始波形或睡眠夜',
           ['SWALLOWING_supplement_audit.json'], '''# Respiration and swallowing — Xu et al. 2024 supplements

**部分符合、参数表附件：两份作者原始 PDF 已取得并核验，没有可读取的连续呼吸信号或临床睡眠事件时间轴。**

[ASHA 官方 Figshare](https://asha.figshare.com/articles/dataset/26524717) · [论文](https://doi.org/10.1044/2024_AJSLP-24-00135)，Xuluan Xu 等，CC-BY-4.0。

论文研究颈段脊髓损伤后的吞咽与呼吸协调，描述了鼻部热电偶等采集方式；论文有这种传感器不代表附件发布了它的原始波形。

| 附件 | 实际内容 | 计数边界 |
|---|---|---|
| S1，1页 | 32 名吞咽困难患者的床旁评估勾选表 | SpO2 列是勾选项，不是连续血氧数据 |
| S2，2页 | 65 名患者的临床特征及吞咽/呼吸参数；前32人为吞咽困难，后33人为非吞咽困难 | 前32人与S1重合，不能相加为97人；论文另述30名健康对照，不在这份表中 |

三页均经文本提取与渲染核对。吞咽暂停时长只有表格数值，没有事件起止、波形对应关系或可独立验证的单位转换；不能据此生成睡眠 apnea 标签。缺模型四路、原始时轴、睡眠分期及临床事件，原始波形条数和严格训练新增均为 0。

两个原件官方 MD5 通过且文件 SHA256 不同。文件不同并不证明人员不重合；人员分组以作者脚注为准，完整训练集去重未完成。

## 文件与阅读

data/ 保留两份原始 PDF，可直接阅读；pypdf 可提取文字，但表格空单元格应按原页核对。本库不提供伪装成 TimeBase 信号的表格转换代码。

[原件清单](PAYLOADS.json) · [逐文件核查](../../catalog/two_tier/round014/SWALLOWING_supplement_audit.json) · [来源身份](metadata.json)
''')
    review('DC-2abf3bdb9587', 'reviewed_source', 'VORTAL官方发布标明文件受限、需联系机构；保留相关来源，未新增下载',
           ['VORTAL_primary.json'], '''# VORTAL — ECG/PPG/impedance and oro-nasal pressure

**部分符合、访问条件待满足；本轮没有取得原始数据。**

[King’s College London 官方发布](https://kcl.figshare.com/articles/dataset/16473705)描述健康年轻人在静息和运动恢复时采集 ECG、PPG、阻抗呼吸与口鼻压力，约10分钟片段。

2026-12-07 官方 API 的 files 为空，is_embargoed=true，文件访问需联系机构；许可是 King’s Data Access Agreement。本轮保留来源及其潜在气流参考用途，不绕过访问条件，也不把元数据描述计为已核通道或已下载记录。

人工临床事件、完整四路、原始时钟、数值质量及完整训练集去重均未在本轮实际验证；新增原始记录和严格训练夜为0。仅当访问条件或明确的新公开原件出现时再处理。

[官方快照](../../catalog/two_tier/round014/VORTAL_primary.json) · [历史证据](metadata.json)
''')
    review('DREEM_DOD', 'reviewed_source', '已有74/81条原件结构审计可复用；本轮原服务器连接被拒绝，转移0条',
           ['DREEM_existing_original_recovery.json'], '''# Dreem Open Datasets — existing originals and restoration status

**部分符合：已有历史原件结构审计，本轮没有新增下载或恢复转移。**

[Zenodo 官方数据](https://zenodo.org/records/15900394) · [作者项目](https://github.com/Dreem-Organization/dreem-learning-open)，DOD-H / DOD-O，公开发布标注 MIT。

历史审计实际覆盖 DOD-H 25 条、DOD-O 49 条，共74/81个原始 HDF 成员：已核完整成员哈希、CRC和HDF结构，未发现模型四路及非空临床呼吸事件。该结果不是全波形质量筛选或完整训练集去重，不能将74条当成事件监督夜。

本次按“复用已持有原件”的原则尝试定位原服务器文件，已有 lab-server 连接被拒绝，原件转移数为0。保留原审计与恢复状态，不为提高下载计数重新取得同一批大文件。应用队列继续其他公开来源。

睡眠分期可以支持分期研究，但不能用空事件字段产生整夜呼吸阴性真值。作者还说明发布中的一个额外 DOD-O 文件缺少共识分期；发布文件数、论文人数和可评记录数应分开使用。

[本次恢复核查](../../catalog/two_tier/round014/DREEM_existing_original_recovery.json) · [已有74条结构审计](../../catalog/event2000/evidence/round232_dreem_native_body_scope.json) · [历史来源证据](metadata.json)
''')
    dump(cat / 'source_reviews.json', reviews)
    p = cat / 'ADDITIONAL_SOURCES.jsonl'; rows = [json.loads(x) for x in p.read_text('utf8').splitlines() if x]
    if not any(r['dataset_id'] == 'WESTRO_COPD_AUTHOR_SAMPLE' for r in rows):
        rows.append({'dataset_id': 'WESTRO_COPD_AUTHOR_SAMPLE', 'record_id': 'WESTRO_COPD_AUTHOR_SAMPLE',
                     'title': 'WestRo COPD author native EDF example',
                     'source_url': 'https://github.com/chenzhoy/Fractional-dynamics-foster-deep-learning-of-COPDstage-prediction',
                     'status': 'NATIVE_QUARTET_NO_EVENT_LABELS_REHOST_LICENSE_HOLD', 'license': 'DATA_REDISTRIBUTION_NOT_ESTABLISHED', 'checked_date': '2026-12-07'})
    p.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf8')
    summary = {'date': '2026-12-07', 'status': 'CHECKPOINT_COMPLETE_CONTINUE_COLLECTION', 'batch_completion_is_not_stop': True,
               'new_source_cards': 1, 'new_native_original_recordings_acquired': 1, 'native_quartet_recordings_independently_decoded': 1,
               'native_recording_duration_seconds': 48610, 'native_originals_rehosted_on_github': 0,
               'native_originals_rehost_license_hold': 1, 'public_parameter_table_PDFs_acquired_and_staged': 2,
               'table_only_sources_verified': 1, 'table_rows_not_raw_records': True,
               'archival_restoration_files_transferred': 0, 'existing_1475_repairs': 0, 'strict_training_nights_added': 0,
               'clinical_supervision_windows_added': 0, 'new_TimeBase_evaluations': 0, 'full_training_dedup_completed': False,
               'access_or_restoration_holds': ['VORTAL_OFFICIAL_FILE_EMBARGO', 'DREEM_EXISTING_SERVER_CONNECTION_REFUSED'],
               'next_round': 'round015/WORKLIST.json'}
    dump(out / 'SUMMARY.json', summary)
    (out / 'README.md').write_text('''# 第14轮：实际四路记录与论文附件

2026-12-07，核查完成后继续搜集。

| 来源 | 本轮实际结果 | 当前用途/缺项 |
|---|---|---|
| [WestRo COPD示例](../../../partially_compatible/WESTRO_COPD_AUTHOR_SAMPLE/README.md) | 完整下载1条48610秒EDF，鼻压/血氧/胸/腹全部样本经独立读取核验 | 可研究原始采集；无临床事件/分期。数据再分发许可未明确，原件保留研究缓存 |
| [吞咽与呼吸协调](../../../partially_compatible/DC-2e72cab440c1/README.md) | 2份原始PDF，3页参数表核查并公开归档 | 65人表格，含重叠子集；没有连续波形，不计原始夜 |
| [VORTAL](../../../partially_compatible/DC-2abf3bdb9587/README.md) | 官方要求联系机构，文件受限 | 保留来源，未下载，不重复相同请求 |
| [Dreem](../../../partially_compatible/DREEM_DOD/README.md) | 复用历史74条结构核查；本次原服务器连接被拒绝 | 转移0条，不重复下载原大文件；继续其他来源 |

新增原始记录1条，与参数表行数、归档恢复、修复、严格准入及模型实验分别统计。本轮严格训练夜及模型实验新增均为0。

[计数](SUMMARY.json) · [工作队列](WORKLIST.json) · [下一轮](../round015/WORKLIST.json)
''', encoding='utf8')
    old = json.loads((out / 'WORKLIST.json').read_text('utf8')); old['status'] = 'CHECKPOINT_COMPLETE_ADVANCE_TO_ROUND015'
    states = {'WESTRO_COPD_AUTHOR_RELEASE': 'NATIVE_QUARTET_AUDITED_PARTIAL_REHOST_HOLD', 'DREEM_DOD': 'HOLD_SERVER_CONNECTION_REFUSED',
              'VORTAL': 'HOLD_OFFICIAL_ACCESS_REQUIREMENTS', 'SWALLOWING_THERMAL': 'COMPLETE_TABLES_ONLY', 'PRIMARY_REPOSITORY_SEARCH': 'CONTINUE_ROUND015'}
    for t in old['tasks']: t['status'] = states[t['source']]
    dump(out / 'WORKLIST.json', old)
    tasks = [{'priority': 1, 'source': 'LLAMAC', 'status': 'THREE_PARTICIPANT_PILOT_ACQUISITION',
              'action': 'Read actual native respiration timestamps and sensor values, separate emotional questionnaires from apnea labels, preserve official null license fields and do not rehost without source evidence.'},
             {'priority': 2, 'source': 'PRIMARY_PAPER_SEARCH', 'status': 'RUNNING',
              'action': 'Continue primary repositories for measured airway/effort and actual acquisition artifacts; compare known-source registry before retrieval.'},
             {'priority': 3, 'source': 'HISTORICAL_PARTIAL_RECOVERY', 'status': 'QUEUED',
              'action': 'Prioritize small public originals with useful measured modalities; reuse old hashes and schema findings, do not count mirrors or repeated restores.'}]
    dump(cat / 'round015/WORKLIST.json', {'status': 'RUNNING', 'batch_completion_is_not_stop': True, 'tasks': tasks})
    w = json.loads((cat / 'WORKLIST.json').read_text('utf8')); w.update(updated_date='2026-12-07', latest_completed_round='round014/SUMMARY.json',
         latest_checkpoint='round014/SUMMARY.json', current_round='round015/WORKLIST.json', next_batch=tasks); dump(cat / 'WORKLIST.json', w)
    print(json.dumps(summary))


if __name__ == '__main__': main()
