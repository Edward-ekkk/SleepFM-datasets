"""Publish evidence and durable source reviews for the bounded recovery batch.

This does not grant training admission, mutate raw signals or resume an app goal.
"""
import collections
import json
from pathlib import Path
from build_dataset_library import ROOT, CAT, read, rows, dump, write, sha

ROUND = CAT / 'round001'
EVIDENCE = '../../catalog/two_tier/round001/'
READER = '../../scripts/partial_signal_readers.py'


def main():
    bidmc = read(ROUND / 'BIDMC_acquisition.json')
    boas = read(ROUND / 'BOAS_pilot.json')
    sim = read(ROUND / 'SIM_APNOEA_pilot.json')
    cpap = read(ROUND / 'CPAP_CIRCUM_pilot.json')
    reports = {'BIDMC': bidmc, 'BOAS': boas, 'SIM_APNOEA': sim, 'CPAP_CIRCUM': cpap}
    primary = {}
    for source, report in reports.items():
        for receipt in report['receipts']:
            item = dict(receipt, source=source, role='primary_record_or_sidecar')
            if item['path'] in primary:
                assert primary[item['path']]['sha256'] == item['sha256']
            primary[item['path']] = item
    assert len(primary) == 342
    files = dict(primary)
    extras = read(ROUND / 'BIDMC_pilot.json')['receipts'] + read(ROUND / 'manifest_receipts.json')
    for receipt in extras:
        # Landing HTML is mutable; attribution remains a direct official link.
        if receipt['path'].endswith('.html'):
            continue
        item = dict(receipt, source=receipt['path'].split('/')[0], role='license_manifest_or_csv_crosscheck')
        if item['path'] in files:
            assert files[item['path']]['sha256'] == item['sha256']
        else:
            files[item['path']] = item
    dump(ROUND / 'DOWNLOAD_MANIFEST.json', {
        'schema': 'bounded_public_original_downloads_v1', 'date': '2026-12-06',
        'files': sorted(files.values(), key=lambda x:x['path']),
        'license_by_source': {'BIDMC':'ODC-By-1.0','BOAS':'CC0','SIM_APNOEA':'CC-BY-4.0','CPAP_CIRCUM':'CC-BY-4.0'},
        'raw_storage': 'private_cache/two_tier_round001 (gitignored; download directly from official host)',
        'strict_training_admission': False,
        'verification': 'Source SHA256 where published; BOAS whole-object MD5 pinned to HTTP ETag plus locally computed SHA256. A changed URL body must fail the pinned digest, not silently replace it.'})
    issues = [r['record'] for r in bidmc['records'] if any(not x['reference_sequence_usable_without_repair'] for x in r['annotation_checks'])]
    missing_spo2 = [r['record'] for r in bidmc['records'] if r['spo2_finite_fraction']==0]
    summary = {
        'date':'2026-12-06','status':'BATCH_VERIFIED_PARTIAL_ONLY',
        'new_independent_dataset_discoveries':0,
        'existing_sources_with_new_raw_acquisition':4,
        'formerly_excluded_sources_reopened':3,
        'previously_discovery_only_source_downloaded':'BIDMC',
        'additional_non_github_manifest_routes_reviewed':3,
        'primary_source_files_verified':len(primary),
        'primary_source_bytes':sum(x['bytes'] for x in primary.values()),
        'reconstruction_manifest_files':len(files),
        'counts_by_unit': {
            'BOAS':{'downloaded_overnight_recordings':3,'selected_distinct_author_participant_ids':3,'native_four_channel_readable_nights':2,'manual_apnea_event_truth_nights':0},
            'BIDMC':{'published_eight_minute_ICU_excerpts':53,'sleep_nights':0,'annotation_sequence_issue_records':issues,'no_valid_SpO2_records':missing_spo2},
            'SIM_APNOEA':{'short_simulated_trials':3,'paired_original_files':6,'sleep_nights':0,'bulk_expansion':'HOLD_SOURCE_CLOCK'},
            'CPAP_CIRCUM':{'short_controlled_breathing_trials':3,'original_files':3,'sleep_nights':0,'bulk_expansion':'HOLD_SOURCE_CLOCK'}},
        'new_strict_training_nights':0,'new_event_supervision_windows':0,'existing_1475_pool_repairs':0,
        'full_training_set_dedup_completed':False,
        'dedup':{'BIDMC_exact_all_channel_duplicates':bidmc['duplicate_groups'],
                 'BIDMC_parent':'MIMIC-II derivative, not a second independent parent cohort',
                 'BOAS':'Three different file hashes and author pid values; nasal/thermal are two measurements of the same night. No all-training waveform audit.',
                 'other_trials':'Source file hashes retained; no independent-person or cross-study dedup certificate.'},
        'model_inference_or_training_performed':False,
        'reader_verification':'READER_VERIFICATION.json',
        'source_card_count_is_not_nights':True,
        'publication_status':'VERIFY_REMOTE_AFTER_COMMIT'}
    dump(ROUND / 'SUMMARY.json', summary)
    reviews_path = CAT / 'source_reviews.json'
    reviews = read(reviews_path) if reviews_path.exists() else {}

    def review(folder, kind, reasons, evidence, text):
        metadata = read(ROOT / 'partially_compatible' / folder / 'metadata.json')
        current = {'date':'2026-12-06','round':'catalog/two_tier/round001','evidence':evidence,
                   'strict_training_nights_added':0,'full_training_dedup_completed':False}
        footer = '\n\n[本轮汇总]('+EVIDENCE+'README.md) · [历史审查及来源身份](metadata.json) · [返回目录](../README.md)\n'
        reviews[metadata['source_id']] = {'entry_kind':kind,'reason_labels':reasons,'latest_review':current,'readme_markdown':text.strip()+footer}

    review('DC-6ec1703b13bd','adapted_or_downloaded_dataset',
           ['53 段 ICU 短记录已下载；缺气流/双呼吸带及人工呼吸暂停起止；部分标记序列异常'],
           ['BIDMC_acquisition.json','BIDMC_native_pilot_validation.json'], f'''
# BIDMC PPG and Respiration Dataset

**部分符合，53 段原生记录全部下载并校验；不能直接作为当前 TimeBase 四通道事件训练样本。** 更新：2026-12-06。

| 项目 | 实际核验结果 |
|---|---|
| 来源及采集 | [PhysioNet BIDMC 1.0.0](https://physionet.org/content/bidmc/1.0.0/)；从 MIMIC-II ICU 床旁监护波形摘取，非整夜睡眠 PSG |
| 许可/获取 | ODC-By-1.0；无需申请，官方 HTTPS 文件；保留许可与作者 README |
| 单位和数量 | 53 个约 8 分钟片段，318 个原生波形、头部、标记及人工呼吸表文件；不能算 53 个睡眠夜 |
| 实测通道 | 125 Hz 阻抗呼吸 RESP、PPG PLETH、ECG；1 Hz HR/PULSE/RESP/SpO2 数值。不同记录 ECG 列顺序不同，按名称读取 |
| 人工标签 | 两名标记者的单次呼吸位置；不是 apnea/hypopnea 起止标签，不构造阴性事件窗口 |
| 时间轴 | 使用 WFDB 原生样本数和频率；三个 CSV 抽样有舍入导致重复时刻，不能用 CSV 时间差重建采样频率 |
| 已知缺项 | 缺真实气流与分别采集的胸/腹带；bidmc19 血氧标定为 NaN，读取为缺失，不代填 |
| 标记质量 | {', '.join(issues)} 共 4 条有标记重复或顺序异常，保留原表和评分者身份，不静默排序去重 |
| 可用范围 | PPG/呼吸辅助任务、短段信号质量；参考呼吸点的索引基准及异常需任务级审查 |
| 监督统计 | 本任务新增呼吸暂停监督时长 0、窗口 0、严格原始夜 0；片段时长不是有效事件监督时长 |

每个原件通过作者 SHA256；53 条格式 16 波形通过原生逐通道校验码。三个抽样的 WFDB/CSV 生理值交叉检查通过。53 条全通道定标波形哈希没有完全相同组；这是完整片段精确匹配，不排除裁剪、时移或受试者重复。BIDMC 是 MIMIC-II 的衍生片段，不能另计独立母队列；与完整训练集的波形去重未完成。

## 下载与读取

在仓库根目录运行；原件保存在被 Git 忽略的缓存，GitHub 提供文件清单、校验值和代码。

```bash
python dataset/scripts/download_partial_manifest.py --source BIDMC
```

```python
from pathlib import Path
from dataset.scripts.partial_signal_readers import load_bidmc_native
record = load_bidmc_native(Path('private_cache/two_tier_round001'), 'bidmc01')
# waveforms 与 numerics 使用各自原生时钟；respiratory_apnea_events 为 None。
```

[逐记录时长、标记和缺失统计]({EVIDENCE}BIDMC_acquisition.json) · [交叉读取]({EVIDENCE}BIDMC_native_pilot_validation.json) · [读取器]({READER})。
''')
    boas_table = '\n'.join(f"| {r['record']} | {r['duration_seconds']/3600:.3f} | {'鼻压、热敏均可读取四路' if r['four_named_channels_with_valid_calibration'] else '血氧无有效物理标定，拒绝四路读取'} | {r['duration_seconds']-r['stage_last_end_seconds']:.0f} 秒 |" for r in boas['records'])
    review('BOAS','adapted_or_downloaded_dataset',
           ['3 夜原件已核；2 夜原生四路可读；只有人工睡眠分期，没有呼吸事件真值'],
           ['BOAS_pilot.json','BOAS_provenance.json'], f'''
# Bitbrain Open Access Sleep (BOAS)

**部分符合：本轮取得 3 个完整夜的原件，其中 2 夜可读取四通道；没有人工呼吸事件真值，不能用于当前事件监督或 AHI ACC。** 更新：2026-12-06。

来源：[OpenNeuro ds005555](https://openneuro.org/datasets/ds005555)；[作者说明](https://github.com/OpenNeuroDatasets/ds005555/blob/main/README)。许可 CC0，无需申请。当前作者元数据 DOI 为 10.18112/openneuro.ds005555.v1.1.3；具体下载体以本轮 SHA256/MD5 固定，不能仅靠版本名推定相同。

作者使用 Micromed Brain Quick Plus Evolution PSG 与 Bitbrain EEG 头带同步采集。全库 128 个夜来自 100 人；本轮只下载下列 3 夜 PSG，不把同步头带算第二个夜。三个作者 pid 不同，但完整训练集去重未完成。

| 记录 | 原始时长（小时） | 原生通道读取 | 尾部没有人工分期的时长 |
|---|---:|---|---:|
{boas_table}

选择在整文件信号检查前固定：一夜仅热敏、双气流候选中的首尾两夜；不能用这三个结果估计全库通过率。

## 信号、标签和时钟

- 当前模型始终是气流、SpO2、胸带、腹带四路。`PSG_CAN` 为鼻导管气流，`PSG_THER` 为热敏；同一夜替换气流，不增加夜数。存储频率均为 256 Hz，不能当作硬件有效带宽。
- 3 个 EDF 的完整字节长度、全文件 MD5/固定 HTTP ETag 和 SHA256 已核。有效导联原生定标与 MNE 首/中/末读数独立对照通过。sub-23 源头血氧物理量上下限均为 0，数字值恒定；不能改头部或填零假装有效血氧。
- `stage_hum` 是专家共识分期；`stage_ai` 是模型输出。sub-125 含人工 `8`（PSG 断开），不能改为清醒或呼吸事件阴性。尾部不足一个分期 epoch 的部分保持 unknown。
- 人工分期不等于人工呼吸事件。本轮可认定的事件监督时长、窗口和严格训练夜均为 0。表中为原始长度，不是通过模型质控的有效覆盖。
- EDF 数字端点占比只是诊断量，尚不能证明硬件削顶；需要结合连续波形和设备说明再判定。

## 下载、读取和用途

```bash
python dataset/scripts/download_partial_manifest.py --source BOAS
```

```python
from pathlib import Path
from dataset.scripts.partial_signal_readers import load_boa_native
record = load_boa_native(Path('private_cache/two_tier_round001'), 'sub-103', airflow='PSG_CAN')
# 改为 PSG_THER 可读取同夜热敏版本；sub-23 因血氧无效而报错。
```

读取器返回原生数组与独立分期表，不负责当前 TimeBase 的 32 Hz 重采样、窗口质控或模型推理。适合先分析同夜鼻压/热敏差异、人工标记的断开区段；模型适配和实验是后续工作。

去重范围：三夜原件及逐通道数字哈希已保存，作者 pid 已核，无三夜之间的完整文件重复；未完成训练全集波形、时移或局部重叠去重。后续先筛其余 17 个双气流候选的物理标定，再按缺损研究价值小批下载，不盲目下载 128 夜。

[逐夜完整信号审查]({EVIDENCE}BOAS_pilot.json) · [来源、许可与作者 pid]({EVIDENCE}BOAS_provenance.json) · [读取器]({READER})。
''')
    for source, folder, title, url, acquisition, channels, details in [
        ('SIM_APNOEA','SIM_APNOEA','Respiratory and Pulse Oximetry Waveforms During Simulated Apnoea',
         'https://physionet.org/content/respiratory-oximetry-apnoea/1.0.0/',
         '作者对 20 名健康成人在 CPAP 0/4/8 cmH2O 下进行正常呼吸和主动屏气等短时试验；全库是短试验，不是睡眠夜。',
         '压力/差压与颈部多路原始 PPG；PPG 不是已经定标的连续 SpO2，也没有完整胸腹带。',
         '3 个预选试验各配压力与 PPG 文件，共 6 个原件。压力 CSV 各 30,000 行；非递增时间边界分别为 10,000、9,997、9,997。PPG 时间序列单独保留，不能因为两个流起点均为 0 就认定同步。'),
        ('CPAP_CIRCUM','CPAP_CIRCUMFERENCE30','Controlled CPAP pressure, flow and circumference',
         'https://physionet.org/content/pressure-flow-circum-cpap/1.0.0/',
         '作者对 30 名健康成人在 CPAP 0/4/8 cmH2O 下采集不同控制呼吸方式，每人多个短试验；条件不能重复算人或夜。',
         'GaugeP、吸/呼气差压、胸腹围度；围度传感器和 Venturi 差压与临床鼻压/呼吸带的采集方式不同，缺 SpO2。',
         '3 个预选原件分别 6,500、3,500、6,500 行，各有 147 个非递增时间边界，包含负时刻/恒值尾段；约 35–65 秒数组不能拼装成真实 80 秒上下文。源文件名保留作者的 Subjecct 拼写。')]:
        report_file = source + '_pilot.json'
        review(folder,'adapted_or_downloaded_dataset',
               ['3 个短试验已抽样；缺完整四通道/人工睡眠呼吸事件，原始时钟异常，暂停扩量'],
               [report_file,'READER_VERIFICATION.json'],f'''
# {title}

**部分符合，保留原件作采集条件和时钟诊断；本轮抽样未通过连续时间轴，不直接训练，暂停批量扩量。** 更新：2026-12-06。

[官方来源]({url})；CC-BY-4.0，无需申请。

{acquisition}

{channels}

{details}

## 标签、有效时长与用途

正常/深呼吸/屏气等文件名表示实验条件，不是人工夜间 apnea/hypopnea 的起止真值。原始压力 CSV 的非单调和尾段需要依据采集协议解释；不能静默排序、删行后强造时钟，也不能把主动屏气当成临床呼吸暂停标签。有效连续监督时长尚未成立，本任务监督窗口 0、严格训练夜 0。

原件全部匹配作者 SHA256，故这些异常不是本次下载损坏。当前可作原生波形、传感器差异及读取健壮性诊断；不能用于当前四通道模型 ACC/AHI ACC。

## 下载与读取

```bash
python dataset/scripts/download_partial_manifest.py --source {source}
```

```python
from dataset.scripts.partial_signal_readers import load_native_csv
# path 指向下载后的单个 CSV。
# 默认 require_monotonic=True 会拒绝上述时钟异常；下面仅用于检查原始数据。
record = load_native_csv(path, require_monotonic=False)
```

下载清单固定到本轮已核文件，不会直接下载整个来源。读取器保留全部原始行和异常边界，不做 TimeBase 标签或预处理。

去重：逐文件散列及作者试验编号已保留；多试验、配对传感器不算独立睡眠夜。未完成跨训练集波形或跨研究受试者去重。后续只有取得原始采集时钟和尾段解释时才恢复扩量，避免反复检查同一问题。

[逐文件审查]({EVIDENCE}{report_file}) · [读取器]({READER}) · [拒绝错误时钟的验证]({EVIDENCE}READER_VERIFICATION.json)。
''')
    for folder,title,text in [
        ('DC-fea49ab2edd4','Mobile Sleep Lab', '''[官方 Zenodo](https://zenodo.org/records/14020530)，CC-BY-4.0。本轮重新取得文件清单：60 个 EDF 加 1 个 CSV，约 28.08 GB；没有再次下载 60 个大文件。历史逐头部审查未发现当前模型所需呼吸四通道，适合另行研究移动与传统实验室的睡眠分期。最新清单不等于本轮全体波形校验。原始有效监督时长/窗口未成立，不计严格训练夜；原工作清单的历史证据和去重限制保留。先复用既有头部与分期，若具体实验需要再小批获取原件。'''),
        ('SLEEP_TRANSITION_ANNOTATION_EXPORT','Sleep Analysis Raw and Result Data', '''[官方 Zenodo](https://zenodo.org/records/23558725)，CC-BY-4.0。当前概念入口解析至版本 23558726，ZIP 为 2,464,700 字节，MD5 7916fd41aa189ee5ac84ff35e66ac4f1。本轮更新清单；历史已检查 ZIP/CSV 属于 CAP、Sleep-EDF、SDRC、ISRUC 的分期、人工标记和分析结果，不是新发布的独立生理波形。没有因标题包含 Raw 就计入新夜，也没有重下未改变的 ZIP。可保留作辅助分期分析参考，不能用于本任务精确呼吸事件监督；有效监督时长/窗口与新增原始夜均为 0。'''),
        ('SOURCE_Deng-GuiFeng_LPSGM','LPSGM software release', '''[官方 Zenodo 软件版本](https://zenodo.org/records/23521451)与 [GitHub](https://github.com/Deng-GuiFeng/LPSGM)属于同一项目，Apache-2.0。本轮取得 4,309,337 字节 ZIP，作者 MD5 与 ZIP CRC 均通过；审查 126 个文件成员，主要是 Python、脚本、图及小型表格，没有列出的原生生理波形容器。未执行下载的代码。归档为相关软件，不是独立数据集，不计原始夜、有效监督时长或窗口。无新增原始波形证据前不再重复下载这个版本。''')]:
        kind = 'non_dataset_or_derivative_search_hit' if folder != 'DC-fea49ab2edd4' else 'reviewed_source'
        review(folder,kind,['仅来源清单/衍生物审查，未新增当前模型可监督原始夜'],
               ['non_github_source_manifest_search.json'],f'# {title}\n\n**部分符合目录中的候选或相关材料，不是已准入训练集。** 更新：2026-12-06。\n\n{text}\n\n[本轮官方文件清单与审查证据]({EVIDENCE}non_github_source_manifest_search.json)。')
    dump(reviews_path,reviews)
    # Keep every old entry and strict rejection; add a separate partial-use review.
    old_path = ROOT / 'catalog/event2000/worklist.jsonl'
    old_rows = rows(old_path)
    folder_reviews = {e['folder_id']:reviews[e['source_id']] for e in rows(CAT/'catalog.jsonl') if e['source_id'] in reviews}
    for row in old_rows:
        route = row.get('collection_route',{}).get('readme','')
        folder = Path(route).parent.name
        if folder in folder_reviews:
            row['latest_partial_review'] = folder_reviews[folder]['latest_review']
            row['next_partial_step'] = 'Follow catalog/two_tier/WORKLIST.json; strict event admission remains unchanged.'
    write(old_path,''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in old_rows))
    work = read(CAT/'WORKLIST.json')
    work.update({'execution_status':'ROUND001_VERIFIED_NEXT_BATCH_QUEUED','latest_completed_round':'round001/SUMMARY.json',
                 'current_round':'round001/PLAN.json','application_goal_status_observed':'paused',
                 'engine_note':'User resume request is active. Foreground round001 downloads and verification completed. Available tools cannot resume or edit the application goal; no unattended engine resumption is claimed.',
                 'next_batch':[{'priority':1,'source':'BOAS','action':'Check physical calibration of remaining 17 dual-flow headers; select at most 3 new nights for a bounded download. Use human disconnect code 8 as a separate condition. No event truth inferred.','stop_if':'Invalid required calibration or no additional acquisition-condition value.'},
                               {'priority':2,'source':'DCSM','action':'Reuse already downloaded 255 EDF records; inspect at most 3 for partial-signal utility and update README. Do not download the 153 GB again.','stop_if':'No new use beyond already recorded staging-only limitation.'},
                               {'priority':3,'source':'paper_and_institutional_supplements','action':'Find at most 10 sources across PhysioNet/OpenNeuro/Zenodo/Figshare/Mendeley/OSF/Dataverse; check existing IDs and manifests first. Prioritize paired sensors or measured dropout, with at most 3 original pilots/source.','stop_if':'Unchanged derivative/code-only release, unmet access condition, or no specific research use.'}],
                 'deferred_for_new_evidence':['SIM_APNOEA source clock and padding definition','CPAP_CIRCUM source clock and padding definition'],
                 'round001_counts':{k:summary[k] for k in ['existing_sources_with_new_raw_acquisition','new_independent_dataset_discoveries','new_strict_training_nights','existing_1475_pool_repairs']}})
    for task in work['tasks']:
        if task['id'] in ('recover_useful_partial_datasets','broader_source_search'):
            task['status']='ROUND001_COMPLETE_NEXT_BATCH_QUEUED';task['evidence']='round001/README.md'
        if task['id']=='per_source_readmes':
            task['action']='每张来源卡片有独立 README；19 个已持有原件或适配来源优先展示，仍须区分诊断抽样与训练准入。'
    dump(CAT/'WORKLIST.json',work)
    plan=read(ROUND/'PLAN.json');plan['status']='COMPLETE_PARTIAL_RESULTS';plan['results']='SUMMARY.json';dump(ROUND/'PLAN.json',plan)
    write(ROUND/'README.md',f'''# 广泛收集恢复批次 001 · 2026-12-06

本轮实际下载并检查了 4 个既有来源，新增完全符合训练要求的原始夜为 **0**。其中 3 个此前因缺通道/标签而排除的来源按新目标恢复为部分用途；BIDMC 从线索提升为已取得原件。它们不是 4 个新发现的独立队列。

| 来源 | 本轮取得的单位 | 当前结果 | 可继续做什么 |
|---|---|---|---|
| [BIDMC](../../../partially_compatible/DC-6ec1703b13bd/README.md) | 53 段 8 分钟 ICU 记录，318 文件 | 原生波形校验通过；4 条呼吸点序列异常，1 条无有效 SpO2；没有 apnea/hypopnea 真值 | PPG/呼吸辅助任务与质量研究 |
| [BOAS](../../../partially_compatible/BOAS/README.md) | 3 整夜，15 文件 | 2 夜原生四路可读；1 夜血氧无效；人工标签仅分期 | 鼻压/热敏信号与断开条件研究 |
| [SIM_APNOEA](../../../partially_compatible/SIM_APNOEA/README.md) | 3 短试验，6 配对文件 | 无完整四路和睡眠事件真值；压力 CSV 时钟异常 | 保留诊断，停止扩量等待时钟依据 |
| [CPAP_CIRCUM](../../../partially_compatible/CPAP_CIRCUMFERENCE30/README.md) | 3 短试验，3 文件 | 缺 SpO2/事件真值，时钟异常 | 保留不同传感器诊断，停止扩量 |

上述 342 个主要文件共 {summary['primary_source_bytes']:,} 字节，已重新计算 SHA256。附加许可、清单及 CSV 交叉检查文件在下载清单中单独列出；文件数、片段、试验和整夜不相加为“sample”。本轮没有模型训练/推理，没有旧 1,475 条池内修复，也没有新增事件监督窗口。

另外复核 3 个非 GitHub 发布入口：[官方清单和结果](non_github_source_manifest_search.json)。Mobile Sleep Lab 保留分期用途；Sleep Analysis 是既有队列衍生标记；LPSGM 的 ZIP 本体检查为软件发布。后两者不计独立原始数据，也不反复重下未改变的载荷。

## 去重和验证边界

BIDMC 53 段内未发现全通道定标波形精确重复；其 MIMIC-II 母队列不能重复计。BOAS 三夜作者 pid 不同，同夜鼻压/热敏及同步头带不计新增夜。所有新记录都没有取得“与完整训练集无重复”的证书，不能晋升完整类。

读取检查包括：53 条 WFDB 原生校验码、BOAS 有效四路的独立 MNE 对照、损坏数据拒绝、无效血氧拒绝/缺失保留、6 个异常时间 CSV 默认拒绝。见 [验证结果](READER_VERIFICATION.json) 和 [机器汇总](SUMMARY.json)。波形文件没有在公共 Git 仓库重复打包；本地缓存保留原件，用户可从公开官方地址重建。

## 复现

```bash
python dataset/scripts/download_partial_manifest.py --source BIDMC
python dataset/scripts/download_partial_manifest.py --source BOAS
python dataset/scripts/download_partial_manifest.py --source SIM_APNOEA
python dataset/scripts/download_partial_manifest.py --source CPAP_CIRCUM
python dataset/scripts/verify_partial_round001.py
```

读取与验证依赖 Python 和 NumPy；重新运行独立 MNE 对照的采集脚本还需 MNE。下载器以 [固定清单](DOWNLOAD_MANIFEST.json) 的大小和 SHA256 拒绝变动文件，不伪造缺失通道、时钟或事件。

[下一批持久化队列](../WORKLIST.json) · [完全符合](../../../fully_compatible/README.md) · [部分符合总目录](../../../partially_compatible/README.md)。
''')
    # Current worklist is readable independently of the initial migration receipt.
    lines=['# 当前长期目标：广泛收集，分成两类','',work['objective'],'',
           '[完全符合](../../fully_compatible/README.md) · [部分符合](../../partially_compatible/README.md) · [机器工作清单](WORKLIST.json)','',
           '## 已完成的恢复批次','',
           '[批次 001 下载与逐源结论](round001/README.md)：4 个既有来源取得原件，19 个来源现有数据或适配材料；严格新增 0、旧池修复 0。来源条目和短段不计入 2,000 夜。','',
           '## 下一批执行顺序','']
    for task in work['next_batch']:
        lines += [str(task['priority'])+'. **'+task['source']+'**：'+task['action'],'']
    lines += ['SIM_APNOEA 和 CPAP_CIRCUM 等待新的原始时钟依据，不反复下载；代码/衍生物也仅在载荷改变时复查。每个新来源先看用途、许可和原始文件，再最多抽样 3 条，确认有价值后才扩量。','',
              '## 运行与发布状态','',
              '用户已经要求恢复，以上恢复批次已在本次会话实际执行。应用目标工具仍返回 paused，当前没有恢复/改目标正文接口，因此这里不声称后台自动引擎已经恢复。持久化队列已写入，后续从下一批继续；原模型准入门槛保持不变。','',
              '初始目录发布证据见 [PUBLICATION.json](PUBLICATION.json)；本批发布后回读证据单独记录在 round001，不能用旧回执代替本次发布。','']
    write(CAT/'WORKLIST.md','\n'.join(lines))
    for path,prefix in [(ROOT/'README.md',''),(ROOT.parent/'README.md','dataset/')]:
        content=path.read_text('utf8')
        marker='<!-- partial-round001-current -->'
        if marker not in content:
            link=prefix+'catalog/two_tier/round001/README.md'
            content=marker+'\n**2026-12-06 广泛收集恢复：** 已完成 BIDMC、BOAS、SIM_APNOEA、CPAP_CIRCUM 的部分数据下载与核查；每源 README 已更新，完整训练新增仍为 0。详见[本轮实际结果]('+link+')。\n<!-- /partial-round001-current -->\n\n'+content
            write(path,content)
    print(json.dumps(summary,ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()
