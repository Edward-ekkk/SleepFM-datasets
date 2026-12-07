"""Record recovered native thermistor data separately from processed behavioral views."""
import json
from stage_two_tier_payloads import REPO,dump


def main():
    cat=REPO/'dataset/catalog/two_tier';out=cat/'round009';reviews=json.loads((cat/'source_reviews.json').read_text('utf8'))
    texts={
    'DC-f010c851ca7e':'''# MARSH — respiratory signal repository

**部分符合：29 个来源记录、233 个波形及配套原件全部下载核验；有真实热敏气流，缺模型要求的 SpO2/胸腹带及人工呼吸事件，峰值标注的时钟存在待核问题。**

[Zenodo 原件](https://zenodo.org/records/3673924) · DOI 10.5281/zenodo.3673924 · [Tampere University 论文入口](https://researchportal.tuni.fi/en/publications/fusion-enhancement-for-tracking-of-respiratory-rate-through-intri/)。Mikko Pirhonen、Antti Vehkaoja，CC-BY-4.0，无需申请。

| 项目 | 实际核查 |
|---|---|
| 采集用途 | 健康年轻成人的呼吸率研究，包含不同呼吸频率；不是整夜睡眠呼吸暂停队列 |
| 下载完整性 | 官方 MARSH.rar 142,835,384 字节，发布者 MD5 和本地 SHA256 核验；233 个数据/说明文件均已提取并逐文件记录 SHA256 |
| 原生模态 | ECG、阻抗呼吸 IP、面罩热敏 NASAL、PPG；四种信号不等于模型所需的气流、SpO2、胸带、腹带 |
| 记录单位 | 29 个四位来源 ID，全部四路数组可读且值有限；同一来源的模态和标注不增加记录数 |
| 采样说明 | 论文报告 IP 250 Hz、PPG 500 Hz；MAT 本身没有频率或时间向量，本轮没有充分证据为 ECG/NASAL 的原生率和标注时基赋值 |
| 参考时长 | 按论文 PPG 频率计算，记录名义时长 448.762–1011.148 秒；不是睡眠时长或有效事件监督时长 |
| 标签 | ECG R 峰、IP/NASAL 呼吸峰位置；IP 参考峰在论文中描述为算法识别后人工修正，不是 apnea/hypopnea 起止 |

## 标注与时钟限制

20/29 个 ECG 标记表存在超过对应 ECG 数组长度的值，按 0 或 1 起始索引检查均不能全部落在波形内。0005、2655、5757 的 IP 标记以及 0048 的 NASAL 标记有不递增项，读取器原样保留，不静默排序、去重或截断。

27 个记录的 NASAL 标记最大位置接近 IP 数组长度，8000 和 8722 则接近约四倍长度；这提示不同标注时基，但仅凭比值不能证明正确转换。所有标注到秒的换算保持 HOLD，不统一除以某个频率，也不通过改标签来凑有效监督。

29 个完整四路数值组合没有精确重复；不代表已排除同人、裁剪/时移或完整训练集重叠。当前用途为原生热敏/阻抗/PPG 信号研究；事件监督窗口、严格训练夜新增均为 0，没有运行 TimeBase 或 AHI 评估。

## 文件与读取

所有原件在 data/，Git LFS 保存内容；[逐文件清单](PAYLOADS.json)。

```python
from dataset.scripts.marsh_native_reader import read_marsh_native
r = read_marsh_native('dataset/partially_compatible/DC-f010c851ca7e/data', '0005')
thermal = r['signals']['NASAL']
# source_peak_positions 原样返回；annotation_time_seconds 为 None。
# 不拼成模型四通道，不自动对齐不同长度的通道。
```

[29 条逐条核查](../../catalog/two_tier/round009/MARSH_native_audit.json) · [读取异常保留验证](../../catalog/two_tier/round009/MARSH_reader_checks.json) · [官方获取回执](../../catalog/two_tier/round009/MARSH_download_manifest.json) · [来源身份](metadata.json)
''',
    'GH_1112971838':'''# Bistable perception — processed thermistor respiration

**部分符合：已下载并核查 20 位参与者的处理后热敏数据；不是原始连续 PSG，不能用 6,925 个行为事件片段累计独立 sample。**

[作者 GitHub](https://github.com/lisa-st19/dataset-bistable-resp) · [同一发布的 Zenodo](https://zenodo.org/records/17868201) · [论文](https://pmc.ncbi.nlm.nih.gov/articles/PMC13241498/)。Lisa Stetza、Christoph Kayser，Bielefeld University。GitHub 固定版本 c43468bed11724e97940ed0fbc83f53c9f2a9506，MIT 许可原文随文件保留。两个平台不计两个人群。

| 项目 | 实际核查 |
|---|---|
| 采集 | 清醒视觉知觉任务；面罩热敏电阻 Littelfuse GT102B1K、BioSemi ActiveTwo，任务以 TTL 同步 |
| 处理 | 原作者已滤波、降到 100 Hz、做 z-score，并提取呼吸周期/相位；不是未经处理的采集原件 |
| 人数 | 实际 MAT 为 20 个不同 SubjectID，与最终论文分析人数一致；代码旧注释写 21，不采用注释凑数；原研究招募 32 人 |
| 数组 | 456 个显示试验片段，每段 7801 点；6,925 个按键周围片段，每段 801 点，作者相对轴 -4 至 +4 秒 |
| 通道语义 | 三个变量是 RespSignal、RespCycle、RespPhase；后两者为派生值，不是额外呼吸传感器 |
| 缺失 | 不同参与者有 3 或 4 个块，每块 6 试验；没有第四块的保持缺失；周期和相位里的 NaN 不填零 |
| 标签 | 按键、行为试次和派生呼吸周期；没有人工睡眠呼吸事件、SpO2、胸带或腹带 |

按键片段和试验片段来自同一套测量，可能重叠；不能把二者相加得到独立记录数或累计监督时长。78 秒数组与论文 75 秒显示任务之间的前后边界本轮未重建，因此保留原数组，不擅自截掉 3 秒。20 位参与者的完整处理后呼吸组合没有精确重复，尚未做完整训练集波形去重。

当前可做处理后热敏形态/相位方法核查；真实设备掉线或削顶不能由这些预处理片段直接认定。新增原始连续记录、严格训练夜及临床事件监督窗口均为 0，没有运行 TimeBase。

## 文件与读取

本目录 data/ 内保存 Resp_data.mat、作者 README、MIT LICENSE 及用于核对语义的 Analysis_script.m；未执行作者脚本。原作者眼动包不是本次呼吸子集。[哈希清单](PAYLOADS.json)。

```python
from dataset.scripts.bistable_resp_reader import read_bistable_resp
people = read_bistable_resp('dataset/partially_compatible/GH_1112971838/data/Resp_data.mat')
r = people[1010]
# processed_button_epochs 是处理后视图；original_raw_signal 和 apnea_event_truth 为 None。
```

[20 人逐条统计](../../catalog/two_tier/round009/RESP_PERCEPT_native_audit.json) · [读取验证](../../catalog/two_tier/round009/RESP_PERCEPT_reader_checks.json) · [固定版本获取回执](../../catalog/two_tier/round009/RESP_PERCEPT_download_manifest.json) · [来源身份](metadata.json)
'''}
    for key,txt in texts.items():
        reviews[key]={'entry_kind':'adapted_or_downloaded_dataset','reason_labels':['29 条热敏/阻抗等原件已核；缺模型四路和临床事件，标注时基 HOLD'] if key.startswith('DC-') else ['20 人处理后热敏片段已核；行为片段不可计为独立 PSG 或临床事件监督'],'latest_review':{'date':'2026-12-06','round':'catalog/two_tier/round009','evidence':['MARSH_native_audit.json','MARSH_reader_checks.json'] if key.startswith('DC-') else ['RESP_PERCEPT_native_audit.json','RESP_PERCEPT_reader_checks.json'],'strict_training_nights_added':0,'full_training_dedup_completed':False},'readme_markdown':txt}
    dump(cat/'source_reviews.json',reviews)
    dump(out/'MARSH_rate_evidence.json',{'paper_doi':'10.1016/j.bspc.2020.101887','primary_manuscript_url':'https://trepo.tuni.fi/bitstream/handle/10024/218057/Fusion_enhancement_for_tracking_of_respiratory_rate_through_intrinsic_mode_functions_in_photoplethysmography_post_print.pdf?isAllowed=y&sequence=1','evidence_access':'Indexed primary-manuscript passages; full PDF endpoint currently access-denied. No file downloaded.','paper_reported_rates_hz':{'PPG':500,'IP':250},'ECG_and_NASAL_rate_not_certified_this_audit':True,'rate_not_stored_in_MAT':True,'no_annotation_index_rate_assumption':True})
    dump(out/'RESP_PERCEPT_semantics_evidence.json',{'paper_url':'https://pmc.ncbi.nlm.nih.gov/articles/PMC13241498/','author_script_git_blob':'5694741ea0740015d31b13c1e003753e79f82bd0','author_script_lines':[400,406],'processed_sampling_hz':100,'relative_button_time_seconds':[-4,4],'paper_final_participants':20,'actual_mat_participants':20,'old_code_comment_participants':21,'three_variables_are_not_three_sensors':True,'source_NaNs_preserved':True,'absolute_display_trial_time_origin_not_verified':True})
    summary={'status':'TWO_PREVIOUSLY_EXCLUDED_SOURCES_RECOVERED_CONTINUE','batch_completion_is_not_stop':True,'new_catalog_source_identities':0,'existing_source_original_data_recovered':1,'new_native_non_sleep_records':29,'processed_only_participants':20,'processed_views_not_independent_raw_records':True,'public_files_added':237,'new_strict_training_nights':0,'existing_1475_pool_repairs':0,'model_inference_performed':False,'full_training_dedup_completed':False,'next_round':'round010'};dump(out/'SUMMARY.json',summary)
    (out/'README.md').write_text('''# 第九批：热敏原件与处理后片段分别归档

| 来源 | 本轮取得及核查 | 主要缺项 |
|---|---|---|
| [MARSH](../../../partially_compatible/DC-f010c851ca7e/README.md) | 全部 29 条四模态原生记录，233 文件 | 缺 SpO2/双带和人工睡眠事件；20 条 ECG 峰越界、4 个呼吸峰表不递增、热敏标注时基有差异 |
| [Bistable respiration](../../../partially_compatible/GH_1112971838/README.md) | 20 人处理后热敏 MAT，456 试验视图、6925 按键视图，4 文件 | 不是原始连续波形；派生相位/行为标签不是临床事件，视图不可重复累计 sample |

两者均是原目录已有来源的实际数据恢复；不是两个新发现队列。全量数组均读通，异常、NaN、原始 ID 和不同时间语义保留。233+4 个允许发布的文件进入各自部分符合/data 目录，均有 README 和读取代码。

没有新增严格训练夜、旧 1475 池修复或 TimeBase 实验。完整训练集去重仍未完成。第八批的公开原件回读通过；本批上传后的公开回读单独记录。

[本批统计](SUMMARY.json) · [MARSH 审计](MARSH_native_audit.json) · [处理后热敏审计](RESP_PERCEPT_native_audit.json)。下一批继续 RSA 工具箱的人体原生鼻部信号、SONATA 不同设备采集及论文原始发布检查。
''',encoding='utf8')
    w=json.loads((out/'WORKLIST.json').read_text('utf8'));w['status']='CHECKPOINT_COMPLETE_CONTINUE_ROUND010'
    for t in w['tasks']:t['status']='COMPLETE'
    dump(out/'WORKLIST.json',w)
    tasks=[{'priority':1,'source':'RSA_TOOLBOX_HUMAN','action':'Download CC-BY human nasal respiration/ECG original excerpts; verify actual 15 records, 1 kHz clock and native numeric columns; keep rat data separate.','status':'QUEUED'},{'priority':2,'source':'SONATA','action':'Inspect 2.37 GB official ZIP via bounded range or author per-file release; select three respiration examples before bulk and within available disk.','status':'QUEUED'},{'priority':3,'source':'NEURAL_BREATHING','action':'Check whether deposited results contain original respiratory waveforms; do not substitute statistics/maps for raw recordings.','status':'QUEUED'}]
    dump(cat/'round010/WORKLIST.json',{'status':'RUNNING','batch_completion_is_not_stop':True,'tasks':tasks})
    w=json.loads((cat/'WORKLIST.json').read_text('utf8'));w.update({'current_round':'round010/WORKLIST.json','latest_completed_round':'round009/SUMMARY.json','latest_checkpoint':'round009/SUMMARY.json','next_batch':[{k:v for k,v in t.items() if k!='status'} for t in tasks]});dump(cat/'WORKLIST.json',w)
    print('Round009 persisted; continue round010.')


if __name__=='__main__':main()
