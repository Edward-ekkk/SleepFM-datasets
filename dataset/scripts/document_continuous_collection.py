"""Persist the live collection checkpoint without treating a batch as a stop."""
import collections,json,os
from pathlib import Path
from stage_two_tier_payloads import REPO,dump,sha

def main():
    root=REPO/'dataset';cat=root/'catalog/two_tier';out=cat/'round002'
    reviews=json.loads((cat/'source_reviews.json').read_text('utf8'))
    wow=json.loads((out/'WOW_native_audit.json').read_text('utf8'));receipt=json.loads((out/'WOW_download.json').read_text('utf8'))
    folder=root/'partially_compatible/WOW_RESPIRATION';folder.mkdir(exist_ok=True)
    src=REPO/'private_cache/two_tier_round002/WOW_RESPIRATION/DataSet_RR.zip';dest=folder/'data/DataSet_RR.zip';dest.parent.mkdir(exist_ok=True)
    if not dest.exists():os.link(src,dest)
    assert sha(dest)==receipt['sha256'];(folder/'.gitattributes').write_text('data/** filter=lfs diff=lfs merge=lfs -text\n',encoding='ascii')
    dump(folder/'PAYLOADS.json',{'source':'WOW_RESPIRATION','files_count':1,'bytes':receipt['bytes'],'files':[{'path':dest.relative_to(REPO).as_posix(),'bytes':receipt['bytes'],'sha256':receipt['sha256'],'source_url':receipt['url'],'role':'original_publisher_archive','storage':'git_lfs'}]})
    article={'dataset_id':'WOW_RESPIRATION','record_id':'MENDELEY-9h2y3z8x5r-v1','title':'WoW - Wearable Respiration Monitoring Dataset','source_url':wow['official_source'],'doi':'10.17632/9h2y3z8x5r.1','provider':'Mendeley','license':'CC-BY-4.0','status':'DOWNLOADED_ALL_CSV_AUDITED_PARTIAL_ONLY','checked_date':'2026-12-06','reason':'Thermistor and wearable respiratory sensors across posture/motion; no SpO2 or manual sleep apnea truth; irregular and repeated timestamps retained.','evidence':[{'path':'catalog/two_tier/round002/WOW_native_audit.json','meaning':'Complete official ZIP SHA256 and CRC, all 120 original CSV parsed, no pickle execution.'}]}
    additional=cat/'ADDITIONAL_SOURCES.jsonl';existing=[json.loads(l) for l in additional.read_text('utf8').splitlines() if l] if additional.exists() else []
    existing=[r for r in existing if r['dataset_id']!='WOW_RESPIRATION']+[article]
    additional.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in existing),encoding='utf8')
    text='''# WoW — Wearable Respiration Monitoring Dataset

**部分符合：原始压缩包已下载，120 个原始 CSV 全部读取核查；不具备当前四通道睡眠事件监督条件。**

[官方来源与作者](https://data.mendeley.com/datasets/9h2y3z8x5r/1) · DOI 10.17632/9h2y3z8x5r.1 · CC-BY-4.0，无需申请。

葡萄牙科英布拉大学团队采集可穿戴呼吸贴片数据。作者报告 4 名受试者；实际文件包含不同贴片、坐/站/半卧及移动条件下 30 个采集组。每组有鼻部热敏参考，10 组还含两路应变信号。不同贴片/姿势不是新增受试者，30 组也不是 30 个睡眠夜。

| 项目 | 文件核验结果 |
|---|---|
| 原始包 | DataSet_RR.zip，21,090,263 字节；作者 SHA256 与全包 ZIP CRC 通过 |
| 内容 | 120 个原始 CSV，另有作者的 PDF、图片和 pickle 分析产物；pickle 没有反序列化，不当原始信号 |
| 信号 | 热敏、应变、IMU；部分条件有 BioZ。没有发布完整 Flow/SpO2/Thor/Abdo 实测组合，尤其缺 SpO2 |
| 原始时长 | 热敏各组约 530.30–948.20 秒；这只是记录跨度，不是通过训练质控的有效监督时长 |
| 时间轴 | 48 个 CSV 有非递增时刻：30 个 IMU、11 个热敏、7 个第二应变流。采样间隔不规则，不能据行号假定固定采样率 |
| 同步边界 | 保留原始日期时刻；BioZ 使用独立的相对秒数，其与其他流的锚点尚未证实；共同文件名前缀不是同步证明 |
| 标签 | 姿势/实验条件来自目录和文件名；没有人工 apnea/hypopnea 起止，不构造呼吸阴性窗口 |
| 准入 | 事件监督时长和窗口 0；严格成人睡眠训练夜 0；未完成与完整训练集去重 |

可用于研究传感器、姿势和运动对呼吸波形的影响，以及不规则时间戳的处理。不能直接送入当前 TimeBase 或报告 AHI ACC。120 个原始 CSV 未发现字节完全相同的重复文件；这不排除时移、裁剪或同受试者重复采集。

## 文件与读取

原始包就在本数据集的 `data/DataSet_RR.zip`，使用 Git LFS 下载实际内容；[文件清单和 SHA256](PAYLOADS.json)。

```python
from dataset.scripts.wow_native_reader import read_wow_csv
record = read_wow_csv(
    'dataset/partially_compatible/WOW_RESPIRATION/data/DataSet_RR.zip',
    'DataSet_P1/_Subject1_P1/test1_sitting_therm_out.csv',
    require_monotonic=False,  # 仅诊断：保留重复时刻，不排序/补值
)
```

默认严格模式会拒绝非递增时钟，诊断模式保留原始行与异常索引。传感器数字单位未被替换成未经证实的生理单位，也没有伪造四路输入。

[逐文件和逐采集组结果](../../catalog/two_tier/round002/WOW_native_audit.json) · [读取器](../../scripts/wow_native_reader.py) · [核查脚本](../../scripts/audit_wow_originals.py) · [返回目录](../README.md)
'''
    (folder/'README.md').write_text(text,encoding='utf8')
    reviews['WOW_RESPIRATION']={'entry_kind':'adapted_or_downloaded_dataset','reason_labels':['全包 120 原始 CSV 已核；缺血氧/人工呼吸事件，保留不规则时钟和多传感器研究用途'],'latest_review':{'date':'2026-12-06','round':'catalog/two_tier/round002','evidence':['WOW_download.json','WOW_native_audit.json'],'strict_training_nights_added':0,'full_training_dedup_completed':False},'readme_markdown':text}
    dump(cat/'source_reviews.json',reviews)
    current=json.loads((out/'BOAS_expansion.json').read_text('utf8')) if (out/'BOAS_expansion.json').exists() else {'records':[],'status':'RUNNING'}
    migration=json.loads((out/'legacy_payload_regrouping.json').read_text('utf8'))
    summary={'date':'2026-12-06','status':'RUNNING_CONTINUOUS','batch_completion_is_not_stop':True,'round001_original_files_now_in_two_tier_data_folders':356,'round001_originals_public_commit':'590aeb37','earlier_public_data_files_regrouped':migration['files'],'earlier_public_sources_regrouped':len(migration['sources']),'migration_adds_records':False,'BOAS_new_overnights_verified':len(current['records']),'BOAS_remaining17_source_status':current['status'],'BOAS_target_paired_nights':19,'WOW_complete_original_csv':120,'WOW_acquisition_groups_not_sleep_nights':30,'WOW_publisher_subject_count':4,'new_strict_training_nights':0,'server_existing_data_transfer':'Both known SSH routes unavailable; do not re-download DCSM. Other public routes continue.','publication_note':'Current checkpoint; public LFS body readback and each commit are logged separately.'}
    dump(out/'SUMMARY.json',summary)
    (out/'README.md').write_text('''# 连续收集与原件归档 · 第二批检查点

批次只用于保存进度；完成本批后继续下一项。用户要求的是持续搜索、下载、分类和发布，不能因一轮检查结束而停止。

## 原件归入两类目录

上一批 356 个文件已上传到各来源的 `data/`，提交 590aeb37；包括原始波形、标签、说明和校验文件。另将历史公开发布的原始/预处理信号、窗口计划和标记按来源归入 `data/previous_publication/`；各来源 PAYLOADS.json 明确文件角色。文件路径整理不增加原始记录数，旧读取路径保留。

历史清单里缺少当前 Git 原件的条目以及跨来源共享证据没有被凭空补造，见 [迁移审计](legacy_payload_regrouping.json)。APSAA 等不可再分发原件继续仅保留来源、私有下载方式与限制；用户授权不能替代原作者的分发条件。

## 搜索、下载与核查继续进行

- BOAS 其余 17 个双气流候选的固定头部和物理标定均通过，逐夜下载及波形、人工分期时间轴检查正在继续；仍没有呼吸事件真值。实时逐夜检查点见 [BOAS_expansion.json](BOAS_expansion.json)。
- 新增 [WoW 可穿戴呼吸](../../../partially_compatible/WOW_RESPIRATION/README.md)：已取得整个原始 ZIP，并解析 120 个 CSV、30 个采集组。公开原件与读取器一并保存；时间戳问题逐项记录。
- Cardiorespiratory DB 的原呼吸实验 ZIP 正在下载核查；这是此前排除来源的部分用途恢复，不计夜间事件训练记录。
- DCSM 已有服务器原件，两个已有 SSH 路由均暂时不可达，转移保留为待重试。继续处理其他公开来源，不重新下载 153 GB。

[实时统计](SUMMARY.json) · [连续工作清单](../WORKLIST.json) · [完全符合](../../../fully_compatible/README.md) · [部分符合](../../../partially_compatible/README.md)
''',encoding='utf8')
    work=json.loads((cat/'WORKLIST.json').read_text('utf8'));work['current_round']='round002/WORKLIST.json';work['execution_status']='RUNNING_CONTINUOUS_COLLECTION';work['latest_checkpoint']='round002/SUMMARY.json';dump(cat/'WORKLIST.json',work)
    print(json.dumps(summary,ensure_ascii=False))

if __name__=='__main__':main()
