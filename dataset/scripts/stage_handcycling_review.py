"""Publish only complete, verified native HDF members and their original docs."""
import json, os
from stage_two_tier_payloads import REPO, dump, sha


def main():
    cat=REPO/'dataset/catalog/two_tier'; out=cat/'round016'; key='DC-22a47cfe0368'
    a=json.loads((out/'HANDCYCLING_native_audit.json').read_text('utf8'))
    m=json.loads((out/'HANDCYCLING_download_manifest.json').read_text('utf8'))
    docs=json.loads((out/'HANDCYCLING_document_manifest.json').read_text('utf8'))
    assert m['before']['fixed_file_metadata_unchanged']
    assert m.get('status') in {'COMPLETE_THREE_NATIVE_HDF_MEMBERS',
                              'COMPLETE_THREE_NATIVE_HDF_MEMBERS_FINAL_METADATA_CHECK_HOLD'}
    assert a['complete_original_sessions']==len(m['files'])
    base=REPO/'dataset/partially_compatible'/key; base.mkdir(exist_ok=True)
    files=[]
    for f in m['files']+docs['files']:
        src=REPO/f['cache_path']; name=f.get('member',f.get('filename')); dst=base/'data'/name
        dst.parent.mkdir(parents=True,exist_ok=True); assert sha(src)==f['sha256']
        if not dst.exists(): os.link(src,dst)
        assert sha(dst)==f['sha256']
        files.append({**{k:v for k,v in f.items() if k!='range_receipts'},
                      'path':dst.relative_to(REPO).as_posix(),'storage':'git_lfs','local_body_verified':True})
    dump(base/'PAYLOADS.json',{'source':key,'files':files,'files_count':len(files),'bytes':sum(f['bytes'] for f in files),
                             'complete_sessions':len(m['files']),'participants':1,'complete_release_sessions':42,
                             'remote_body_verification':'See round016/PUBLIC_BODY_READBACK.json for selected bodies.'})
    (base/'.gitattributes').write_text('data/** filter=lfs diff=lfs merge=lfs -text\n',encoding='ascii')
    (base/'NOTICE.md').write_text('''Original device-processed recordings and documentation: Elisabetta Spinazzola and Luciano Prono, para-handcycling N-of-1 dataset, Zenodo version 4, https://doi.org/10.5281/zenodo.23168228 . Data license: Creative Commons Attribution 4.0, https://creativecommons.org/licenses/by/4.0/ . Please cite the source dataset and study https://doi.org/10.1038/s41597-026-08691-1 .

Selected original HDF members were retrieved unchanged from the author's ZIP files. Source CRC and local SHA256 checks were completed; entire parent ZIP MD5 checks were not performed. All limitations and transformations of any future derived data must be identified separately.
''',encoding='utf8')
    rows=[]
    for r in a['records']:
        resp=next(c for c in r['channels'] if c['name']=='abd'); spo=next(c for c in r['channels'] if c['name']=='spo2_eng')
        rows.append(f"| {r['session']} | {resp['first_last_span_seconds']/3600:.3f} | {resp['max_step_ms']/1000:.3f}秒 | {spo['max_step_ms']/1000:.0f}秒 |")
    body=f'''# Para-handcycling — N-of-1 physiological recordings

**部分符合：实际取得并核查同一人的{len(m['files'])}段完整HDF会话，不是{len(m['files'])}名参与者或睡眠夜。作者全库42段，未下载的会话不计入本库。**

[官方Zenodo v4](https://doi.org/10.5281/zenodo.23168228) · [论文](https://doi.org/10.1038/s41597-026-08691-1) · [许可和引用](NOTICE.md)。Elisabetta Spinazzola、Luciano Prono 的单人脊髓损伤手摇车训练与耐力比赛研究，使用Healer服装采集设备。作者材料出现R2/R3型号说明，不能把所有日期一概认定为同一设备配置。

按时间固定选择首、中、尾会话20230714、20231004、20240113。仅下载每包完整HDF成员和3个原始说明附件；HDF全成员CRC与固定版本目录一致，保存完整SHA256。取得前官方元数据一致；取得后的官方API复查连续两次超时，保留待复核状态，不能宣称前后元数据复核通过。没有下载整个父ZIP，不能宣称父包官方MD5已通过。第二个会话中断一次后重试成功；下载错误留在清单中。

## 信号与时钟

HDF是作者发布的设备处理后原件，不是未经设备处理的ADC数据。包含三路呼吸abd/trx/xif、SpO2及灌注/质量/状态、心电、加速度和温度。**三路呼吸不是气流，仍缺当前模型要求的气流通道；无人工睡眠呼吸事件或睡眠分期。**

本轮完整核查呼吸、血氧相关字段和温度的所有值及原始时钟；心电和加速度原件一并保存，但尚未做数值质量核查。独立HDF切片路径复核所有读取值，仍使用同一h5py解码后端，不宣称两个独立解码器验证。

原始时间为Unix毫秒：作者MATLAB读取代码的datetime第七个参数是毫秒，呼吸中位步长20ms对应50Hz。读取器保留各传感器单独时钟，不应用代码中相互矛盾的本地小时偏移，不插值或用样本数代替原始时间。

| 已取得会话 | 呼吸首末跨度（小时） | 呼吸最大相邻时间间隔 | SpO2最大相邻时间间隔 |
|---|---:|---:|---:|
{chr(10).join(rows)}

这些间隔是真实存储时间轴的发现；不能只凭它们断定硬件掉线原因。SpO2文档一处写0.67Hz、另一处写1Hz，实际逐点时间戳为准。呼吸单位在README写mV、数据字典/论文写RUS，保留原vEng数值，未进行未经证实的单位换算。质量、灌注和状态字段也不全部解释成百分数。

## 用途与限制

可用于实测胸腹信号、独立血氧时钟和长时间缺口研究，不能直接进行四路TimeBase临床事件监督。每路全序列值哈希参与本次会话间精确重复检查；三段始终归为同一人的纵向记录。尚未完成跨库裁剪/平移与完整训练集去重。新增严格训练夜、临床监督窗口和模型推理均为0。

```python
from dataset.scripts.handcycling_native_reader import read_handcycling_native
r = read_handcycling_native('20230714.h5')
# signals各路包含timestamp_ms、values及共同起点下的相对时间；缺口保持原样。
```

[原件清单](PAYLOADS.json) · [逐会话审计](../../catalog/two_tier/round016/HANDCYCLING_native_audit.json) · [读取器](../../scripts/handcycling_native_reader.py) · [来源身份](metadata.json)
'''
    reviews=json.loads((cat/'source_reviews.json').read_text('utf8'))
    reviews[key]={'entry_kind':'adapted_or_downloaded_dataset',
                  'reason_labels':[f"1人{len(m['files'])}段完整HDF已核，胸腹呼吸和血氧存在真实时钟间隙；缺气流和临床事件"],
                  'latest_review':{'date':'2026-12-07','round':'catalog/two_tier/round016',
                                   'evidence':['HANDCYCLING_native_audit.json','HANDCYCLING_download_manifest.json'],
                                   'strict_training_nights_added':0,'full_training_dedup_completed':False},'readme_markdown':body}
    dump(cat/'source_reviews.json',reviews)
    print('Staged complete handcycling bodies:',len(m['files']),'sessions,',len(files),'files.')


if __name__=='__main__': main()
