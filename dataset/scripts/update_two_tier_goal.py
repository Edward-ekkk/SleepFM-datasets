"""Persist the user-requested goal revision without changing admission or app state."""
from pathlib import Path
import json
from build_dataset_library import ROOT, CAT, read, rows, write, dump, sha

EVENT = ROOT / "catalog/event2000"
KEY = "broad_collection_two_tiers_v1"
OBJECTIVE = (
    "持续搜集与睡眠呼吸及真实采集条件研究有关的数据来源，不限于 GitHub，覆盖论文附件、机构仓库和公开数据平台。"
    "保留此前因通道、标签、时长、质量、人群、时间对齐或访问条件不满足而排除的来源；分为完全符合当前 TimeBase 模型标准和部分符合两个目录。"
    "每个数据集/候选来源单独提供 README，记录来源、采集条件、通道、标签、时钟、原始记录数、有效时长和监督窗口、去重、读取方式、许可、现有用途与缺项。"
    "可合法公开取得且有明确研究用途的部分模态数据也允许抽样、下载和适配，不再只因未达到完整训练门槛而从目录丢弃。"
    "访问受限或资质未满足的来源保留元数据与原因，不绕过条件或再分发受限原件。"
    "完全符合类须逐记录完成四个实测通道、人工事件时间轴、完整性、质量/时长、实际模型读取及完整训练集去重的核验；既有训练门槛不降低。"
    "来源不等于原始夜，镜像、评分者、传感器版本和窗口不重复计样本；保留每一原始夜的状态。"
    "继续服务于冻结 TimeBase 在不同设备、气流传感器及真实缺损条件下的验证，按条件、来源和可评范围报告结果。"
    "2,000 条无需新申请即可下载的独立成人事件监督原始记录仍为次要严格目标，部分符合和仅线索不计入；新增采集、既有修复、归档恢复与严格准入分开统计。"
)

POLICY_MD = """# 两类收集标准

本规则自 2026-12-06 起用于资料归档和后续搜索。收集范围扩大，完整训练准入标准不变。

| 目录 | 放什么 | 可否直接训练 |
|---|---|---|
| `fully_compatible` | 有逐夜通过清单、原件/通道/人工事件/时钟/质量/读取/完整去重证据的来源子集 | 只按清单和已核实验域使用 |
| `partially_compatible` | 已适配但待终审、缺模态/标签/时长、特殊人群、仅推理、访问受限及待核来源 | 逐条说明用途，不能默认直接训练 |

部分符合目录还保留历史非数据命中作为审计；这类条目不是数据集，不计源数或样本数。已确认重复发布保留别名关系，不重复复制波形或计数。元数据身份合并不替代波形/受试者去重。

## 完整符合的逐记录门槛

- 有真实气流、SpO2、胸带、腹带四路；固定输入为 32 Hz、80 秒上下文、中央 10 秒目标。鼻压/热敏是气流选择，不是改变四通道数量。
- 原始文件完整且来源、版本与使用条件明确；人工呼吸事件起止与波形时钟经过核查，未知标签保持未知。
- 维持现行至少 4 小时不重复有效监督、1,440 个监督窗、有效四通道窗口覆盖 ≥80%、有效输入中标签已知比例 ≥80% 的训练条件。
- 通过当前修复后的去重流程，覆盖实际完整训练集、MESA/MrOS 和既有公共参考；逐夜核验实际读取及最终准入文件，不能用历史部分对照代替终审。
- 不自动混合人群、治疗、传感器或标签定义，不修改冻结模型和既有划分。

覆盖不足的数据可以保留作限定条件的冻结模型评估；这与完整训练准入分开。整夜 AHI 另需睡眠时长、事件定义、事件合并及覆盖核验，不因事件窗口可读而自动通过。

## 部分符合如何继续收集

先登记官方来源、版本、访问条件和文件清单，再确认具体用途。缺四通道但可用于血氧/单模态/睡眠分期等明确研究的来源，允许在部分符合类做小批抽样和适配；人工或合成、真实或衍生、成人或儿童分别标明。仅凭标题不能认定可用。

抽样每次最多 3 个原始记录；批量下载之前确认样本可读、大小和许可、未重复下载及用途。没有适用用途、只有代码/图表或已证明重复的发布保留说明，不反复下载。需要申请、培训或不允许再分发的来源只保留可公开元数据，不伪造下载状态。

后续每个数据集必须附 README：是什么/来自哪里、如何采集、原生通道和采样率、标签和时间轴、下载及许可、逐夜统计、去重范围、现有读取方式、已做实验、缺项和下一步。

## 计数

原始夜按规范 ID 计一次。源卡片、论文、仓库、版本、评分者、窗口和受试者数量分别记录。完整目录晋升必须绑定逐夜清单；同来源剩余记录保留在部分符合目录，但不再额外计一次来源或夜。

本次只整理目录与目标，不产生新增原始夜、修复成功或新严格准入。历史 1,108 条质量候选和 367 条质量未入选记录继续保留；当前全量最终数量未知，不能写成已经完成 1,108 条最终可用记录。
"""


def prepend(path, text):
    previous = path.read_text(encoding="utf8")
    marker = "<!-- two-tier-current -->"
    if marker in previous:
        previous = previous.split("<!-- /two-tier-current -->", 1)[1].lstrip()
    write(path, marker + "\n" + text + "\n<!-- /two-tier-current -->\n\n" + previous)


def main():
    summary = read(CAT / "SUMMARY.json")
    mapping = read(CAT / "worklist_mapping.json")
    previous = read(EVENT / "GOAL_DETAILS.json")
    archive = CAT / "history"
    for filename in ["GOAL_DETAILS.json", "operational_status.json", "state.json", "training_v2_workplan.json", "SEARCH_POLICY.json"]:
        target = archive / filename
        if not target.exists():
            write(target, (EVENT / filename).read_text(encoding="utf8"))
    write(CAT / "OBJECTIVE.txt", OBJECTIVE + "\n")
    write(CAT / "POLICY.md", POLICY_MD)
    tasks = [
        {"id": "retain_all_prior_sources", "status": "COMPLETE", "action": "保留全部旧 worklist 与发现索引，包括已排除、受限、别名和非数据命中。", "evidence": "catalog.jsonl"},
        {"id": "per_source_readmes", "status": "COMPLETE", "action": "每个归档来源独立 README、元数据和原检查依据；15 个已持有数据/适配来源优先展示。", "evidence": "SUMMARY.json"},
        {"id": "verify_publish", "status": "PENDING", "action": "核对每条来源映射、README 链接、完整/部分计数、准入未被改变，再发布 GitHub。"},
        {"id": "recover_useful_partial_datasets", "status": "QUEUED", "action": "按已持有原件和明确实验用途优先，补核缺通道/标签、时钟不充分和信号质量不足的数据；每轮最多 10 个来源、每来源先 3 个样本。缺项保留，不为目录分类反复做全量 QC。"},
        {"id": "broader_source_search", "status": "QUEUED", "action": "检索论文附件、医院/大学仓库、PhysioNet、Zenodo、Figshare、Mendeley、ScienceDB、OSF、Dataverse、OpenNeuro 及 GitHub；先登记再按用途分流，双气流、实测掉线/削顶优先。"},
        {"id": "close_full_admission_audit", "status": "QUEUED", "action": "完成历史质量候选的修复后完整去重与剩余质量审查；只有最终准入和逐夜证据齐全才晋升 fully_compatible。"},
        {"id": "acquisition_condition_evaluation", "status": "QUEUED", "action": "复用已冻结 TimeBase，按设备/传感器/真实缺损/人群分别报告；窗口和整夜 AHI 使用各自已核参考，不把目录归档当作实验完成。"},
    ]
    work = {"schema": KEY, "updated_date": "2026-12-06", "objective": OBJECTIVE, "tasks": tasks, "source_worklist": "../event2000/worklist.jsonl", "all_source_cards": "catalog.jsonl", "source_mapping": "worklist_mapping.json", "policy": "POLICY.md", "application_goal_state_at_edit": "paused", "application_goal_objective_edited": False, "engine_note": "Available goal tool cannot edit objective text or resume. This repository worklist is updated; no app runtime edit or autonomous restart was performed.", "secondary_target_original_nights": 2000, "current_final_count": None, "partial_records_count_towards_strict_target": False}
    dump(CAT / "WORKLIST.json", work)
    write(CAT / "WORKLIST.md", "# 当前长期目标：广泛收集，分成两类\n\n" + OBJECTIVE + "\n\n[完全符合](../../fully_compatible/README.md) · [部分符合](../../partially_compatible/README.md) · [分类标准](POLICY.md) · [机器工作清单](WORKLIST.json)\n\n## 执行顺序\n\n" + "\n".join(f"{i}. {t['action']}（{t['status']}）" for i, t in enumerate(tasks, 1)) + "\n\n本次修改仓库内持久化目标和队列；应用长期目标仍是暂停状态，现有工具不能修改该目标卡片正文。没有启动无人值守下载。\n")
    previous.pop("updated_UTC", None)
    previous.update(primary_goal_id=KEY, objective=OBJECTIVE, updated_date="2026-12-06", completion_status="GOAL_DEFINITION_UPDATED", target="Broad relevant source collection with full and partial model compatibility, per-source README and record-level evidence", count_unit="Separate source-card, original-record, quality-candidate and final-admission counts", active_milestone={"id": KEY, "worklist": "../two_tier/WORKLIST.json", "policy": "../two_tier/POLICY.md"}, workplan="../two_tier/WORKLIST.json", goal_engine_status="paused", runtime_note=work["engine_note"], source_retention="Retain prior exclusions and incomplete sources in partially_compatible; metadata-only retention where access is not satisfied", current_admission_status="HOLD_FINAL_VALIDATION_PENDING")
    previous["superseded_timeboxed_milestone"] = previous.get("reporting_milestone")
    previous["reporting_milestone"] = "Prior December 5 shift and December 6 presentation retained as historical evidence; no expired shift is a current search constraint."
    previous["completion_requirements"] = ["Every discovered relevant source retained with README and explicit full/partial status", "All known exclusions recoverable with reasons; non-dataset hits explicitly separated", "Only completed per-record admission evidence populates fully_compatible", "Report new acquisitions, repairs, retained exclusions and final admissions separately", "Publish traceable catalog, readers and permitted materials to GitHub"]
    dump(EVENT / "GOAL_DETAILS.json", previous)
    new_head = "# 当前目标：广泛收集与两类归档\n\n" + OBJECTIVE + "\n\n[新的持久化工作清单](../two_tier/WORKLIST.md) · [分类标准](../two_tier/POLICY.md) · [完整类](../../fully_compatible/README.md) · [部分符合类](../../partially_compatible/README.md)\n\n以下旧轮次只作历史证据；过去的来源排除不再表示从资料目录删除。\n"
    for filename in ["GOAL_DETAILS.md", "README.md"]:
        prepend(EVENT / filename, new_head)
    for filename in ["state.json", "operational_status.json", "training_v2_workplan.json"]:
        data = read(EVENT / filename)
        data.update(primary_goal_id=KEY, goal=OBJECTIVE, status="GOAL_DEFINITION_UPDATED_ENGINE_PAUSED", next_queue="../two_tier/WORKLIST.json", active_worklist="../two_tier/WORKLIST.json", collection_policy="../two_tier/POLICY.md", catalog_summary="../two_tier/SUMMARY.json", candidate_storage="partially_compatible source cards; existing raw/derived/experiment_ready artifacts remain in place", current_action="Review and publish the two-tier source catalogue; subsequent tasks follow the new worklist", goal_engine_status="paused")
        dump(EVENT / filename, data)
    policy = read(EVENT / "SEARCH_POLICY.json")
    policy["catalog_policy_override"] = {"id": KEY, "policy": "../two_tier/POLICY.md", "all_prior_exclusions_retained": True, "partial_signal_or_label_sources_may_be_sampled_for_explicit_use": True, "existing_source_gate_scope": "Strict full-model acquisition only; not a gate for metadata retention or specifically justified partial-modality collection", "terms_still_required": True}
    policy["stop_conditions_scope"] = "Stop strict full-model acquisition; retain source card. Separate partial-use sampling follows catalog_policy_override. Restricted, unrelated, pure-code and duplicate artifacts are not blindly downloaded."
    policy["user_directive"] = OBJECTIVE
    dump(EVENT / "SEARCH_POLICY.json", policy)
    prepend(EVENT / "SEARCH_POLICY.md", "# 当前归档与搜索规则\n\n以[两类收集标准](../two_tier/POLICY.md)和[新 worklist](../two_tier/WORKLIST.md)为准。以下 source-first 门禁继续用于完整模型批量采集，不再阻止部分模态数据归档及有明确用途的抽样。旧排除项全部保留，下载仍遵守访问条件。")
    source_work = rows(EVENT / "worklist.jsonl")
    for row in source_work:
        row["collection_route"] = {"policy": KEY, "retained": True, "tier": "partially_compatible", "readme": mapping[row["work_id"]], "prior_status_retained_as_evidence": True, "does_not_grant_training_admission": True, "next_action": "Review specific partial-use value under catalog/two_tier/POLICY.md; keep previous access, duplicate and evidence limitations."}
    write(EVENT / "worklist.jsonl", "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in source_work))
    summary["source_hashes"]["catalog/event2000/worklist.jsonl"] = sha(EVENT / "worklist.jsonl")
    dump(CAT / "SUMMARY.json", summary)
    title = "# SleepFM 数据来源与模型适配目录\n\n当前按两类阅读，每个来源都有独立 README：\n\n- [完全符合当前模型标准](dataset/fully_compatible/README.md)：只放已完成逐夜完整核验的来源子集。\n- [部分符合及待核来源](dataset/partially_compatible/README.md)：包括已适配待终审、缺通道/标签、质量不足、特殊人群和之前排除的来源。\n\n现有 15 个已持有数据/适配来源在部分符合目录首页展示。全量来源卡片还包含论文、镜像、待核线索和非数据命中，不能把卡片数当数据集数或原始夜数。\n\n**历史 1,108 条是质量候选，完整去重终审尚未结束；完全符合目录目前没有正式晋升条目。** 已完成的限定条件模型实验继续保留。\n\n[长期目标和工作清单](dataset/catalog/two_tier/WORKLIST.md) · [分类标准](dataset/catalog/two_tier/POLICY.md) · [目录统计](dataset/catalog/two_tier/SUMMARY.json) · [历史读取包](dataset/experiment_ready/README.md) · [数据署名与许可](dataset/ATTRIBUTION.md)\n\n本次重整不复制原始波形、不修改模型权重和训练划分、不增加样本数。数据下载和再分发按各来源条件执行，受限来源只公开说明与允许公开的材料。\n"
    if not (archive / "repository_README_before.md").exists():
        write(archive / "repository_README_before.md", (ROOT.parent / "README.md").read_text(encoding="utf8"))
    write(ROOT.parent / "README.md", title)
    prepend(ROOT / "README.md", "# 当前入口：完整符合与部分符合\n\n[完全符合](fully_compatible/README.md) · [部分符合及历史排除来源](partially_compatible/README.md) · [长期目标](catalog/two_tier/WORKLIST.md)\n\n每个来源已有独立 README。完整类尚无终审通过条目；历史 1,108 条仍是质量候选。以下旧记录保留作审计，不代表本次重新准入。")
    prepend(ROOT / "experiment_ready/README.md", "# 历史实验包与当前分类\n\n当前按[完全符合](../fully_compatible/README.md)和[部分符合](../partially_compatible/README.md)阅读。此目录保留已有读取器、逐夜清单和实验材料，未因归档而改变准入。历史质量候选的最终审查仍为 HOLD；具体已经验证的专项评估继续有效。")
    for source, path in [(x["source_id"], x["readme"]) for x in rows(CAT / "catalog.jsonl") if x["entry_kind"] == "adapted_or_downloaded_dataset"]:
        old = ROOT / "experiment_ready/datasets" / source / "README.md"
        if old.exists():
            prepend(old, f"# 当前归档状态：部分符合\n\n[新的来源 README](../../../{path})。本来源尚未获得全量完整训练终审，下面的质量准入与技术准入数字均为历史范围；专项外部评估按各自证据保留。")
    print(json.dumps({"goal": KEY, "source_worklist_entries": len(source_work), "application_goal_edited": False, "application_goal_state": "paused"}, ensure_ascii=False))


if __name__ == "__main__":
    main()
