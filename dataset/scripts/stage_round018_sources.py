"""Publish verified Stillness members and retain two concrete access holds."""
import json, os
from stage_two_tier_payloads import REPO, dump, sha


def main():
    cat=REPO/'dataset/catalog/two_tier';out=cat/'round018';key='STILLNESS2025'
    a=json.loads((out/'STILLNESS2025_native_audit.json').read_text('utf8'))
    m=json.loads((out/'STILLNESS2025_download_manifest.json').read_text('utf8'))
    docs=json.loads((out/'STILLNESS2025_document_manifest.json').read_text('utf8'))
    assert a['participants_acquired']==10 and m['acquired_summary_records']==10
    base=REPO/'dataset/partially_compatible'/key;base.mkdir(exist_ok=True);files=[]
    for f in m['files']+docs['files']:
        src=REPO/f['cache_path'];dst=base/'data'/f.get('member',f.get('filename'))
        dst.parent.mkdir(parents=True,exist_ok=True);assert sha(src)==f['sha256']
        if not dst.exists():os.link(src,dst)
        assert sha(dst)==f['sha256'];files.append({**f,'path':dst.relative_to(REPO).as_posix(),'storage':'git_lfs','local_body_verified':True})
    dump(base/'PAYLOADS.json',{'source':key,'files':files,'files_count':len(files),'bytes':sum(f['bytes'] for f in files),
         'participants_acquired':10,'respiratory_records':10,'author_release_instrumented_participants':16,
         'source_performance_participants_not_all_instrumented':27,'remaining_raw_records_network_hold':6})
    (base/'.gitattributes').write_text('data/** filter=lfs diff=lfs merge=lfs -text\n',encoding='ascii')
    (base/'NOTICE.md').write_text('''Stillness 2025 (Deichman), Alexander Refsum Jensenius and collaborators, University of Oslo / fourMs Lab. Version 1.0.4, https://doi.org/10.5281/zenodo.21964815 ; concept https://doi.org/10.5281/zenodo.21840411 . Data license CC BY 4.0. The original LICENSE.txt and CITATION.cff are included in data/. Selected CSV and metadata members were copied unchanged and checked against the author's SHA256SUMS.txt. The parent ZIP is not included or fully hashed.
''',encoding='utf8')
    reviews=json.loads((cat/'source_reviews.json').read_text('utf8'))
    entries=[
      ('STILLNESS2025','Stillness2025: measured thoracic respiration during standstill and walking','https://doi.org/10.5281/zenodo.21964815','CC-BY-4.0','adapted_or_downloaded_dataset','10人实测呼吸及设备质量表已核，5人见边界值，P06时钟倒退93/62ms；无四路与临床事件','STILLNESS2025_native_audit.json',
'''# Stillness 2025 — thoracic respiration and device quality

**部分符合：实际取得10人的10段呼吸原件及10张对应设备摘要表。每段约2.5小时，不是睡眠夜；其余6人的原件下载遇到超时，重试一次后暂挂。**

[作者Zenodo v1.0.4](https://doi.org/10.5281/zenodo.21964815) · [数据族概念DOI](https://doi.org/10.5281/zenodo.21840411) · [许可和引用](NOTICE.md)。Alexander Refsum Jensenius等、奥斯陆大学fourMs/RITMO，记录2025-10-09公共图书馆站立/步行表演。27人参加，16人佩戴Equivital EQ02；27不是有信号的人数，16也不是本库已下载人数。不同Zenodo版本不重复计数。

先固定核查P01/P08/P16，再按原包目录扩展。取得原始呼吸CSV、15秒设备摘要、必要字典和来源文件。每个完整成员CRC与作者逐文件SHA256均通过，独立说明附件MD5通过；父ZIP未完整下载，未验证父包MD5。最终扩展后的元数据复查未完成，不能套用最初三人试读的复查结果。没有下载ECG或加速度原件，也没有完成这些模态的数值或配对验证。

| 核查项目 | 实际结果 |
|---|---|
| 原始信号 | 单路胸部呼吸，10bit任意设备单位0–1023；不是气流或SpO2 |
| 时间 | 每段230426点、首末跨度9000.976–9000.977秒；UTC明确，名义25.6Hz，保存每个原始时间戳 |
| 数值检查 | 全部10段逐点与另一种CSV解析路径相同；无超出10bit范围的值。没有滤波、插值或重排 |
| 边界值 | 5人出现0或1023，P06最长0值连续78点，名义约3.047秒；这些是触及量程边界的实测值，不能解释成临床呼吸暂停 |
| 时钟问题 | P06在样本1301后倒退93ms、3809后倒退62ms，实际原始行再次复核；其余9段时间递增 |
| 设备摘要 | 保留BELT OFF、LEAD OFF、HRC、MOTION和姿态；心率置信度不是呼吸质量金标准，不把15秒表值自动扩展成逐点有效标签 |
| 条件标签 | 作者站立/行走分段从运动信号计算，是近似派生结果，非人工时间标注；未当成临床事件或经过独立验证的动作真值 |
| 去重 | 10段全值哈希无精确重复；未完成跨库裁剪/平移、人员或完整训练集去重 |

作者README写最大时钟倒退小于1ms，与本轮P06实存的93/62ms不一致，以原始行和审计为准。原始顺序保留；P06在需要单调时钟的处理中为HOLD，不能静默排序后声称没有问题。

可用于真实活动条件、触顶/触底及时间异常研究。缺完整四路及人工睡眠呼吸事件，严格训练夜、事件监督窗口和新TimeBase推理均为0。

```python
from dataset.scripts.stillness_native_reader import read_stillness_respiration, read_stillness_summary
r = read_stillness_respiration('respiration.csv')
q = read_stillness_summary('summary.csv')
# 保留UTC纳秒时间、原始值和nonmonotonic_clock_requires_review；不自动修复异常。
```

[原件清单](PAYLOADS.json) · [逐人审计](../../catalog/two_tier/round018/STILLNESS2025_native_audit.json) · [固定三人试读](../../catalog/two_tier/round018/STILLNESS2025_fixed_pilot_audit.json) · [读取器](../../scripts/stillness_native_reader.py) · [来源身份](metadata.json)
'''),
      ('BREATH_PHYSICS','Hot wire anemometer measurements of human exhaled breath time series','https://doi.org/10.7910/DVN/MKVJQT','CC0-1.0','reviewed_source','官方元数据可读，原始NPY两个标准文件入口403；94人940段仅为作者规模，下载0','BREATH_PHYSICS_header_probe.json',
'''# Hot-wire exhaled-breath physics

**部分符合、原件访问暂挂：实际下载的可用原始记录为0。** [Harvard Dataverse](https://doi.org/10.7910/DVN/MKVJQT) · [论文](https://doi.org/10.1371/journal.pone.0301971)。Mukesh Karunanethy等、印度理工学院马德拉斯校区，以热丝风速仪测量口部呼气，用于身份识别。

官方元数据描述94名21–27岁成人，每人10段、每段1.5秒、10kHz；标注CC0，列出112.8MB的timeseries_94_subjects.npy及特征表和代码。这940段是作者声明规模，未当作940个下载记录或独立人次。

标准原始文件API和format=original入口均403，合理替代检查后停止相同路线。尚未验证NPY形状、数值单位、时钟、质量或去重；不执行附带代码。即使后续取得，也缺模型完整四路及人工事件，1.5秒短段不能拼成80秒上下文。热丝口部流速也不是鼻压或鼻温热敏的等价替代。

[官方元数据取证](../../catalog/two_tier/round018/BREATH_PHYSICS_primary.json) · [文件访问证据](../../catalog/two_tier/round018/BREATH_PHYSICS_header_probe.json) · [来源身份](metadata.json)
'''),
      ('PREPAIR','PREPAIR fMRI physiological reference recordings','https://dataverse.harvard.edu/dataverse/prepair',None,'reviewed_source','父集合可见8条子数据项，固定3项元数据及一次替代入口403；原始呼吸下载0','PREPAIR_access_check.json',
'''# PREPAIR — physiological references during MRI

**部分符合、访问待核：本轮取得原始呼吸记录为0。** [作者数据集合](https://dataverse.harvard.edu/dataverse/prepair) · [论文](https://doi.org/10.1002/hbm.26152)。David Bancelin等，医学影像采集中的呼吸带和光电容积描记参考。论文描述PMU以400Hz记录生理与触发信号；PPG波形不能当作SpO2浓度。

公开父集合API可见8个子数据项；这不是已下载人数或8个独立队列。固定检查首、中、尾3项元数据均403，再对一项用官方数字ID入口检查仍403，停止同路线重试。未获得原件列表、单文件许可和数值，因此不宣称原始数据已验证、已完成设备时间对齐或训练集去重。

论文讨论松带、饱和等采集问题，但未取得原件时不能把这些背景描述算成已经观察到的本库异常。后续如公开入口可用，优先取呼吸/PPG/触发小文件，避免为了参考信号先下载完整MRI影像。严格准入及新模型实验为0。

[父集合记录](../../catalog/two_tier/round018/PREPAIR_primary.json) · [访问证据](../../catalog/two_tier/round018/PREPAIR_access_check.json) · [来源身份](metadata.json)
''')]
    p=cat/'ADDITIONAL_SOURCES.jsonl';rows=[json.loads(x) for x in p.read_text('utf8').splitlines() if x]
    for key,title,url,license,kind,reason,evidence,body in entries:
        reviews[key]={'entry_kind':kind,'reason_labels':[reason],
                      'latest_review':{'date':'2026-12-07','round':'catalog/two_tier/round018','evidence':[evidence],
                                       'strict_training_nights_added':0,'full_training_dedup_completed':False},'readme_markdown':body}
        row={'dataset_id':key,'record_id':key,'title':title,'source_url':url,'status':'PARTIAL_WITH_LIMITATIONS',
             'license':license,'checked_date':'2026-12-07'}
        old=next((x for x in rows if x['dataset_id']==key),None)
        if old is None:rows.append(row)
        else:old.update(row)
    p.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows),encoding='utf8');dump(cat/'source_reviews.json',reviews)
    print('Staged Stillness10 native records plus two explicit access holds.')


if __name__=='__main__':main()
