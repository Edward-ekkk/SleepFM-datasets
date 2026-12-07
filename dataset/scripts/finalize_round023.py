"""Publish clinical-radar pilot evidence; advance to independent sensor sources."""
import json
import xml.etree.ElementTree as ET
import openpyxl
from stage_two_tier_payloads import REPO, dump, sha


def main():
    cat = REPO/'dataset/catalog/two_tier'; out = cat/'round023'
    a = json.loads((out/'CLINICAL_RADAR_native_audit.json').read_text('utf8'))
    assert a['status'] == 'COMPLETE_FIXED3_PARTIAL_ONLY' and a['waveform_arrays_independently_decoded'] == 24
    manifest = json.loads((out/'CLINICAL_RADAR_download_manifest.json').read_text('utf8'))
    auxiliary = json.loads((out/'CLINICAL_RADAR_auxiliary_manifest.json').read_text('utf8'))
    for f in manifest['files']+[auxiliary]: assert sha(REPO/f['cache_path']) == f['sha256']
    w = openpyxl.load_workbook(REPO/auxiliary['cache_path'], read_only=True, data_only=False)
    units = [{'name': r[0], 'description': r[1], 'unit': r[2], 'source_row': i}
             for i,r in enumerate(w['TFM parameters'].iter_rows(min_row=2,values_only=True),2)]
    assert len(units) == 33
    assert w['Measurement info']['A3'].value == 'GDN0001'
    assert w['Measurement info']['B3'].value == 'TFM parameters not available'
    dump(out/'CLINICAL_RADAR_auxiliary_audit.json', {
        'workbook_sha256': auxiliary['sha256'], 'workbook_modified': False,
        'GDN0001_missing_parameters_explained_by_author': True,
        'missing_parameter_locator': {'sheet':'Measurement info','range':'A3:B3'},
        'parameter_unit_sheet':'TFM parameters', 'parameter_units':units,
        'demographic_rows_not_republished':True})
    paper = REPO/'private_cache/two_tier_round023/CLINICAL_RADAR/paper.xml'
    paragraphs = [' '.join(''.join(p.itertext()).split()) for p in ET.parse(paper).getroot().findall('.//p')]
    assert any('two of whom also participated in the previous study' in p for p in paragraphs)
    assert any('twice as high in the database' in p for p in paragraphs)
    dump(out/'CLINICAL_RADAR_paper_checks.json', {
        'doi':'10.1038/s41597-020-00629-5','paper_xml_sha256':sha(paper),
        'official_paper_url':'https://doi.org/10.1038/s41597-020-00629-5',
        'author_reports_two_people_shared_with_previous_phase0':True,
        'shared_person_id_mapping_resolved':False,
        'author_reports_TFM_resampling_during_Gold_code_synchronization':True,
        'released_TFM_sampling_rates_twice_device_export_rates':True,
        'original_synchronization_sequence_not_in_combined_release':True,
        'independent_synchronization_revalidation_complete':False})
    key='CLINICAL_RADAR_12186516'; base=REPO/'dataset/partially_compatible'/key
    dump(base/'ORIGINALS_LOCAL_ONLY.json', {'source':key,'files':manifest['files']+[auxiliary],
        'unique_native_records_acquired':3,'source_people_in_pilot':3,
        'github_raw_body_present':False,'parent_full_archive_MD5_verified':False,
        'reason':'Official Figshare dataset license fields null; retain research-cache originals and publish evidence/readers only.'})
    reviews=json.loads((cat/'source_reviews.json').read_text('utf8'))
    reviews[key]={'entry_kind':'adapted_or_downloaded_dataset',
        'reason_labels':['3条临床环境雷达/胸阻抗原件已核；缺TimeBase四路和睡眠事件；存在参数越界与ICG非有限值'],
        'latest_review':{'date':'2026-12-07','round':'catalog/two_tier/round023',
                        'evidence':['CLINICAL_RADAR_native_audit.json','CLINICAL_RADAR_paper_checks.json'],
                        'strict_training_nights_added':0,'full_training_dedup_completed':False},
        'readme_markdown':'''# GUARDIAN phase 1 — clinical-setting radar and reference sensors

**部分符合：已取得固定首／中／末3人的3条完整MAT，24路波形与独立数值解码逐点一致。记录为清醒实验，不是3个睡眠夜，不能直接输入TimeBase。**

[官方Figshare](https://doi.org/10.6084/m9.figshare.12186516.v2) · [论文](https://doi.org/10.1038/s41597-020-00629-5)。Sven Schellenberger等在Erlangen医院环境对30名健康成人进行静息、Valsalva、主动屏气及倾斜台实验，使用24GHz雷达和Task Force Monitor；医院环境不等于患者队列。

| 项目 | 实际核查结果 |
|---|---|
| 下载范围 | 三个ZIP目录合计135个MAT；全目录排序后选GDN0001静息、GDN0015静息、GDN0030倾斜下降。3个MAT合计132,453,502字节，均核成员CRC和SHA256；未下载其余132条，未核父ZIP全包MD5 |
| 通道 | radar_i、radar_q、ECG两路、血压、ICG、胸阻抗tfm_z0、模拟干预按钮；胸阻抗不是气流，也不是独立胸腹双带；没有SpO2 |
| 文件采样率 | 雷达／ECG／按钮2000Hz，ICG1000Hz，血压200Hz，胸阻抗100Hz；必须读取各文件fs字段 |
| 时长 | 三条雷达名义时长607.6、648.45、655.825秒，共0.53108小时；后两条不同通道名义时长最大相差0.020秒，保留各自长度 |
| 数值质量 | 24路完整解码一致；GDN0030的ICG含48个非有限值，其他23路全部有限。非有限值不填零，有限也不等于波形无伪影 |
| 参数 | GDN0001的参数为空，作者工作簿Measurement info!A3:B3明确说明；另外两条各33种参数，分别700和641个逐搏点，部分参数有NaN |
| 参数时间轴 | 最末参数分别650.825和657.422秒，超出相应雷达末端；3和2个越界点原样保留。不能按参数行号与波形相配或自动平移、截断 |
| 标注 | 干预通道是模拟按钮电压，未建立阈值/极性标注规则；主动屏气不是人工睡眠apnea/hypopnea，无临床监督窗口 |
| 去重 | 本次3条同名通道全值哈希没有精确重复；论文明确有2人与phase0重叠，但两期ID对应关系未解决。不能把30+11当作41名独立人；完整训练集去重未完成 |

作者在发布前已用同步序列估计重采样比例并校正延迟，因此发布的TFM采样率约为设备导出采样率的两倍。读取器不再重采样、不补齐末端，也不把规则生成的相对轴当作独立硬件时间戳；同步序列未随合并数据发布，无法在这里重新验证全部同步过程。作者给出雷达/ECG的mV、血压mmHg、阻抗ohm、ICG ohm/s和按钮V，物理标定未独立复核。

可用于阻抗／雷达跨设备读取、同步边界和原始缺值处理研究。缺少四个目标传感器与人工睡眠事件，严格准入0、新模型推理0。数据许可字段为空，原件留本地研究缓存；公开库提供README、定位清单、证据和读取器。

```python
from dataset.scripts.clinical_radar_native_reader import read_clinical_radar
r = read_clinical_radar('GDN0030_5_TiltDown.mat')
z0 = r['channels']['tfm_z0']  # values、sampling_hz、relative_seconds
# parameters和parameter_relative_seconds使用独立逐搏轴，不能直接拼到波形矩阵。
```

[原件位置](ORIGINALS_LOCAL_ONLY.json) · [逐记录审计](../../catalog/two_tier/round023/CLINICAL_RADAR_native_audit.json) · [三包目录](../../catalog/two_tier/round023/CLINICAL_RADAR_archive_inventory.json) · [跨期重叠与同步依据](../../catalog/two_tier/round023/CLINICAL_RADAR_paper_checks.json) · [辅助表核对](../../catalog/two_tier/round023/CLINICAL_RADAR_auxiliary_audit.json) · [读取器](../../scripts/clinical_radar_native_reader.py) · [来源身份](metadata.json)
'''}
    phase0=reviews['FIGSHARE_RADAR_9691544']['readme_markdown']
    if '明确有2人与本期重叠' not in phase0:
        phase0+='\n跨期去重补充：后续[phase1研究](../CLINICAL_RADAR_12186516/README.md)论文明确有2人与本期重叠，ID映射尚未解决；两期来源和记录可分别保留，但不能按11+30统计独立受试者。见[论文核对证据](../../catalog/two_tier/round023/CLINICAL_RADAR_paper_checks.json)。\n'
    reviews['FIGSHARE_RADAR_9691544']['readme_markdown']=phase0
    dump(cat/'source_reviews.json',reviews)
    summary={'date':'2026-12-07','status':'CHECKPOINT_COMPLETE_CONTINUE_COLLECTION','batch_completion_is_not_stop':True,
             'previously_metadata_only_sources_with_new_native_acquisition':1,'new_source_cards':0,
             'native_records_acquired':3,'participants_in_pilot':3,'waveform_arrays_audited':24,
             'radar_nominal_hours':a['radar_nominal_hours'],'raw_rehosted_files':0,
             'known_cross_phase_person_overlap':2,'cross_phase_ID_mapping_resolved':False,
             'archival_restorations':0,'existing_1475_repairs':0,'strict_training_nights_added':0,
             'clinical_supervision_windows_added':0,'new_TimeBase_evaluations':0,
             'next_round':'round024/WORKLIST.json'}
    dump(out/'SUMMARY.json',summary)
    (out/'README.md').write_text('''# 第23轮：临床环境雷达与真实时间轴边界

3人3条完整MAT、24路波形独立解码一致；发现48个ICG非有限点、2条通道末端不等长、5个越界逐搏参数点，全部保留原值。作者说明发布前已重采样，文件Fs优先于设备采样率。论文还确认两期GUARDIAN有2名重叠参与者，尚无ID映射。

本轮是新取得部分模态原件，严格准入、旧池修复和模型推理均为0；来源许可未明确再分发，公开README及审计/读取代码，原件保留研究缓存。随后继续实际压力/气流及多设备来源。

[临床雷达说明](../../../partially_compatible/CLINICAL_RADAR_12186516/README.md) · [分类统计](SUMMARY.json) · [下一队列](../round024/WORKLIST.json)
''',encoding='utf8')
    w=json.loads((out/'WORKLIST.json').read_text('utf8'));w['status']='CHECKPOINT_COMPLETE_ADVANCE'
    w['tasks'][0]['status']='COMPLETE_FIXED3_NATIVE_AUDIT_PARTIAL_ONLY';w['tasks'][-1]['status']='CONTINUED_ROUND024';dump(out/'WORKLIST.json',w)
    tasks=[{'priority':1,'source':'AERATION_2024','status':'PRIMARY_INVENTORY_AND_LICENSE_FETCHED',
            'action':'Check published hash inventory; fixed numeric first/middle/last trial pilot, raw pressure/flow plus processed separate clocks; count modality versions once.'},
           {'priority':2,'source':'PHYSIONET_PEEP_RESPIRATORY','status':'QUEUED_EXISTING_EXCLUSION_REVIEW',
            'action':'Restore previously excluded awake PEEP source; reuse existing verified record, fixed pilot before expansion; no apnea truth inferred from protocol.'},
           {'priority':3,'source':'GH_1112971838','status':'EXISTING_ZENODO_GITHUB_COHORT_NO_REDOWNLOAD',
            'action':'New paper search returns already held bistable thermistor data; same DOI and GitHub release, no additional participant count.'}]
    dump(cat/'round024/WORKLIST.json',{'status':'RUNNING','batch_completion_is_not_stop':True,'tasks':tasks})
    root=json.loads((cat/'WORKLIST.json').read_text('utf8'));root.update(latest_completed_round='round023/SUMMARY.json',latest_checkpoint='round023/SUMMARY.json',current_round='round024/WORKLIST.json',next_batch=tasks);dump(cat/'WORKLIST.json',root)
    print(json.dumps(summary))


if __name__ == '__main__':main()
