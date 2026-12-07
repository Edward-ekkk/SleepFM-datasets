"""Document verified small references and newly checked access limitations."""
import json
from stage_two_tier_payloads import REPO,dump


def main():
    cat=REPO/'dataset/catalog/two_tier';out=cat/'round017';reviews=json.loads((cat/'source_reviews.json').read_text('utf8'))
    a=json.loads((out/'SAR20_native_audit.json').read_text('utf8'));m=json.loads((out/'SAR20_download_manifest.json').read_text('utf8'))
    assert a['original_belt_recordings']==42 and a['subject_ids_in_acquired_belt_subset']==14
    base=REPO/'dataset/partially_compatible/SAR20';base.mkdir(exist_ok=True)
    dump(base/'ORIGINALS_LOCAL_ONLY.json',{'source':'SAR20','files':m['files'],'belt_recordings':42,'participants_with_belt':14,
         'depth_recordings_acquired':0,'github_raw_body_present':False,'reason':'Author permits scientific noncommercial use; explicit original-data redistribution permission not established.'})
    entries=[
      ('SAR20','SAR20 depth-camera study: measured respiration-belt references','https://ubi29.informatik.uni-siegen.de/usi/data_sar20.html','adapted_or_downloaded_dataset','SCIENTIFIC_NONCOMMERCIAL_USE_REHOST_HOLD',
       '14人42段实测呼吸带已核；1段实测10Hz其余20Hz；深度视频未下载，再分发许可待明确','SAR20_native_audit.json',
'''# SAR20 — measured respiratory-belt references

**部分符合：14人、42段原始呼吸带CSV已完整取得并逐段核查；没有下载对应深度视频，不能称为42组双模态验证完成。**

[作者大学页面](https://ubi29.informatik.uni-siegen.de/usi/data_sar20.html) · [论文](https://doi.org/10.3390/s20143884)。Jochen Kempfle、Kristof Van Laerhoven 使用 Kinect v2 与 Vernier GDX-RB 胸部力传感呼吸带进行对比。论文整体有24名参与者，其中14人参与呼吸带比较；本次实际取得的是这14人的42段参考信号。

作者整包6.63GB。本次先核固定首、中、尾3段，再按HTTP范围取得全部小型参考CSV，保留完整成员CRC、SHA256及下载前后相同ETag；没有验证整个父ZIP的哈希。原始深度记录149个只是包目录中看到的数量，下载数为0。

| 项目 | 实际核查 |
|---|---|
| 原始字段 | 时间秒、胸带力N、稀疏设备呼吸率bpm；设备呼吸率空白保持空白，不补成连续标签 |
| 时长 | 42段约103.95–198.95秒；文件名3m是相机距离3米，不能当成记录时长3分钟 |
| 时间步长 | 41段50ms，19_stand_3m_fast_rb为100ms即10Hz，与论文统一20Hz说明有差异，按实存时间读取 |
| 导出结构 | 两个CSV另含全空的第二组列；另一CSV唯一有效组名为Datensatz 2。读取器依据非空组与单位核对，不固定取第一组 |
| 质量与去重 | 所有力值有限、时钟严格递增；42段完整时间+力值无精确重复；未完成跨库裁剪/人员/训练集去重 |
| 标签 | 任务条件和设备呼吸率不是人工睡眠事件，不能生成apnea/hypopnea监督；深度与呼吸带对齐也尚未实测 |

当前缺完整气流/SpO2/独立胸腹四路和临床事件。可用于不同呼吸频率条件下的实测胸带研究；新增严格训练夜、临床事件窗口和模型实验均为0。

作者许可科学、非商业使用并要求引用，但未明确原始数据再分发条件；原CSV留在研究缓存，本目录提供证据和读取器。

```python
from dataset.scripts.sar20_belt_reader import read_sar20_belt
r = read_sar20_belt('19_stand_3m_fast_rb.csv')
# 时间戳按源文件保留；设备呼吸率不是人工呼吸事件。
```

[本地原件清单](ORIGINALS_LOCAL_ONLY.json) · [逐段审计](../../catalog/two_tier/round017/SAR20_native_audit.json) · [读取器](../../scripts/sar20_belt_reader.py) · [来源身份](metadata.json)
'''),
      ('CAPACIFLECTOR_THESIS_2024','Planar capaciflector thesis dataset, Southampton 2024','https://eprints.soton.ac.uk/496563/','reviewed_source','CC-BY-4.0_FILE_ACCESS_HOLD',
       '机构页面有CC BY附件，但实际文件入口两次均401；保留来源，原件新增0','CAPACIFLECTOR_access_check.json',
'''# Planar capaciflector — Southampton thesis dataset (2024)

**部分符合、原件尚未取得。** [机构仓库](https://eprints.soton.ac.uk/496563/) · [DOI](https://doi.org/10.5258/SOTON/D3325)。作者 Boyuan Zhao，配套学位论文为 *Exploration of planar capaciflector for wearable respiration monitoring*。

公开页面列出说明文件、三个章节附件ZIP及硬件代码，并标注CC-BY-4.0。实际说明文件的机构标准入口与短路径均返回HTTP401；本轮到此停止相同访问重试，未绕过身份条件。不能因为页面列出文件就称已经下载。

论文附录可能同时包含仿真、硬件和人体信号；当前尚未验证具体原始记录、通道、时钟、标签和质量，也没有生成读取适配器或完成训练集去重。它与2022年临床capaciflector论文不能仅按设备名称合并为同一数据。

新增原始记录、严格训练夜及模型实验均为0。只有出现新的有效公开下载入口或访问条件变化时再处理。

[实际访问证据](../../catalog/two_tier/round017/CAPACIFLECTOR_access_check.json) · [页面取证](../../catalog/two_tier/round017/CAPACIFLECTOR_primary.json) · [来源身份](metadata.json)
'''),
      ('CAPACIFLECTOR_CLINICAL_2022','Capaciflector respiratory monitoring at rest and exercise, clinical study','https://doi.org/10.1007/s10877-021-00798-7','reviewed_source','RAW_NOT_PUBLICLY_RELEASED',
       '论文明确原始信号和代码不公开；图表处理数据不能代替原始呼吸记录','PRIMARY_SOURCE_HOLDS.json',
'''# Capaciflector clinical validation — rest and exercise

**部分符合、原始信号未公开。** [原始论文](https://doi.org/10.1007/s10877-021-00798-7) · [公开全文](https://pmc.ncbi.nlm.nih.gov/articles/PMC8763619/)，Nick Hayward 等。

研究使用胸部capaciflector，并与呼吸带或肺功能测试设备比较。论文数据声明明确指出原始信号与代码因机构知识产权不提供，图表对应处理数据不等于原始连续记录。

该研究提及传感器故障、运动伪迹和排除规则，适合追踪采集条件，但本轮没有可验证的公开原件。保留来源及限制，不把论文人数、图表点数或其他同类传感器项目计为下载记录。四路、临床事件、实际时钟、质量与训练集去重均未完成；严格新增和模型实验为0。

[来源核查](../../catalog/two_tier/round017/PRIMARY_SOURCE_HOLDS.json) · [来源身份](metadata.json)
'''),
      ('CO2_BELT_BAYCREST_2023','Simultaneous respiratory belt and CO2 traces, Baycrest 2023','https://doi.org/10.3389/fnimg.2023.1119539','reviewed_source','NO_PUBLIC_RAW_LINK_IN_PRIMARY_PAPER',
       '原文描述18人136次CO2与腹带记录，但未定位无需申请的原始下载入口','PRIMARY_SOURCE_HOLDS.json',
'''# Baycrest — simultaneous CO2 and respiratory-belt traces

**部分符合、仅完成原文来源核查，没有取得原件。** [论文](https://doi.org/10.3389/fnimg.2023.1119539) · [公开全文](https://pmc.ncbi.nlm.nih.gov/articles/PMC10406216/)，Vismay Agrawal、Xiaole Z Zhong、J. Jean Chen。

原文描述18名健康成人、136次静息记录，以Biopac同时采集腹部呼吸带和面罩气路CO2浓度，存在时间延迟校正需求。这些是论文报告规模，本库新增原始记录为0。

数据声明说原始数据按机构要求提供，但所核原文未给出可直接取得原始信号的公开数据仓入口；补充文档不视为136条波形。当前不推断人工睡眠事件、SpO2或完整四路存在，也未验证数值、原始时钟和训练集去重。保留其传感器比较价值，待明确公开原件后再处理。

[来源核查](../../catalog/two_tier/round017/PRIMARY_SOURCE_HOLDS.json) · [来源身份](metadata.json)
''')]
    p=cat/'ADDITIONAL_SOURCES.jsonl';rows=[json.loads(l) for l in p.read_text('utf8').splitlines() if l]
    for key,title,url,kind,license,reason,evidence,body in entries:
        reviews[key]={'entry_kind':kind,'reason_labels':[reason],
          'latest_review':{'date':'2026-12-07','round':'catalog/two_tier/round017','evidence':[evidence],'strict_training_nights_added':0,'full_training_dedup_completed':False},'readme_markdown':body}
        item={'dataset_id':key,'record_id':key,'title':title,'source_url':url,'status':license,
              'license':{'SAR20':'AUTHOR_SCIENTIFIC_NONCOMMERCIAL_USE','CAPACIFLECTOR_THESIS_2024':'CC-BY-4.0'}.get(key),
              'checked_date':'2026-12-07'}
        existing=next((r for r in rows if r['dataset_id']==key),None)
        if existing is None:rows.append(item)
        else:existing.update(item)
    p.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf8');dump(cat/'source_reviews.json',reviews)
    dump(out/'PRIMARY_SOURCE_HOLDS.json',{'checked_date':'2026-12-07','sources':[
      {'source':'CAPACIFLECTOR_CLINICAL_2022','primary_url':'https://pmc.ncbi.nlm.nih.gov/articles/PMC8763619/','paraphrased_finding':'Author availability statement excludes original signals and code from public sharing on institutional intellectual-property grounds. Figure-derived data are not original waveform records.','raw_records_acquired':0},
      {'source':'CO2_BELT_BAYCREST_2023','primary_url':'https://pmc.ncbi.nlm.nih.gov/articles/PMC10406216/','paraphrased_finding':'Primary article describes 18 adults and 136 simultaneous belt/CO2 recordings; no explicit open original-waveform download link was located in its data availability section.','raw_records_acquired':0}]})
    print('Persisted SAR20 measured references and three distinct limited-access source reviews.')


if __name__=='__main__':main()
