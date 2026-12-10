"""Keep public entry pages consistent with the latest verified collection checkpoint."""
import json,re
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

def main():
    summary=json.loads((ROOT/'catalog/two_tier/SUMMARY.json').read_text('utf8'))
    work=json.loads((ROOT/'catalog/two_tier/WORKLIST.json').read_text('utf8'))
    latest='catalog/two_tier/'+summary['latest_acquisition_round'].replace('SUMMARY.json','README.md')
    count=summary['entry_kind_counts']['adapted_or_downloaded_dataset']
    audit_path=ROOT/'catalog/two_tier/usability_audit_20261207/SUMMARY.json'
    audit=json.loads(audit_path.read_text('utf8')) if audit_path.exists() else None
    usability_intro=''
    if audit:
        usability_intro=f'''**{audit['date']} 用途排查记录了 {audit['current_model_adapter_and_actual_inference_sources']} 个已完成当前四通道模型推理的来源，其中 {audit['adult_event_evaluation_sources']} 个完成过成人呼吸事件对照。** 各来源的可评子集和条件见[逐源可用性清单](dataset/catalog/two_tier/usability_audit_20261207/README.md)。

该次排查覆盖 {audit['material_source_union_audited']} 个材料来源，包括当时已登记的原件、适配材料及一个公开的呼吸相位派生来源。

'''
    text=f'''# SleepFM 数据来源与模型适配目录

按你要求分为两个目录，每个数据集/来源均有独立 README：

- [完全符合当前模型标准](dataset/fully_compatible/README.md)：仅收录完成全部逐记录终审的子集。
- [部分符合及待核来源](dataset/partially_compatible/README.md)：保存有部分用途、缺通道/标签/质量条件的原件，以及历史排除来源的说明。

{usability_intro}当前 {count} 个来源标记为已有原件或适配材料，优先展示在部分符合首页。其余来源卡片包括候选、镜像、受限来源、派生附件和非数据命中，卡片数不是数据集数或原始夜数。

全库 {summary.get('public_lfs_payload_manifest_sources', '待统计')} 个来源目录有公开 LFS 原件或原始附件清单，共 {summary.get('public_lfs_payload_manifest_file_entries', '待统计')} 个文件条目、{summary.get('public_lfs_payload_manifest_distinct_sha256', '待统计')} 个不同文件哈希。文件数包含信号、标签和表格附件。文件身份见[核对清单](dataset/catalog/two_tier/PAYLOAD_IDENTITY_AUDIT.json)。

原件按来源放在 `dataset/partially_compatible/<来源>/data/`，各源 `PAYLOADS.json` 列出文件角色、来源与 SHA256。Git LFS 保存大文件实际内容；下载时需取得 LFS 文件体，指针不是波形。已将历史公开的 5,338 个数据及配套文件归入 14 个来源目录，这是归档恢复，不是新增 5,338 夜。

2026-12-10 的 Sentec、RespDB 和嗅觉面罩气流原件由作者仓库提供。来源目录的 `ORIGINALS_SOURCE_DOWNLOAD.json` 列出文件地址和 SHA-256。在本仓库根目录运行下列命令即可把原件保存到对应的 `data/`，并按校验值验证内容。将参数换成另一份来源清单所在的目录即可下载该来源。[读取与下载脚本](dataset/scripts/fetch_source_originals.py)

```shell
python dataset/scripts/fetch_source_originals.py dataset/partially_compatible/DC-2cab17f231dd
```

**当前没有最终晋升到完全符合目录的记录；历史 1,108 条仍为质量候选，完整训练集去重等终审未结束。** 已完成的限定条件模型实验保留，部分信号读取不等于 TimeBase 或 AHI 评估通过。

[最新核查检查点](dataset/{latest}) · [持续工作清单](dataset/catalog/two_tier/WORKLIST.md) · [机器队列](dataset/catalog/two_tier/WORKLIST.json) · [分类标准](dataset/catalog/two_tier/POLICY.md) · [旧实验读取包](dataset/experiment_ready/README.md)

执行规则是搜索、原件核查、下载、分类、更新 README 和发布后继续下一项，不因完成一轮而停下。新增来源、既有原件恢复、已有数据修复和严格训练准入分开统计。原件再分发遵循作者许可；受限原件保留取得方式与具体缺项。
'''
    (ROOT.parent/'README.md').write_text(text,encoding='utf8')
    p=ROOT/'README.md';old=p.read_text('utf8')
    old=re.sub(r'<!-- partial-round001-current -->.*?<!-- /partial-round001-current -->\s*','',old,flags=re.S)
    old=re.sub(r'<!-- two-tier-current -->.*?<!-- /two-tier-current -->\s*','',old,flags=re.S)
    old=re.sub(r'<!-- continuous-collection-current -->.*?<!-- /continuous-collection-current -->\s*','',old,flags=re.S)
    old=old.replace('# 数据目录：当前训练质量清单','# 历史训练质量清单与审计记录',1)
    old=old.replace('原1,475条逐条复筛后，当前 **1,108条通过，367条未入选**；','历史上对1,475条逐条复筛得到 **1,108条质量候选，367条未入选**；',1)
    old=old.replace('目标2,000条，仍缺892条。','这个差额是当时的质量筛选口径，当前最终准入数量及距2,000条的差额须待完整终审确定。',1)
    intro=f'''<!-- continuous-collection-current -->
# 当前入口：完全符合与部分符合

[完全符合](fully_compatible/README.md) · [部分符合及历史排除来源](partially_compatible/README.md) · [连续工作清单](catalog/two_tier/WORKLIST.md)

目前 {count} 个来源已有原件或适配材料，每源单独 README；允许公开的原件放在来源目录的 `data/`，大文件使用 Git LFS。[最新完成的核查批次]({latest})；队列继续下一批。

{usability_intro.replace('](dataset/', '](')}

**完全符合类尚无最终准入，历史 1,108 条仍为质量候选。** 下方旧阶段结果保留作审计，不能当成本次训练或 AHI 验证已经通过。文件归档、短实验片段和多传感器版本不累计为新增独立睡眠夜。
<!-- /continuous-collection-current -->

'''
    p.write_text(intro+old,encoding='utf8')
    p=ROOT/'catalog/two_tier/WORKLIST.md';old=p.read_text('utf8');a=old.index('## 当前执行顺序') if '## 当前执行顺序' in old else old.index('## 下一批执行顺序');b=old.index('## 运行与发布状态')
    nextlines='\n'.join(str(i+1)+'. **'+r['source']+'**：'+r['action'] for i,r in enumerate(work['next_batch']))
    old=old[:a]+'## 当前执行顺序\n\n最新已核批次：['+latest.split('/')[-2]+']('+latest.removeprefix('catalog/two_tier/')+')。每个批次是检查点，不是停工点。\n\n'+nextlines+'\n\n'+old[b:]
    if work.get('application_goal_status_observed') == 'none':
        old = old[:old.index('## 运行与发布状态')] + '''## 运行与发布状态

2026-12-07 实查应用目标为空（get_goal 返回 null）。当前依照用户授权在本会话持续执行已接受的计划，持久化队列继续推进；没有创建新的应用长期目标或后台服务。

下载最多同时 2 项；每来源先按固定首/中/末抽样至多 3 条，再决定扩展。单来源失败合理重试一次后换源；预算包括原件、展开空间和 LFS 缓存，保留至少 1 GB 空闲。默认不新增模型推理。

新增采集、归档恢复、旧数据修复、严格准入和模型实验分别记录。每轮检查点发布后继续下一项；实际发布和匿名文件体回读见各轮回执，旧回执不代替新文件的验证。
'''
    elif work.get('application_goal_status_observed') == 'active':
        old = old[:old.index('## 运行与发布状态')] + f"""## 运行与发布状态

{work['updated_date']} 已确认长期目标处于 active 状态。本页列出的任务与机器清单同步。每轮在 GitHub 保存可核查的记录，训练准入以逐夜终审结果为准。
"""
    p.write_text(old,encoding='utf8')
    print(f'Front pages refreshed: {count} held/adapted sources, {latest}.')

if __name__=='__main__':main()
