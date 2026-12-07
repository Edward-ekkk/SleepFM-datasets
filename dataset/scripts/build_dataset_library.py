"""Build a two-tier, provenance-preserving catalogue; never grants training admission.

Run from any directory. Source cards are not counts of independent datasets/nights.
Existing signals, readers, quality policies and admission files remain untouched.
"""
from __future__ import annotations

import collections
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit, parse_qs

ROOT = Path(__file__).resolve().parents[1]
CAT = ROOT / "catalog" / "two_tier"
DATE = "2026-12-06"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def rows(path):
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def dump(path, value):
    write(path, json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def norm_url(value):
    value = unquote(str(value or "")).strip()
    u = urlsplit(value)
    host = (u.hostname or "").lower().removeprefix("www.")
    path = u.path.rstrip("/")
    if host in ("doi.org", "dx.doi.org"):
        return "doi:" + path.lstrip("/").lower()
    if host == "zenodo.org":
        match = re.search(r"/(?:record|records|api/records)/(\d+)", path)
        doi = re.search(r"zenodo\.(\d+)", path)
        if match or doi:
            return "doi:10.5281/zenodo." + (match or doi).group(1)
    persistent = parse_qs(u.query).get("persistentId", [])
    if persistent and persistent[0].lower().startswith("doi:"):
        return persistent[0].lower()
    # Different versions and paths stay separate unless there is explicit identity evidence.
    if host == "github.com":
        path = path.lower()
    return host + path + ("?" + u.query if u.query else "")


def keys(row):
    found = set()
    for key in ("work_id", "record_id", "dataset_id"):
        if row.get(key):
            found.add("id:" + str(row[key]))
    if row.get("doi"):
        found.add("doi:" + str(row["doi"]).lower().removeprefix("https://doi.org/"))
    if row.get("version_doi"):
        found.add("doi:" + row["version_doi"].lower())
    if row.get("source_url") or row.get("url"):
        found.add(norm_url(row.get("source_url") or row["url"]))
    for key in ("canonical_work_id", "canonical_dataset_id", "canonical_original_work_id"):
        if row.get(key):
            found.add("id:" + str(row[key]))
    # Only this explicit alias field is used; related studies and possible overlaps are NOT merged.
    for alias in row.get("known_source_aliases", []):
        if isinstance(alias, dict):
            if alias.get("doi"):
                found.add("doi:" + alias["doi"].lower())
            if alias.get("source_url"):
                found.add(norm_url(alias["source_url"]))
    return found


CORE_NOTES = {
    "APSAA": ("西班牙 Jaén 的整夜呼吸多导与音频；鼻压和热敏可做同夜比较。", "已适配事件窗口；没有 EEG 人工睡眠时长，不能据此直接计算标准整夜 AHI。质量候选仍待训练准入终审。", "鼻压/热敏的冻结模型配对评估、有效覆盖比较。"),
    "PHYSIONET_2018": ("美国 MGH 临床睡眠监测；公开训练部分提供原始波形及人工呼吸事件。", "AIRFLOW 的实际传感器及治疗段需继续区分；全体记录的训练集独立性尚未终审。8 夜的专项去重不能代表整个来源。", "已开展窗口和 AHI 误差分析；按已核子集和参考口径报告。"),
    "PSG_AUDIO": ("雅典临床 PSG 与音频；原始 EDF 分段及人工 RML 标注。", "原始信号存在与通过质控是两回事；部分气流覆盖不足，短暂触顶放宽仅为敏感性实验。质量候选仍待终审。", "鼻压/热敏比较、质控覆盖与 AHI 误差归因。"),
    "UCDDB": ("爱尔兰都柏林成人睡眠呼吸暂停 PSG；25 个原始夜。", "四通道和事件窗口已有适配；人工分期起点仍有待证实，不能把窗口适配视为整夜 TST/AHI 通过。质量候选待终审。", "原生人工事件窗口实验；低采样率、热敏采集条件研究。"),
    "isleeps_combined": ("印度缺血性卒中患者 PSG；EDF 配专家 Excel 事件及分期。", "跨平台镜像不重复计；SN28 是 SN15 的别名。来源内各记录的时长和信号质量不同，历史 31 条质量候选仍待终审。", "卒中人群外部评估、同夜气流传感器比较；按已核参考子集报告 AHI。"),
    "PSG_IPA": ("荷兰临床 PSG；5 个呼吸评分夜有至多 12 位人工评分者，另有 5 个临床任务夜。", "评分者不增加原始夜数。呼吸评分 5 夜的有效覆盖不满足历史训练门槛；它们的专项训练集去重不能推广到另一组 5 夜。", "冻结模型下的多评分者差异、有限覆盖和整夜指标分析。"),
    "respiration_insomnia": ("伊朗失眠/睡眠状态误感知研究；呼吸信号、血氧及配套标签。", "历史严格监督因时钟依据不足暂停；后续 66 夜条件性对齐分析是单独实验，不能自动替代严格准入。", "保留信号推理与有条件的 AHI 对齐实验，明确对齐假设。"),
    "OSASUD": ("卒中单元呼吸监测；30 个原始记录，发布逐秒专家事件参考。", "实测血氧缺失与质量问题须逐夜记录；历史 24 条质量候选未获得当前最终准入。", "真实掉线、血氧覆盖与逐秒事件参考的条件评估。"),
    "APNEA_ECG": ("PhysioNet Apnea-ECG；70 条 ECG 中有 8 条呼吸伴随记录。", "只有分钟级呼吸暂停标签，不能伪造中心 10 秒精确事件真值。8 条呼吸记录是 70 条的子集，不能相加。", "四通道信号推理，或另行定义的 ECG/分钟级辅助任务。"),
    "RICHSLEEP": ("RichSleep 原始 PSG；历史读取包包含 24 条四通道信号记录。", "没有已准入的原生呼吸事件真值；分期起点和长度亦未完成证明。", "信号推理、信号质量和缺损研究。"),
    "neonatal_robin": ("Robin 序列新生儿心肺多导；原始 EDF 与作者标注。", "新生儿不属于成人目标；EDF 头部与作者协议采样率相差 10 倍，必须显式使用已审计的作者时钟。", "单独的新生儿域方法研究；不能并入成人 2,000 夜。"),
    "pediatric_psg9": ("新生儿及儿童 PSG 发布，9 条原始记录。", "XDF 标注与 EDF 信号的时钟关系未完成严格证明；人群亦不属于成人目标。", "四通道信号分析及儿童域适配准备。"),
    "MITBIH_PSG": ("MIT-BIH 多导睡眠数据，公开原始波形与标注。", "已核原生记录没有同时满足当前模型的完整四通道组合。", "已有单通道/部分通道的辅助方法研究。"),
    "APNIWAVE": ("睡眠呼吸暂停雷达数据；发布片段与原始整夜 PSG 不是同一单位。", "没有发布可直接用于当前四通道模型的完整原始 PSG；不能把雷达片段数量当整夜数量。", "雷达模态研究或独立的辅助任务。"),
    "hugcdn2014_oxi": ("公开血氧来源，原始入口及许可见来源记录。", "血氧数据本身不足以确认完整四通道和精确人工事件监督。", "血氧信号与质量研究，具体标签用途须再核。"),
}


def reasons(group, core):
    text = " ".join(str(x[2].get("status", "")) + " " + str(x[2].get("verdict", "")) for x in group).upper()
    out = []
    if core:
        out.append("已有数据/适配材料，最终完整准入未通过")
    patterns = [
        (r"CREDENTIALED|RESTRICTED|QUALIFICATION|REGISTERED_DUA|APPLICATION|TRAINING_REQUIRED", "访问或资质条件未满足"),
        (r"MISSING.*(?:CHANNEL|FLOW|SPO2|QUARTET)|NO.*QUARTET|LACK.*RESPIRATORY|EEG_EOG|RADAR_ONLY", "通道不齐或没有四通道发布证据"),
        (r"STAGE_ONLY|STAGES_ONLY|NO_EVENT|NO_RESPIRATORY_REFERENCE|EPOCH_ONLY|MINUTE|NO.*EVENT_LABEL", "没有合适的精确人工呼吸事件标签"),
        (r"ALIGN|CLOCK|TIME_AXIS|TIMING", "时间对齐未通过"),
        (r"QUALITY|COVERAGE|SHORT|60S|SIMULATED", "时长、信号质量或采集条件有差异"),
        (r"ALIAS|DUPLICAT|MIRROR|FORK", "包含别名/重复发布，不能计新增记录"),
        (r"FIGURE|TABLE|SUMMARY|SUMMARIES|CODE_ONLY|SOFTWARE|PROTOCOL|NEWSLETTER|FALSE_POSITIVE|OUTSIDE.*SCOPE|NO_FILES|只有代码或无数据证据|表格或衍生", "可能仅文档/衍生物/无关搜索命中，不能当作已取得的数据集"),
    ]
    out.extend(label for pattern, label in patterns if re.search(pattern, text))
    return list(dict.fromkeys(out)) or ["来源或模型适配证据未完成核查"]


def compact(row):
    names = ["work_id", "record_id", "dataset_id", "title", "source_url", "url", "doi", "version_doi", "status", "verdict", "reason", "access", "license", "license_spdx_or_id", "license_url", "dataset_attribution", "creators", "derivation_notice", "previous_license_note", "current_verified_conclusion", "previous_limitations", "next_step", "checked_date", "current_review_date", "evidence", "known_source_aliases", "canonical_work_id", "canonical_dataset_id"]
    return {key: row[key] for key in names if key in row}


def md(value):
    return str(value or "未核实").strip().replace("|", "\\|").replace("\n", " ").replace("\r", " ")


def build():
    # Reviews are durable inputs: rebuilding navigation must not erase later
    # waveform evidence or regenerate an obsolete exclusion-only README.
    reviews_path = CAT / "source_reviews.json"
    reviews = read(reviews_path) if reviews_path.exists() else {}
    inputs = [("catalog/event2000/worklist.jsonl", "review"), ("catalog/discovery_source_index.jsonl", "discovery")]
    additional = "catalog/two_tier/ADDITIONAL_SOURCES.jsonl"
    if (ROOT / additional).exists():
        inputs.append((additional, "additional"))
    items = []
    for rel, kind in inputs:
        items.extend((rel, n, row, kind) for n, row in enumerate(rows(ROOT / rel), 1))
    attrs = {}
    for rel in ["catalog/source_attributions.json", "catalog/source_attributions_extensions.json", "catalog/source_attributions_release.json"]:
        for row in read(ROOT / rel).get("datasets", []):
            attrs[row["dataset_id"]] = row
    items.extend(("catalog/source_attributions_release.json", 0, row, "attribution") for row in attrs.values())
    # Keep every original audit entry. Exact IDs, official release URLs and explicit aliases
    # join metadata cards only, not people or physiological recordings.
    parent = list(range(len(items)))
    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    def union(a, b):
        parent[find(a)] = find(b)
    lookup = {}
    for i, item in enumerate(items):
        for key in keys(item[2]):
            if key in lookup:
                union(i, lookup[key])
            else:
                lookup[key] = i
    groups = collections.defaultdict(list)
    for i, item in enumerate(items):
        groups[find(i)].append(item)
    admission = read(ROOT / "experiment_ready/training_ready_v2/admission.json")
    # This catalogue cannot certify a later changed admission file automatically.
    if admission.get("status") != "HOLD_FINAL_VALIDATION_PENDING":
        raise RuntimeError("Admission changed: manually review promotion evidence before rebuilding this migration.")
    quality = read(ROOT / "experiment_ready/training_ready_v2/SUMMARY.json")["per_dataset"]
    catalog, mapping = [], {}
    used_ids = set()
    for group in groups.values():
        core = next((x[2].get("dataset_id") for x in group if x[2].get("dataset_id") in CORE_NOTES), None)
        reviewed = [x for x in group if x[3] == "review"]
        representative = next((x[2] for x in group if core and x[2].get("dataset_id") == core), (reviewed or group)[0][2])
        source_id = core or representative.get("dataset_id") or representative.get("record_id")
        if not source_id:
            source_id = "source_" + hashlib.sha256(str(representative).encode()).hexdigest()[:12]
        safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", source_id)
        if len(safe) > 80:
            safe = safe[:62] + "_" + hashlib.sha256(source_id.encode()).hexdigest()[:12]
        if safe in used_ids:
            safe += "_" + hashlib.sha256(json.dumps(group, sort_keys=True).encode()).hexdigest()[:10]
        used_ids.add(safe)
        rel = "partially_compatible/" + safe
        urls = list(dict.fromkeys(x[2].get("source_url") or x[2]["url"] for x in group if x[2].get("source_url") or x[2].get("url")))
        issues = reasons(group, core)
        kind = "adapted_or_downloaded_dataset" if core else "reviewed_source" if reviewed else "unverified_discovery_lead"
        if not core and any("不能当作" in x for x in issues):
            kind = "non_dataset_or_derivative_search_hit"
        entry = {"source_id": source_id, "folder_id": safe, "title": representative.get("title", source_id), "tier": "partially_compatible", "entry_kind": kind, "readme": rel + "/README.md", "source_urls": urls, "reason_labels": issues, "historical_quality_candidates": quality.get(core, {}).get("records", 0), "current_final_verified_records": None, "is_independent_cohort_count": False, "member_refs": [{"path": x[0], "line": x[1], "id": x[2].get("work_id", x[2].get("record_id", x[2].get("dataset_id")))} for x in group]}
        review = reviews.get(source_id)
        if review:
            entry.update({key: review[key] for key in ("entry_kind", "reason_labels", "latest_review")})
            if review.get('catalog_title'):
                entry['title'] = review['catalog_title']
            if review.get('canonical_source_id'):
                entry['canonical_source_id'] = review['canonical_source_id']
            kind, issues = entry["entry_kind"], entry["reason_labels"]
        catalog.append(entry)
        for x in reviewed:
            mapping[x[2]["work_id"]] = entry
        metadata = dict(entry, schema="dataset_source_card_v1", catalog_updated_date=DATE, review_date_is_not_reverification=True, prior_evidence=[compact(x[2]) for x in group])
        dump(ROOT / rel / "metadata.json", metadata)
        text = ["# " + md(entry["title"]), "", "归档：**部分符合／待核查**。本页保留此前的排除理由，不代表已经下载或能直接训练。", "", "| 项目 | 当前记录 |", "|---|---|", f"| 来源标识 | `{source_id}` |", f"| 条目类型 | `{kind}`；不是独立队列数量证明 |", f"| 尚缺条件 | {md('；'.join(issues))} |", f"| 历史质量候选 | {entry['historical_quality_candidates']} 条；不等于最终准入数量 |", "| 当前最终准入 | 未通过完整终审，不计入 2,000 条严格目标 |", "| 目录整理日期 | 2026-12-06；不是重新验证日期 |", "", "## 来源与访问", ""]
        text.extend(f"- [来源入口 {n}]({u})" for n, u in enumerate(urls, 1))
        licenses = list(dict.fromkeys(str(x[2].get("license_spdx_or_id") or x[2].get("license") or x[2].get("previous_license_note") or "") for x in group))
        text += ["", "许可与访问依据保存在 [metadata.json](metadata.json)。有入口或许可证名称不等于已经满足下载、培训或再分发条件。受限来源只保留说明及已有合法材料。", ""]
        if core:
            acquisition, gap, use = CORE_NOTES[core]
            text += ["## 采集内容与目前用途", "", acquisition, "", "**未完全符合的原因：**" + gap, "", "**可以研究的方向：**" + use, ""]
            old = ROOT / "experiment_ready/datasets" / core / "README.md"
            if old.is_file():
                oldtext = old.read_text(encoding="utf8")
                start = oldtext.find("## 四通道与原生采样率")
                if start >= 0:
                    section = oldtext[start:].split("\n## ", 1)[0]
                    table = "\n".join(line for line in section.splitlines() if line.startswith("|"))
                    text += ["## 已有通道证据", "", table, "", "这里只描述历史已核子集，不能推广到整个发布。模型始终是气流、SpO2、胸带、腹带四路；来源原生存储频率与统一重采样率不是一回事。", ""]
                text += ["## 读取、时间轴、标签及去重", "", f"[逐来源详细说明与读取代码](../../experiment_ready/datasets/{core}/README.md)。旧文档中的历史准入数字须结合当前暂停状态解读。", "", "训练完整门槛：32 Hz、80 秒四通道上下文、10 秒目标；至少 4 小时不重复有效监督、1,440 窗、输入覆盖 ≥80%、已知标签比例 ≥80%，并完成原件、时钟、模型读取和完整去重审查。专项外部评估可使用另外明确核验的子集，不能替代全库训练准入。", ""]
        else:
            text += ["## 通道、标签、时间轴和可用性", "", "目前没有为本条目签发完整模型准入。四通道、事件起止、信号时钟、有效时长、读取代码和训练集去重分别按下面的已有核查记录判断；没有原文件证据的字段保持未核实。来源名称、论文样本量或元数据关键词不能代替验证。", "", "可能用途需在取得并核查原件后确认；仅代码、论文、特征表或无关命中保留为搜索审计，不算已收集的原始数据。", ""]
        text += ["## 已有逐项结论", ""]
        evidence_rows = reviewed or group
        for item in evidence_rows:
            row = item[2]
            status = row.get("status", row.get("verdict", "未核实"))
            finding = row.get("current_verified_conclusion") or row.get("reason") or row.get("previous_limitations") or "尚无逐文件验证结论。"
            text += [f"- **{md(status)}**：{md(finding)}"]
        text += ["", "原始记录、别名依据、检查日期及证据文件路径均在 [metadata.json](metadata.json)；同一来源的镜像/版本不额外计原始夜。目录合并仅用于导航，并未完成波形或受试者去重。", "", "## 后续处理", "", "先明确本来源能支持的具体实验，再核对访问条件与文件清单。合法公开且有明确用途的部分模态数据也可抽样、适配并保留；只因缺少完整四通道或标签不再丢弃目录条目。已证实为重复、纯代码或无关资料的来源不反复下载。晋升完整类别必须附逐记录通过清单和完整证据。", "", "[返回部分符合目录](../README.md) · [分类标准](../../catalog/two_tier/POLICY.md)", ""]
        readme_body = review["readme_markdown"] if review else "\n".join(text)
        use_path = ROOT / rel / "USABILITY.json"
        if use_path.exists():
            use = read(use_path)
            assert use["source_id"] == source_id
            notice = (
                "<!-- task-usability-current -->\n"
                f"**用途排查（2026-12-07）：{use['category_label']}。**\n\n"
                f"{use['use_and_boundary']}\n\n"
                "正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。"
                "[本来源用途清单](USABILITY.json) · "
                "[全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)\n"
                "<!-- /task-usability-current -->\n\n"
            )
            first, separator, rest = readme_body.partition("\n")
            readme_body = first + "\n\n" + notice + rest.lstrip("\n") if separator else readme_body + "\n\n" + notice
        write(ROOT / rel / "README.md", readme_body)
    catalog.sort(key=lambda x: (x["entry_kind"] != "adapted_or_downloaded_dataset", x["title"].lower(), x["source_id"]))
    write(CAT / "catalog.jsonl", "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in catalog))
    dump(CAT / "worklist_mapping.json", {key: value["readme"] for key, value in sorted(mapping.items())})
    stats = {"schema": "two_tier_catalog_snapshot_v1", "date": DATE, "original_worklist_entries": len(rows(ROOT / inputs[0][0])), "original_discovery_entries": len(rows(ROOT / inputs[1][0])), "source_cards_after_metadata_identity_grouping": len(catalog), "fully_compatible_source_cards": 0, "partially_compatible_source_cards_including_leads": len(catalog), "entry_kind_counts": dict(collections.Counter(x["entry_kind"] for x in catalog)), "historical_quality_candidates": sum(x["historical_quality_candidates"] for x in catalog), "current_final_verified_record_count": None, "full_folder_admitted_records": 0, "new_downloaded_original_records_this_reorganization": 0, "new_strict_admissions_this_reorganization": 0, "new_existing_record_repairs_this_reorganization": 0, "all_review_entries_retained": len(mapping) == len(rows(ROOT / inputs[0][0])), "no_independent_cohort_or_record_count_from_source_cards": True, "source_hashes": {rel: sha(ROOT / rel) for rel, _ in inputs}, "training_admission_sha256_unchanged": sha(ROOT / "experiment_ready/training_ready_v2/admission.json")}
    completed_rounds = sorted(p for p in CAT.glob("round*/SUMMARY.json") if p.is_file())
    if completed_rounds:
        stats["latest_acquisition_round"] = completed_rounds[-1].relative_to(CAT).as_posix()
        stats["acquisition_round_count"] = len(completed_rounds)
    stats['snapshot_updated_date'] = read(CAT / 'WORKLIST.json').get('updated_date', DATE)
    stats['date_scope'] = 'date is the initial directory organization date; snapshot_updated_date is the current queue snapshot date'
    payload_groups = collections.defaultdict(list)
    payload_sources = 0
    for manifest in (ROOT / 'partially_compatible').glob('*/PAYLOADS.json'):
        payloads = [f for f in read(manifest).get('files', []) if f.get('storage') == 'git_lfs']
        payload_sources += bool(payloads)
        for f in payloads:
            payload_groups[f['sha256']].append({'path': f['path'], 'bytes': f['bytes']})
    payload_count = sum(len(v) for v in payload_groups.values())
    identity = {
        'scope': 'Existing source PAYLOADS manifest identities; not a new full-body readback, waveform crop/shift or person/training-set dedup.',
        'source_manifests_with_public_lfs_payloads': payload_sources,
        'file_entries': payload_count, 'distinct_file_sha256': len(payload_groups),
        'repeated_hash_file_entries': payload_count - len(payload_groups),
        'file_entries_are_not_original_recording_count': True,
        'duplicate_file_hash_groups': [{'sha256': k, 'files': v} for k, v in payload_groups.items() if len(v) > 1]}
    dump(CAT / 'PAYLOAD_IDENTITY_AUDIT.json', identity)
    stats['public_lfs_payload_manifest_sources'] = payload_sources
    stats['public_lfs_payload_manifest_file_entries'] = payload_count
    stats['public_lfs_payload_manifest_distinct_sha256'] = len(payload_groups)
    stats['payload_manifest_identity_scope'] = identity['scope']
    dump(CAT / "SUMMARY.json", stats)
    index = ["# 部分符合：数据集、候选与历史排除来源", "", "本目录保留不满足全部标准的来源。**部分符合不等于可直接训练**；还包括待核线索、受限来源和非数据搜索命中，分别标注，不能把文件夹数当数据集数或 sample 数。", "", f"本次整理 {len(catalog)} 张来源卡片；原 1,762 条 worklist 和 2,552 条早期发现记录均保留，按明确身份合并导航。没有新增下载或新准入。", "", "## 已有数据或适配材料", "", "| 来源 | 历史质量候选（待终审） | 主要限制 |", "|---|---:|---|"]
    if completed_rounds:
        round_path = completed_rounds[-1].parent.relative_to(ROOT / "catalog").as_posix()
        index[4] = f"归档保留 {len(catalog)} 张来源卡片；原始目录整理没有新增下载。后续实际下载、抽样和缺项分别见[最新批次](../catalog/{round_path}/README.md)。卡片数不是原始记录数。"
    for entry in catalog:
        if entry["entry_kind"] == "adapted_or_downloaded_dataset":
            gap = CORE_NOTES[entry['source_id']][1] if entry['source_id'] in CORE_NOTES else '；'.join(entry['reason_labels'])
            index.append(f"| [{md(entry['title'])}]({entry['folder_id']}/README.md) | {entry['historical_quality_candidates']} | {md(gap)} |")
    index += ["", "## 全量来源索引", "", "每个条目都有单独 README 和 metadata.json；先看已审来源，未经核实的发现线索没有被当成已下载数据。", ""]
    for kind in sorted(set(x["entry_kind"] for x in catalog)):
        selection = [x for x in catalog if x["entry_kind"] == kind]
        for page, offset in enumerate(range(0, len(selection), 150), 1):
            filename = f"index/{kind}_{page:02d}.md"
            text = [f"# {kind} · 第 {page} 页", "", "[返回目录](../README.md)", "", "| 来源 | 当前限制 |", "|---|---|"]
            for entry in selection[offset:offset + 150]:
                text.append(f"| [{md(entry['title'])}](../{entry['folder_id']}/README.md) | {md('；'.join(entry['reason_labels']))} |")
            write(ROOT / "partially_compatible" / filename, "\n".join(text) + "\n")
            index.append(f"- [{kind} · {page} / {(len(selection)+149)//150}]({filename})")
    index += ["", "[完整符合目录](../fully_compatible/README.md) · [长期目标与工作清单](../catalog/two_tier/WORKLIST.md) · [机器索引](../catalog/two_tier/catalog.jsonl)", ""]
    write(ROOT / "partially_compatible/README.md", "\n".join(index))
    write(ROOT / "fully_compatible/README.md", "# 完全符合当前模型标准\n\n当前目录尚无已获完整终审的来源子集。历史 1,108 条仅通过质量筛选，顶层准入仍为 `HOLD_FINAL_VALIDATION_PENDING`；不把它们改名为完全可用。这里的空目录不表示已经开展的专项外部评估无效。\n\n通过后按数据集建立文件夹，README 必须绑定具体通过的原始夜清单；同一数据集其余未通过记录仍由部分符合目录记录，不重复计算。\n\n准入维持四个实测通道、原件完整性、人工事件时间轴、有效时长/窗口、质量、完整训练集去重及实际读取验证。整夜 AHI 另需独立核验人工睡眠时长和参考口径；四通道事件模型兼容不等于完整 PSG 或 AHI 已验证。\n\n[分类标准](../catalog/two_tier/POLICY.md) · [当前顶层准入证据](../experiment_ready/training_ready_v2/admission.json) · [部分符合来源](../partially_compatible/README.md)\n")
    print(json.dumps(stats, ensure_ascii=False, indent=2))
    return stats


if __name__ == "__main__":
    build()
