"""Preserve a complete small author release, with two unresolved native clock records."""
import json,os
from stage_two_tier_payloads import REPO,dump,sha


def main():
    cat=REPO/'dataset/catalog/two_tier';out=cat/'round017';base=REPO/'dataset/partially_compatible/TEXHYPE';base.mkdir(exist_ok=True)
    a=json.loads((out/'TEXHYPE_native_audit.json').read_text('utf8'));m=json.loads((out/'TEXHYPE_download_manifest.json').read_text('utf8'))
    assert len(a['records'])==8 and len(a['holds'])==2
    files=[]
    for f in m['files']:
        src=REPO/f['cache_path'];dst=base/'data'/f['filename'];dst.parent.mkdir(parents=True,exist_ok=True)
        assert sha(src)==f['sha256']
        if not dst.exists():os.link(src,dst)
        assert sha(dst)==f['sha256'];files.append({k:v for k,v in f.items() if k!='members'})
        files[-1].update(path=dst.relative_to(REPO).as_posix(),storage='git_lfs',local_body_verified=True)
    dump(base/'PAYLOADS.json',{'source':'TEXHYPE','files':files,'files_count':len(files),'bytes':sum(f['bytes'] for f in files),
                              'raw_posture_records_acquired':10,'records_with_native_clock_parse_pass':8,'native_clock_format_holds':2,
                              'archive_participant_folders':5,'remote_body_verification':'See round017/PUBLIC_BODY_READBACK.json after upload.'})
    (base/'.gitattributes').write_text('data/** filter=lfs diff=lfs merge=lfs -text\n',encoding='ascii')
    (base/'NOTICE.md').write_text('''Original TexHype data: Kenneth Egwu, Rudolf Heer, Ferenc Ender, Georgios Kokkinis, Silicon Austria Labs / Budapest University of Technology and Economics.

Source: https://git.silicon-austria.com/ELS/texhype_respiratory_rate_dataset . Dataset license: Creative Commons Attribution 4.0, https://creativecommons.org/licenses/by/4.0/ , explicitly stated in the author README. Original ZIP is unmodified.

Associated paper: Tiny Machine Learning Implementation for a Textile-Integrated Breath Rate Sensor, Electronics 2026, 15(8),1646. https://doi.org/10.3390/electronics15081646 .
''',encoding='utf8')
    reviews=json.loads((cat/'source_reviews.json').read_text('utf8'))
    reviews['TEXHYPE']={'entry_kind':'adapted_or_downloaded_dataset',
        'reason_labels':['原件10条已取得；8条时间戳可解析，2条原始行拼接异常；按钮与呼吸率不是睡眠事件'],
        'latest_review':{'date':'2026-12-07','round':'catalog/two_tier/round017','evidence':['TEXHYPE_native_audit.json','TEXHYPE_download_manifest.json'],
                        'strict_training_nights_added':0,'full_training_dedup_completed':False},
        'readme_markdown':'''# TexHype — textile respiration sensor originals

**部分符合：完整作者原件包已公开归档，5个参与者目录、10条坐姿/站姿记录。8条可以按原始时钟读取，2条存在未解决的时间格式问题；没有模型完整四路或临床呼吸事件。**

[作者机构 GitLab](https://git.silicon-austria.com/ELS/texhype_respiratory_rate_dataset) · [论文](https://doi.org/10.3390/electronics15081646) · [许可与引用](NOTICE.md)。Kenneth Egwu 等用胸部纺织应变传感器记录呼吸，受试者按按钮标记吸气峰。作者明确 CC-BY-4.0，原ZIP约1MB，固定到提交9ae19cc3a2fba6ccd9385b39fb8a1b7a8961eaa3。

| 核查项目 | 实际结果 |
|---|---|
| 完整性 | GitLab给出的SHA256、Git blob哈希和全部ZIP成员CRC均通过 |
| 原始格式 | ADC.TXT为数值与HH:MM:SS.mmm时间，Button.TXT保留按钮时间及原始空字符；包内实际目录不同于README概述 |
| 8条可解析记录 | 来自Subject1–4，单条约314–317秒；时间步长99–101ms，未发现超过150ms的间隔；首个ADC零值保留，不自动删除 |
| 2条待处理 | Subject0两种姿势在3303行开始出现多条记录粘连和“.1000”时间表示，分别42/41个异常行；读取器明确报错，不猜测修复或直接丢掉这些行 |
| 标签 | 按钮是参与者吸气峰标记，存在重复时间及不足0.5秒的相邻按压；不自动去抖，也不转换为apnea/hypopnea |
| 派生文件 | 已解析8条配套CSV共79行，每行300点+BPM；是约30秒的派生片段，不能重复计原始记录，尚未建立逐片段到原始时钟的对应关系 |
| 派生异常 | Subject1/Standing派生值约−470.92至330.58，未符合README所述0–1范围；保留该差异，不重新归一化掩盖 |
| 编号冲突 | Subject3目录的CSV名写Subject4，Subject4目录写Subject5；按原目录记录且显式标记，不额外生成参与者 |

8条成功解析记录的数值序列无精确重复；作者清理后的ADC文件在这8条上与原始值、时钟一致。原件已保留，但人员身份、派生窗口映射、跨来源及完整训练集去重仍未完成。

可用于纺织呼吸带采集、按钮标注噪声和读取异常研究。血氧、气流、独立胸腹四路、睡眠分期及临床事件缺失；新增严格训练夜、事件监督窗口及模型实验均为0。

```python
from dataset.scripts.texhype_native_reader import read_texhype_native
r = read_texhype_native('TexHype_Dataset_Final.zip', 'TexHype_Dataset_Final/Subject1/Sitting')
# 保留ADC计数和实际时钟；Subject0异常行会报错，不能静默进入训练。
```

[原件清单](PAYLOADS.json) · [逐记录检查及待处理项](../../catalog/two_tier/round017/TEXHYPE_native_audit.json) · [读取器](../../scripts/texhype_native_reader.py) · [来源身份](metadata.json)
'''}
    dump(cat/'source_reviews.json',reviews)
    p=cat/'ADDITIONAL_SOURCES.jsonl';rows=[json.loads(l) for l in p.read_text('utf8').splitlines() if l]
    if not any(r['dataset_id']=='TEXHYPE' for r in rows):rows.append({'dataset_id':'TEXHYPE','record_id':'TEXHYPE','title':'TexHype textile-integrated respiration recordings',
          'source_url':'https://git.silicon-austria.com/ELS/texhype_respiratory_rate_dataset','status':'TEN_ORIGINALS_EIGHT_PARSED_TWO_CLOCK_HOLDS','license':'CC-BY-4.0','checked_date':'2026-12-07'})
    p.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf8')
    print('Staged TexHype complete author ZIP; 10 records acquired, 8 parsed, 2 clock holds, strict 0.')


if __name__=='__main__':main()
