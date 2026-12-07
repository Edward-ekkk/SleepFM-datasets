"""Publish two partial EIT sources with native readers and explicit identity limits."""
import json
import os
import hashlib
from stage_two_tier_payloads import REPO, dump, sha


def main():
    cat = REPO / 'dataset/catalog/two_tier'; out = cat / 'round031'
    root = json.loads((cat / 'WORKLIST.json').read_text('utf8'))
    assert root['current_round'] == 'round031/WORKLIST.json'
    reviews = json.loads((cat / 'source_reviews.json').read_text('utf8'))
    p = cat / 'ADDITIONAL_SOURCES.jsonl'
    sources = [json.loads(s) for s in p.read_text('utf8').splitlines() if s]
    definitions = [
        ('INFIVISION_EIT_18363391', 'Infivision ET1000 healthy breathing EIT examples', '18363391',
         'INFIVISION_download_manifest.json', 'INFIVISION_native_audit.json'),
        ('EITPROCESSING_TEST_17423608', 'EITprocessing healthy-volunteer device tests', '17423608',
         'DRAEGER_EIT_full_download_manifest.json', 'DRAEGER_EIT_full_native_audit.json'),
    ]
    for key, title, record, manifest_name, audit_name in definitions:
        manifest = json.loads((out / manifest_name).read_text('utf8'))
        audit = json.loads((out / audit_name).read_text('utf8'))
        assert not manifest.get('holds') and audit['strict_training_nights_added'] == 0
        assert len(manifest['files']) == (2 if record == '18363391' else 6)
        base = REPO / 'dataset/partially_compatible' / key
        rows = []
        for f in manifest['files']:
            src = REPO / f['cache_path']; assert sha(src) == f['sha256']
            with src.open('rb') as stream:
                assert hashlib.file_digest(stream, 'md5').hexdigest() == f['official_md5'].split(':')[1]
            dst = base / 'data' / f['name']; dst.resolve().relative_to((base / 'data').resolve())
            dst.parent.mkdir(parents=True, exist_ok=True)
            if not dst.exists(): os.link(src, dst)
            assert sha(dst) == f['sha256'] and dst.stat().st_size == f['bytes']
            rows.append({'path': dst.relative_to(REPO).as_posix(), 'bytes': f['bytes'], 'sha256': f['sha256'],
                         'source_url': f.get('source_url', f.get('url')), 'official_md5': f['official_md5'],
                         'storage': 'git_lfs', 'local_body_verified': True})
        dump(base / 'PAYLOADS.json', {'source': key, 'license': 'CC-BY-4.0', 'files': rows,
             'files_count': len(rows), 'bytes': sum(f['bytes'] for f in rows),
             'independent_people': None, 'strict_training_nights_added': 0,
             'remote_body_verification': 'Pending push and selected complete-body readback; local originals verified.'})
        (base / '.gitattributes').write_text('data/** filter=lfs diff=lfs merge=lfs -text\n', encoding='ascii')
        if not any(s['dataset_id'] == key for s in sources):
            sources.append({'dataset_id': key, 'record_id': key, 'title': title,
                            'source_url': f'https://zenodo.org/records/{record}', 'doi': f'10.5281/zenodo.{record}',
                            'license': 'CC-BY-4.0', 'status': 'VERIFIED_PARTIAL_NATIVE_EIT', 'checked_date': '2026-12-07'})
    reviews['INFIVISION_EIT_18363391'] = {
        'entry_kind': 'adapted_or_downloaded_dataset',
        'reason_labels': ['两份EIT原件全浮点解码通过；缺四路PSG与人工睡眠事件，人数及物理标度未核'],
        'latest_review': {'date': '2026-12-07', 'round': 'catalog/two_tier/round031',
                          'evidence': ['INFIVISION_native_audit.json'], 'strict_training_nights_added': 0},
        'readme_markdown': '''# Infivision ET1000 — 健康呼吸EIT示例

**部分符合：两份完整原件可读取，用于设备数据格式和呼吸操纵研究；不能直接用于当前四通道TimeBase，也不能计成两名受试者或两夜PSG。**

[官方发布](https://zenodo.org/records/18363391)，L. Chen、A. Adler等；Infivision Medical Imaging Technology Co. 采集。健康受试者仰卧、佩戴电极带，在ET1000设备上进行平静呼吸、呼气后及吸气后屏息。来源明确记载本人同意公开。平台许可为CC BY 4.0；描述中“Creative Commons Artistic License”措辞不规范，保留该差异，按平台CC BY 4.0署名发布原件。附带EIDORS读取代码为GPL v2或v3，仅作本地格式参照，未执行或按数据许可重新发布。

| 核查项 | 结果 |
|---|---|
| 已下载原件 | Healthy_Lung.mes、Healthy_Lung_Breate_Hold.mes，各6,144,000字节；官方MD5和SHA256均通过 |
| 原生结构 | 各6000帧，每帧256个小端float32；208个测量电压字段、16个注入电流字段、16个注入电压字段、16个保留字段 |
| 独立读取 | 全部3,072,000个浮点值经NumPy与独立struct解码逐值一致；不是抽看几个值 |
| 时间轴 | 来源20帧/秒，对应各300秒名义N/fs；文件没有逐帧时间戳，读取器保留0.05–300秒名义轴，不宣称实测时钟核准 |
| 单位 | 来源激励为0.7mA，电流字段恒约8.22624e-7；两者物理标度未确认，不据此推算阻抗单位 |
| 信号质量 | 测量字段全部有限且非零；注入电压及保留字段全零属于文件布局，不能算传感器掉线 |
| 标签 | 屏息是实验操纵，无人工睡眠事件起止、分期或AHI；演示代码的绘图区间不是事件标签 |
| 去重 | 两个文件SHA不同，完整测量帧及完整单测量通道向量跨文件无精确相同项；不能证明人员独立，未完成跨库或完整训练集去重 |

这里的208个电压字段不是208个PSG通道。当前模型需要的气流、胸带、腹带、SpO2及人工呼吸事件并不齐全。监督窗口不适用；严格准入、旧1475条修复、新模型推理均为0。

```python
from dataset.scripts.infivision_mes_reader import read_mes
r = read_mes('data/Healthy_Lung.mes')
voltage = r['measured_voltage_fields']  # 原始6000×208，不做滤波或重采样
```

[原件清单](PAYLOADS.json) · [完整审计](../../catalog/two_tier/round031/INFIVISION_native_audit.json) · [来源元数据](../../catalog/two_tier/round031/ZENODO_18363391_primary.json) · [读取器](../../scripts/infivision_mes_reader.py) · [来源身份](metadata.json)
'''}
    a = json.loads((out / 'DRAEGER_EIT_full_native_audit.json').read_text('utf8'))
    assert len(a['identical_image_export_pairs']) == 1
    assert all(f['every_frame_and_field_independent_decode_equal'] for f in a['files'])
    table = '\n'.join(f"| {f['file'].removeprefix('draeger_')} | {f['frames']} | {f['clock']['diagnostic_first_to_last_seconds']:.2f} | {f['clock']['status']} |" for f in a['files'])
    reviews['EITPROCESSING_TEST_17423608'] = {
        'entry_kind': 'adapted_or_downloaded_dataset',
        'reason_labels': ['Dräger六导出全帧独立读取；跨午夜两版本同记录去重；气流缺失、压力不配对，无睡眠事件'],
        'latest_review': {'date': '2026-12-07', 'round': 'catalog/two_tier/round031',
                          'evidence': ['DRAEGER_EIT_full_native_audit.json'], 'strict_training_nights_added': 0},
        'readme_markdown': '''# EITprocessing测试数据 — Dräger部分已核

**部分符合：取得六份Dräger原始导出，逐帧独立解码通过。两份跨午夜文件是同一次记录的不同软件导出版本，计入同一组；六个文件只形成五个内容组，不能当六名受试者或六夜PSG。**

[官方发布](https://zenodo.org/records/17423608)，Peter Somhorst / Erasmus MC，2025年10月、v1.0、CC BY 4.0。健康志愿者数据为软件测试采集，部分从其他数据选择而来，来源说明已获受试者及数据所有者公开许可。受试者人数及跨来源人员身份没有完整列表，仍未确认。

原发布有12个文件，含Dräger、Sentec、Timpel三种设备。本轮先固定抽Dräger文件名首、中、末三份，独立解码通过后补齐六份Dräger文件，共105,985,360字节。Sentec的a/b是同一记录的分段，Timpel文件较大；它们本轮未下载，也不计入已核数量。官方描述把两种time_wrap导出重复写为v120文件名，实际文件清单及内容已分别核对。

| 导出文件（省略draeger_前缀） | 帧数 | 首末时间跨度/秒 | 时钟核查 |
|---|---:|---:|---|
''' + table + '''

上述跨度不是人工睡眠时长或可监督时长。每帧是32×32重建阻抗图像，保留时间、未命名字段、设备极值标志、事件编号及原文、时序错误标志、52或58个Medibus字段。全体帧和字段均经NumPy与独立struct解码逐值一致；所有影像值有限，时序错误标志为0。

| 项目 | 结果及使用限制 |
|---|---|
| 采样及跨午夜 | 四份非跨午夜记录的实际时戳符合20或50Hz；两种跨午夜导出都在零基索引1496之后回零。另给加一天的诊断轴，步长约0.05秒，无额外间断；原始时轴始终保留，无日期可用于跨设备对齐 |
| 版本去重 | v120/v130的完整影像及原始时间数组完全相同，虽然文件SHA不同；按同一内容组计数，其余全影像哈希不同。尚未做裁剪/时移匹配、人员或训练集去重 |
| 标准气流等字段 | 气道压力、气流、容量、三种CO2字段全是来源读取器定义的缺失哨兵；不能因为列存在就声称有真实气流 |
| 数值有效性 | 多个其他Medibus参数恒为−1000，虽未触发来源的＜−1e30哨兵规则，也不能当成物理有效值。读取器明确区分“未命中哨兵”与“生理有效” |
| pressure pod | 两份文件的附加压力数据被作者明确注明与受试者呼吸无关。50Hz文件四个附加压力字段各有2个哨兵点；保留原值，不插补、不当成配对气流真值 |
| 条件及标签 | 来源包含混乱呼吸、讲话、运动、固定呼吸节律及床垫充气标志。设备极值、记录标记和约两分钟的操纵阶段均不是人工睡眠呼吸事件，不生成临床阳性标签 |

该源可用于设备格式、时钟回零和记录版本去重研究。没有目标四通道组合、人工睡眠呼吸事件或睡眠分期，不能直接推理当前TimeBase。临床监督窗口不适用；严格准入、旧1475条修复及新模型推理均为0。

```python
from dataset.scripts.draeger_eit_native_reader import read_draeger_eit, diagnose_midnight_wrap
r = read_draeger_eit('data/draeger_20Hz_healthy_volunteer_time_wrap_v130.bin')
original_time = r['raw_seconds_of_day']
diagnostic = diagnose_midnight_wrap(original_time)  # 单独返回，不覆盖原时轴
# r['medibus_present_by_upstream_sentinel'] 不是生理有效性判定。
```

原件按CC BY 4.0保留来源署名。[读取格式依据](https://github.com/EIT-ALIVE/eitprocessing/blob/main/eitprocessing/datahandling/loading/draeger.py)来自Apache-2.0项目，固定Git blob见证据，未执行上游代码。

[原件清单](PAYLOADS.json) · [全帧审计与去重](../../catalog/two_tier/round031/DRAEGER_EIT_full_native_audit.json) · [原始元数据](../../catalog/two_tier/round031/ZENODO_17423608_primary.json) · [字段定义](../../catalog/two_tier/round031/DRAEGER_FRAME_SCHEMA.json) · [读取器](../../scripts/draeger_eit_native_reader.py) · [来源身份](metadata.json)
'''}
    r = json.loads((cat / 'round030/PUBLIC_BODY_READBACK.json').read_text('utf8'))
    assert len(r['files']) == 3 and all(f['matches_local_verified_original'] for f in r['files'])
    p = REPO / 'dataset/partially_compatible/DC-99f0ff27f77f/PAYLOADS.json'
    m = json.loads(p.read_text('utf8')); m['remote_body_verification'] = 'Three new complete MAT bodies anonymously read back at e8b40b48 and SHA256 matched; not a reread of all96MAT. See round030/PUBLIC_BODY_READBACK.json.'; dump(p, m)
    reviews['DC-99f0ff27f77f']['readme_markdown'] += '\n[公开原件回读](../../catalog/two_tier/round030/PUBLIC_BODY_READBACK.json)：固定提交e8b40b48的三份新增完整MAT匿名下载后SHA256一致，范围为三份，不宣称全96份重读。\n'
    dump(cat / 'source_reviews.json', reviews)
    (cat / 'ADDITIONAL_SOURCES.jsonl').write_text(''.join(json.dumps(s, ensure_ascii=False) + '\n' for s in sources), encoding='utf8')
    summary = {'date': '2026-12-07', 'status': 'CHECKPOINT_COMPLETE_CONTINUE_COLLECTION',
               'new_partial_sources_with_native_readers': 2, 'new_original_files': 8,
               'new_original_bytes': 118273360, 'new_independent_subject_count': None,
               'Draeger_exports': 6, 'Draeger_image_time_groups_after_version_dedup': 5,
               'Draeger_duplicate_export_pairs': 1, 'Infivision_files': 2,
               'existing_1475_repairs': 0, 'strict_training_nights_added': 0, 'new_TimeBase_evaluations': 0,
               'raw_content_unchanged_through_storage_compression': True, 'next_round': 'round032/WORKLIST.json'}
    dump(out / 'SUMMARY.json', summary)
    (out / 'README.md').write_text('''# 第31轮：两种EIT来源、原生时轴与导出版本去重

两份Infivision测量文件、六份Dräger导出共118,273,360字节通过官方MD5、SHA256和全数值独立解码。Dräger跨午夜v120/v130完整影像及时间一致，作为同一组；原时轴保留，午夜回零另给诊断结果。标准气流字段全缺失，压力pod与呼吸不配对，均归“部分符合”，严格准入、新TimeBase推理和旧1475条修复均为0。

17份既有大文本原件使用NTFS透明压缩，压缩后的全部SHA256与清单一致，未修改原始字节。一项未展开的旧LFS指针在操作前被校验拦下，未压缩，也不是数据损坏。剩余容量仍须为下载、LFS副本和1GiB底线预算。

[Infivision](../../../partially_compatible/INFIVISION_EIT_18363391/README.md) · [Dräger](../../../partially_compatible/EITPROCESSING_TEST_17423608/README.md) · [压缩核查](NTFS_COMPRESSION_RECOVERY_CHECK.json) · [计数](SUMMARY.json) · [下一轮](../round032/WORKLIST.json)
''', encoding='utf8')
    w = json.loads((out / 'WORKLIST.json').read_text('utf8')); w['status'] = 'CHECKPOINT_COMPLETE_ADVANCE'
    w['tasks'][0]['status'] = 'TWO_ORIGINALS_INDEPENDENTLY_DECODED_PARTIAL'
    w['tasks'][1]['status'] = 'SIX_DRAEGER_EXPORTS_DECODED_ONE_VERSION_DUPLICATE_PAIR'
    w['tasks'][-1]['status'] = 'CONTINUED_ROUND032'; dump(out / 'WORKLIST.json', w)
    tasks = [
        {'priority': 1, 'source': 'EITPROCESSING_TEST_17423608', 'status': 'SENTEC_FORMAT_PREFLIGHT',
         'action': 'Inspect author Sentec loader and split-record identity before bounded pilot; do not count a/b as separate people. Timpel storage gate remains.'},
        {'priority': 2, 'source': 'PRIMARY_ACQUISITION_SEARCH', 'status': 'RUNNING',
         'action': 'Continue non-GitHub primary waveform releases; DOI/subject aliases dedup first, human/raw/label gate before download, fixed first/middle/last pilots.'},
        {'priority': 3, 'source': 'DC-2cab17f231dd', 'status': 'HOLD_STORAGE_PEAK_BUDGET',
         'action': '613MB database plus LFS copy still exceeds 1GiB reserve budget; no unchanged download retry.'},
        {'priority': 4, 'source': 'PUBLICATION_AND_MIRROR', 'status': 'AFTER_CHECKPOINT_PUSH',
         'action': 'Anonymous full-body selected readback; metadata-only D mirror update preserving unrelated MARSH local file.'},
    ]
    dump(cat / 'round032/WORKLIST.json', {'status': 'RUNNING', 'batch_completion_is_not_stop': True, 'tasks': tasks})
    root.update(latest_completed_round='round031/SUMMARY.json', latest_checkpoint='round031/SUMMARY.json',
                current_round='round032/WORKLIST.json', next_batch=tasks); dump(cat / 'WORKLIST.json', root)
    print(json.dumps(summary), flush=True)


if __name__ == '__main__':
    main()
