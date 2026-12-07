"""Evidence audit of material possession and task-specific use; never admits training.

Rehashes locally hydrated public payloads, checks LFS pointer identities, binds
existing native audits and model results, and recounts the historical registries.
No downloads, model execution, threshold changes or source-byte modifications.
"""
import collections
import argparse
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DATA = REPO / 'dataset'
CAT = DATA / 'catalog/two_tier'
OUT = CAT / 'usability_audit_20261207'
EXP = DATA / 'experiment_ready'
MODEL = DATA / 'catalog/event2000/acquisition_robustness/overnight_20261205'

EVENT = {'APSAA', 'PSG_AUDIO', 'PHYSIONET_2018', 'isleeps_combined', 'UCDDB', 'OSASUD', 'PSG_IPA'}
OTHER_MODEL = {'APNEA_ECG', 'respiration_insomnia', 'RICHSLEEP', 'neonatal_robin', 'pediatric_psg9'}
NATIVE_FOUR = {'BOAS', 'WESTRO_COPD_AUTHOR_SAMPLE'}
NON_WAVEFORM = {'DC-2e72cab440c1', 'RESPIRATOR_TRAINING', 'CONTROLLED_BREATHING_STATS', 'PUPIL_RESP_OSF_NK7ZH'}
DEMO = {'BREATHMETRICS_SAMPLE'}
LABELS = {
    'adult_event_model_evaluation': '成人四通道及人工事件对照：已有限定条件模型实验',
    'other_model_inference': '已有模型推理：参考、时钟或人群限制需单列',
    'native_four_not_model_adapted': '原生四通道已核：尚未完成当前模型适配',
    'auxiliary_signals': '其他模态/监护时序：辅助研究或读取诊断',
    'tables_or_derived_only': '仅参数表、汇总表或派生数据',
    'example_only': '工具箱示例：采集身份与用途证据不足',
}
TASKS = {
    'APSAA': '同夜鼻压/热敏窗口事件比较；无逐夜人工TST或临床AHI，记录时长指数不能称临床AHI。',
    'PSG_AUDIO': '诊断段鼻压/热敏比较、覆盖与AHI误差分析；低覆盖和质控敏感性版本分开，不能推广全夜。',
    'PHYSIONET_2018': 'MGH窗口及夜级误差分析；AIRFLOW类型、治疗段、睡眠参考和源内结果需分开，完整训练去重未覆盖全体。',
    'isleeps_combined': '卒中成人双气流事件比较；88条有双路输出，83条可按ID匹配官方AHI，镜像与SN28/SN15不新增夜。',
    'UCDDB': '25条已做事件窗口评估；可对照发布AHI，人工分期起点未核准，不能宣称手工TST复算已通过。',
    'OSASUD': '30条已做四通道事件窗口及血氧缺测暴露分析；夜级发布参考按记录时长，不等同睡眠AHI。',
    'PSG_IPA': '20条信号推理；10条有呼吸参考，其中5条多评分者呼吸任务完成专项训练去重，另外5条临床参考单列。',
    'APNEA_ECG': '70条来源中只有8条呼吸伴随记录适配四通道；可推理及发布AHI对照，分钟标签不支持精确10秒窗口监督。',
    'respiration_insomnia': '82条热敏推理、81条鼻压有输出；聚合及条件性对齐分析可复查，精确事件到MAT时钟未最终成立。',
    'RICHSLEEP': '24条四通道推理与信号诊断；无可靠呼吸事件或AHI真值，健康招募不能替代正常标签。',
    'neonatal_robin': '19条新生儿四通道推理和历史事件适配；使用作者协议时钟，人群与短事件规则不得混入成人实验，无整夜AHI参考。',
    'pediatric_psg9': '9条儿童四通道推理；事件/分期到EDF时钟未证明，8条固定数值区间分析不能称儿童临床严重程度准确率。',
    'BOAS': '20夜原生PSG，19夜双气流；配对气流/分期研究，读取器未实现当前TimeBase窗口，缺人工呼吸事件。',
    'WESTRO_COPD_AUTHOR_SAMPLE': '1条13.5小时四路EDF原生解码；可研究气流/胸腹/血氧采集，缺人工事件与分期，未适配当前模型，再分发许可待核。',
    'DC-2e72cab440c1': '吞咽与呼吸研究的两份PDF参数表；不是65条连续波形或睡眠事件记录。',
    'RESPIRATOR_TRAINING': '两份生理参数/呼吸机控制表；1000行不是1000名受试者或原始采集记录。',
    'CONTROLLED_BREATHING_STATS': '控制呼吸研究的34行汇总表；不含原始波形与逐样本时间轴。',
    'PUPIL_RESP_OSF_NK7ZH': '瞳孔及呼吸相位派生数组，时间/长度不一致；没有原始呼吸波形，不能从相位伪造气流。',
    'BREATHMETRICS_SAMPLE': '一个已解码的呼吸向量可作读取示例；人员、传感器、单位及数据许可未明确，不计独立人体实验数据集。',
    'CPAP_CIRCUMFERENCE30': '只用于原生压力、围度及异常时钟诊断；试读未通过单调时钟，不支持连续监督或模型ACC。',
    'SIM_APNOEA': '只用于原生压力/光电容积及异常时钟诊断；主动屏息不等于临床事件，不支持当前模型ACC。',
    'HAPP': '20人发布版1Hz监护参数的缺测/格式分析；作者已填充，RR不是呼吸波形，无原始采集故障真值。',
    'TEXHYPE': '10条原件中8条时钟可读、2条HOLD；可做纺织呼吸带和按钮标记诊断，79派生窗不计原始记录。',
    'DC-6058989292ce': '46组呼吸运动/相位材料可做波形诊断；标签时间支持未核，不能直接声称相位监督可用。',
    'DC-f010c851ca7e': '29条热敏/阻抗等波形可用于单模态读取；峰值标记的时间基准HOLD，不直接计算受监督呼吸率性能。',
}
OVERRIDE_EVIDENCE = {
    'SLEEP_PPG43': ['round005/SLEEP43_native_audit.json'],
    'FIGSHARE_BCG32_212NIGHTS': ['round007/BCG_pair_native_audit.json'],
    'DC-77a9655da58b': ['round006/RSA_native_audit.json'],
    'DC-7a3f51a8413a': ['round006/CAPNOBASE_native_audit.json'],
    'NASAL_HOLTER97': ['round007/NASAL_HOLTER_native_audit.json'],
    'CONTROLLED_BREATHING_STATS': ['round007/CONTROLLED_BREATHING_table_audit.json'],
}


def read(p): return json.loads(p.read_text('utf8'))
def sha(p):
    with p.open('rb') as f: return hashlib.file_digest(f, 'sha256').hexdigest()
def dump(p, x):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(x, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
def lines(p): return [json.loads(s) for s in p.read_text('utf8').splitlines() if s]
def category(sid):
    for ids, label in [(EVENT, 'adult_event_model_evaluation'), (OTHER_MODEL, 'other_model_inference'),
                       (NATIVE_FOUR, 'native_four_not_model_adapted'), (NON_WAVEFORM, 'tables_or_derived_only'),
                       (DEMO, 'example_only')]:
        if sid in ids: return label
    return 'auxiliary_signals'


def payload_inventory():
    rows = []; cache = {}; total_bytes = 0
    for manifest in sorted((DATA / 'partially_compatible').glob('*/PAYLOADS.json')):
        for item in read(manifest).get('files', []):
            p = (REPO / item['path']).resolve(); p.relative_to(REPO.resolve())
            result = {k: item[k] for k in ['path', 'bytes', 'sha256']}
            result['folder_id'] = manifest.parent.name
            if not p.is_file(): result['local_status'] = 'MISSING_WORKTREE_FILE'
            elif p.stat().st_size < 1024 and p.read_bytes().startswith(b'version https://git-lfs.github.com/spec/v1\n'):
                text = p.read_text('ascii'); match = re.search(r'oid sha256:([a-f0-9]{64})\nsize (\d+)', text)
                result['local_status'] = 'LFS_POINTER_IDENTITY_OK_NOT_HYDRATED' if match and match[1] == item['sha256'] and int(match[2]) == item['bytes'] else 'LFS_POINTER_IDENTITY_MISMATCH'
            elif p.stat().st_size != item['bytes']: result['local_status'] = 'BODY_SIZE_MISMATCH'
            else:
                stat = p.stat(); key = (stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns)
                if key not in cache:
                    cache[key] = sha(p); total_bytes += stat.st_size
                result['local_status'] = 'BODY_SHA256_OK' if cache[key] == item['sha256'] else 'BODY_SHA256_MISMATCH'
            rows.append(result)
        print('Payload checked:', manifest.parent.name, flush=True)
    report = {'scope': 'All published-source manifest entries; locally hydrated bodies fully hashed; pointers checked without downloading. Does not revalidate waveform semantics.',
              'files': rows, 'counts': dict(collections.Counter(x['local_status'] for x in rows)),
              'distinct_local_files_hashed': len(cache), 'logical_bytes_hashed': total_bytes}
    dump(OUT / 'PAYLOAD_LOCAL_INTEGRITY.json', report)
    return report


def private_inventory(universe, public):
    rows = []; sources = {}
    fallback = {'DC-7a3f51a8413a': CAT / 'round006/CAPNOBASE_download_manifest.json',
                'NASAL_HOLTER97': CAT / 'round007/NASAL_HOLTER_download_manifest.json'}
    for r in universe:
        if r['folder_id'] in public: continue
        sid = r['source_id']; manifest = DATA / 'partially_compatible' / r['folder_id'] / 'ORIGINALS_LOCAL_ONLY.json'
        if not manifest.exists(): manifest = fallback.get(sid)
        if manifest is None:
            sources[sid] = {'status': 'PRIVATE_OR_SERVER_DATA_NOT_RECHECKED_LOCALLY',
                            'reason': 'Model results/registries exist; no local original manifest in this collection directory. No new download or server inspection.'}
            continue
        checked = []
        for f in read(manifest)['files']:
            if not f.get('cache_path') or not f.get('sha256'):
                checked.append({'status': 'ENTRY_WITHOUT_LOCAL_HASH_BINDING'}); continue
            p = (REPO / f['cache_path']).resolve(); p.relative_to((REPO / 'private_cache').resolve())
            status = 'MISSING_LOCAL_CACHE'
            if p.is_file():
                status = 'BODY_SHA256_OK' if sha(p) == f['sha256'] and p.stat().st_size == f['bytes'] else 'BODY_INTEGRITY_MISMATCH'
            item = {'source_id': sid, 'cache_path': f['cache_path'], 'bytes': f['bytes'], 'sha256': f['sha256'], 'status': status}
            checked.append(item); rows.append(item)
        sources[sid] = {'manifest': manifest.relative_to(REPO).as_posix(), 'counts': dict(collections.Counter(x['status'] for x in checked))}
        print('Private original manifest checked:', sid, flush=True)
    result = {'sources': sources, 'files': rows, 'counts': dict(collections.Counter(x['status'] for x in rows)),
              'source_license_unchanged': True, 'private_files_republished': False}
    dump(OUT / 'PRIVATE_LOCAL_INTEGRITY.json', result)
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--reuse-public-integrity', action='store_true', help='Reuse the already completed local-body audit in this unchanged working session; not a new body rehash')
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    before = sha(EXP / 'training_ready_v2/admission.json')
    catalog = lines(CAT / 'catalog.jsonl'); held = [r for r in catalog if r['entry_kind'] == 'adapted_or_downloaded_dataset']
    assert len(held) == 66, 'Reassess fixed audit scope when source roster changes'
    public = {p.parent.name: p for p in (DATA / 'partially_compatible').glob('*/PAYLOADS.json')}
    held_folders = {r['folder_id'] for r in held}
    extra = [r for r in catalog if r['folder_id'] in public and r['folder_id'] not in held_folders]
    assert [r['source_id'] for r in extra] == ['PUPIL_RESP_OSF_NK7ZH']
    universe = held + extra
    audit = read(OUT / 'PAYLOAD_LOCAL_INTEGRITY.json') if args.reuse_public_integrity else payload_inventory()
    private = private_inventory(universe, public)
    errors = [r for r in audit['files'] if r['local_status'] not in ['BODY_SHA256_OK', 'LFS_POINTER_IDENTITY_OK_NOT_HYDRATED']]
    assert not errors, f'Payload failures require review: {errors[:3]}'
    counts = {'inference': collections.Counter(), 'event': collections.Counter()}
    registries = collections.defaultdict(set); readers = collections.defaultdict(set)
    record_sets = {'inference': collections.defaultdict(set), 'event': collections.defaultdict(set)}
    technical = read(EXP / 'training_ready_v2/source_technical_index.json')
    for batch in technical['batches']:
        for mode in counts:
            p = EXP / batch[mode + '_registry']
            for row in lines(p):
                sid = row['dataset_id']; counts[mode][sid] += 1
                record_sets[mode][sid].add(row.get('canonical_record_id', row['record_id']))
                registries[sid].add(p)
                readers[sid].add(EXP / batch['reader'])
    assert set(counts['inference']) == EVENT | OTHER_MODEL
    assert sum(counts['inference'].values()) == 1613 and sum(counts['event'].values()) == 1475
    quality = collections.Counter(r['dataset_id'] for r in lines(EXP / 'training_ready_v2/registry.jsonl'))
    model_files = {sid: MODEL / 'ahi_by_night/other_sources.json' for sid in OTHER_MODEL | {'UCDDB', 'OSASUD', 'PSG_IPA'}}
    model_files.update({'APSAA': MODEL / 'ahi_by_night/spain.json', 'PSG_AUDIO': MODEL / 'ahi_by_night/athens.json',
                        'PHYSIONET_2018': MODEL / 'ahi_by_night/mgh.json', 'isleeps_combined': MODEL / 'ahi_by_night/india.json'})
    bound = {}; report_rows = []
    for r in sorted(universe, key=lambda r: (category(r['source_id']), r['source_id'])):
        sid = r['source_id']; group = category(sid); base = DATA / 'partially_compatible' / r['folder_id']
        text = (base / 'README.md').read_text('utf8'); metadata = read(base / 'metadata.json')
        evidence = set(); lr = r.get('latest_review') or {}
        for name in lr.get('evidence', []): evidence.add(DATA / lr['round'] / name)
        for name in OVERRIDE_EVIDENCE.get(sid, []): evidence.add(CAT / name)
        for prior in metadata.get('prior_evidence', []):
            for ev in prior.get('evidence', []):
                if isinstance(ev, dict) and ev.get('path') and ev['path'].endswith('.json'):
                    p = DATA / ev['path']
                    if p.is_file(): evidence.add(p)
        if sid in model_files:
            evidence.add(model_files[sid]); evidence.update(registries[sid]); evidence.update(readers[sid])
        if not evidence: raise AssertionError(f'No substantive evidence for {sid}')
        for p in evidence:
            assert p.is_file(), str(p)
            rel = p.relative_to(REPO).as_posix()
            if rel not in bound: bound[rel] = {'sha256': sha(p), 'bytes': p.stat().st_size}
        scripts = [p.relative_to(REPO).as_posix() for p in readers[sid]]
        for link in re.findall(r'\]\(([^)]+\.py)\)', text):
            p = (base / link).resolve()
            if p.is_file() and p.is_relative_to(REPO.resolve()): scripts.append(p.relative_to(REPO).as_posix())
        local = [f for f in audit['files'] if f['folder_id'] == r['folder_id']]
        row = {'source_id': sid, 'folder_id': r['folder_id'], 'title': r['title'], 'category': group,
               'category_label': LABELS[group], 'source_urls': r['source_urls'],
               'use_and_boundary': TASKS.get(sid, '按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：' + '；'.join(r['reason_labels'])),
               'observed_scope_from_readme': next((l.strip('* ') for l in text.splitlines() if l.startswith('**部分符合')), '')[:500],
               'native_reader_paths': sorted(set(scripts)), 'evidence_paths': sorted(p.relative_to(REPO).as_posix() for p in evidence),
               'existing_frozen_model_result': sid in model_files, 'current_model_adapter_evidence': sid in counts['inference'],
               'raw_four_channel_evidence_but_no_model_adapter': sid in NATIVE_FOUR,
               'historical_inference_registry_rows': counts['inference'].get(sid, 0),
               'historical_event_registry_rows': counts['event'].get(sid, 0),
               'historical_quality_candidate_rows': quality.get(sid, 0),
               'historical_registry_exact_id_duplicates': {m: counts[m].get(sid, 0) - len(record_sets[m].get(sid, set())) for m in counts},
               'strict_training_final_admission': False, 'all_source_records_training_independence_certified': False,
               'public_payload_manifest_present': bool(local), 'public_payload_entries': len(local),
               'local_public_payload_status_counts': dict(collections.Counter(f['local_status'] for f in local)),
               'private_original_manifest_present': (base / 'ORIGINALS_LOCAL_ONLY.json').exists(),
               'private_local_availability_check': private['sources'].get(sid),
               'whole_source_all_records_task_ready_claimed': False,
               'review_scope': 'Existing native/readout/model evidence audited, selected task scope explicitly bounded. No new model inference or universal waveform-QC pass.'}
        report_rows.append(row)
        dump(base / 'USABILITY.json', row)
    cats = dict(collections.Counter(r['category'] for r in report_rows))
    assert cats == {'adult_event_model_evaluation': 7, 'auxiliary_signals': 48, 'example_only': 1,
                    'native_four_not_model_adapted': 2, 'other_model_inference': 5, 'tables_or_derived_only': 4}, cats
    assert sha(EXP / 'training_ready_v2/admission.json') == before
    summary = {'date': '2026-12-07', 'status': 'EVIDENCE_AND_LOCAL_PAYLOAD_AUDIT_COMPLETE',
               'baseline_held_or_adapted_catalog_sources': 66, 'additional_published_derived_source_not_in_baseline': 1,
               'material_source_union_audited': 67, 'source_entries_not_confirmed_independent_cohorts': True,
               'public_payload_source_directories': len(public), 'public_payload_sources_within_original66': len(held_folders & set(public)),
               'categories': cats, 'category_labels': LABELS,
               'current_model_adapter_and_actual_inference_sources': 12, 'adult_event_evaluation_sources': 7,
               'historical_four_channel_inference_rows': 1613, 'historical_event_rows_including_neonatal': 1475,
               'historical_quality_candidate_rows': sum(quality.values()), 'strict_final_admitted_sources': 0,
               'new_downloads': 0, 'new_model_inference': 0, 'training_admission_sha256_unchanged': before,
               'public_local_integrity_counts': audit['counts'], 'raw_byte_hash_checks_not_full_signal_QC': True,
               'private_local_integrity_counts': private['counts'],
               'public_integrity_receipt_reused_on_report_refresh': args.reuse_public_integrity,
               'pending_separate_work': ['Sentec four original files already downloaded inround032; only structural scan, not native-reader or model qualification',
                                         'Historical or server-only holdings outside catalog66/public-manifest union are not newly re-certified by this audit'],
               'corrections': ['The56 public-manifest sources are not a subset of the66 held/adapted labels:55 overlap plus one phase-derived source.',
                               'Zero final training admissions does not mean zero model-adapted or evaluated datasets.',
                               'Source counts, registry rows, files, windows and independent people are not interchangeable.']}
    dump(OUT / 'SUMMARY.json', summary)
    dump(OUT / 'DATASET_USABILITY.json', {'summary': summary, 'sources': report_rows})
    dump(OUT / 'EVIDENCE_BINDINGS.json', {'input_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=REPO, text=True).strip(),
                                       'files': bound, 'scope': 'Exact files supporting reused native/model conclusions; not rerun model evaluations'})
    intro = '''# 数据集可用性逐源排查（2026-12-07）

**12个来源已有当前四通道TimeBase适配与实际推理；其中7个具备成人原生人工事件对照实验。正式训练终审仍为0，不能把这些概念合并。**

本次核对原66个“已有原件/适配材料”条目，并发现另有一个已公开的呼吸相位派生来源不在该标签中，合计审查67个材料来源。不是67个独立临床队列，也不是67个都能直接输入模型。公开原件/附件目录56个，其中55个属于原66条，另一个是派生来源；修正此前“其中56个”的不准确说法。

| 用途分组 | 来源数 | 能否直接用于当前模型 |
|---|---:|---|
| 成人四通道、已有人工事件对照实验 | 7 | 仅已核子集与既有实验协议；不代表全体独立外测或训练终审 |
| 已有四通道推理，但标签/时钟/人群需单列 | 5 | 推理、限定参考或特定人群；不能一概作为成人事件监督 |
| 原生四通道存在，尚未适配当前模型 | 2 | 当前不直接使用，缺事件参考 |
| 其他模态或监护时序 | 48 | 辅助研究或读取诊断；部分时钟/标签仍HOLD，不宣称48个统一通过实验验收 |
| 参数表/汇总表/呼吸相位派生材料 | 4 | 不算原始呼吸波形数据集 |
| 采集身份不足的工具箱示例 | 1 | 仅格式/方法示例，不计人体队列 |

历史读取索引逐文件重计为1,613条四通道记录，事件索引1,475条（含19条新生儿），历史训练质量候选1,108条；这些都是既有清单口径，不是本次新增或完整训练集去重后的独立样本数。门禁HOLD保持不变。全库波形/人员独立性仍未终审，来源内部已有实验不能自动称为无泄漏外部验证。

正式训练终审暂为0的主要原因：此前去重预筛在平移副本对照中出现漏检，修正后的全范围比对尚未完成，须覆盖完整SHHS及5,542条MESA/MrOS参考等范围。这不等于发现全部数据重复，也不等于此前的限定条件实验没有完成。

本次重新计算本地已展开公开文件的完整SHA256，并核对未展开LFS指针的对象身份。没有重新下载全部数据、逐点重跑全部质控或运行新模型。原生解码及模型结论绑定既有证据的精确哈希；个别记录可用不代表整个来源全部可用。

本地完整文件体核验通过：公开目录2,756个文件条目、私有缓存140个文件条目；另3,998个公开目录条目仅有正确的LFS指针，当前工作副本未展开。这些数字不能解释为全部波形都已在当前机器读取。公开清单6,754条对应6,670个不同文件哈希，多出的84条包含重复许可证和配套标签等，不能换算成84条重复原始记录。

[机器清单](DATASET_USABILITY.json) · [证据绑定](EVIDENCE_BINDINGS.json) · [公开目录本地文件体](PAYLOAD_LOCAL_INTEGRITY.json) · [私有缓存文件体](PRIVATE_LOCAL_INTEGRITY.json) · [当前训练门禁](../../../experiment_ready/training_ready_v2/admission.json)

## 当前模型相关来源

| 来源 | 历史四通道记录 | 历史事件记录 | 明确用途及限制 |
|---|---:|---:|---|
'''
    def source_link(r): return f"[{r['source_id']}](../../../partially_compatible/{r['folder_id']}/README.md)"
    for r in report_rows:
        if r['existing_frozen_model_result']:
            intro += f"| {source_link(r)} | {r['historical_inference_registry_rows']} | {r['historical_event_registry_rows']} | {r['use_and_boundary']} |\n"
    intro += '\n## 全部材料来源的逐项结论\n\n以下每行均绑定来源内USABILITY.json及审计报告；数量单位按各源说明，不按文件或窗口凑样本。\n\n| 来源 | 分组 | 实际可做与缺项 |\n|---|---|---|\n'
    for r in report_rows: intro += f"| {source_link(r)} | {LABELS[r['category']]} | {r['use_and_boundary'].replace('|', '/')} |\n"
    (OUT / 'README.md').write_text(intro, encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False), flush=True)


if __name__ == '__main__': main()
