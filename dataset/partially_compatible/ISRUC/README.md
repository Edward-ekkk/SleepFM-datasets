# 葡萄牙 ISRUC-Sleep

## 原件下载

[ISRUC 作者的三组整夜 PSG 及评分下载目录（页面内选分组）](<https://sleeptight.isr.uc.pt/index.html@page_id=48.html>)

三组归并共 126 夜，成人原始 REC 与评分表可从作者链接取。121 夜有明确阳性 30 秒评分段，缺精确到逐事件的起止。

[作者 Drive：第 III 组一夜的原始 REC（已读回文件头）](<https://drive.usercontent.google.com/download?id=1cJLXgN0ZXJuJyR2wl0tNKgONP-aLddxx&export=download&confirm=t>) · [同一夜的第一位评分者原始 XLSX（已读回文件头）](<https://drive.usercontent.google.com/download?id=1TVwUO_OnNlwpEntGXnwyaLgwGxPHU951&export=download&confirm=t>) · [发布方说明](<https://sleeptight.isr.uc.pt/>)

**部分符合。126 夜中有 121 夜可以做 30 秒阳性片段对照。** 现有人工表只标出哪个片段出现过呼吸事件。训练 TimeBase 的 10 秒目标窗、逐事件起止和整夜 AHI 均缺少相应时间分辨率的真值。[作者的标注字典](https://dataset.isr.uc.pt/ISRUC_Sleep/Content.pdf) · [作者下载页](https://sleeptight.isr.uc.pt/index.html@page_id=48.html)

| 原始组别 | 记录夜数 | 含明确阳性的夜数 | 去重后的阳性片段 |
|---|---:|---:|---:|
| I | 100 | 98 | 7,774 |
| II（8 人各两夜） | 16 | 14 | 936 |
| III | 10 | 9 | 342 |
| 合计 | 126 | 121 | 9,052 |

按作者字典识别 OA（阻塞性暂停）、OH（阻塞性低通气）、CA（中枢性暂停）、CH（中枢性低通气）及 MH（混合性低通气）。复核 254 个原始 XLSX；按 126 夜配对两份评分表，另两份替代表未重复计数。两份评分表的 30 秒网格均与所在记录的头部时长相符。总计 113,283 个同夜去重片段。9,052 个阳性片段中，有 8,523 个同时获得两名评分者的睡眠分期，另有 927 个阳性片段仅能从与心率同格的事件文本找回。两项统计有交集。[逐夜统计](../../catalog/two_tier/round056/isruc_by_record.jsonl)

仅第一份评分表就覆盖 120 个阳性夜，第二份覆盖 5 个。空白或未列出的代码保持呼吸状态未知。跨两个片段的同一事件可能在两行出现，一个片段也可能包含多次事件。此处没有从片段数推算 AHI、事件总数或阴性窗口。

使用 Python 和 openpyxl 运行 `python read_positive_epochs.py 原始评分表.xlsx`。输出的 `epoch_start_s` 和 `epoch_end_s` 是相对原始评分起点的 30 秒片段边界。可通过 `--expected-epochs` 检查该夜原始 REC 头时长除以 30 的结果。官网另有经过裁剪的 MATLAB 版本，作者说明末尾省去 30 个片段，使用前需另行核实时轴。[读取代码](read_positive_epochs.py) · [MATLAB 导出说明](https://sleeptight.isr.uc.pt/index.html@page_id=76.html)

此前读过 127 个 REC 头，一个目录内两个头不同的容器具有相同原始采样内容，已合并为一夜。四路有效时长和精准事件起止均未通过模型终审。再分发原始评分表的许可未确认，此处提供读取代码与无姓名汇总。[历史原件核查](../../catalog/event2000/evidence/round171_isruc_complete_annotation_scope.json) · [完整来源记录](metadata.json)

## 另一项研究的呼吸标签来自哪里

MM-Net 公开了 ISRUC 的读取代码。它从原评分 XLSX 的 `Sheet1` 每行读取分期和事件字段，只要该行包含六类暂停／低通气代码之一，就给这个分期时段赋值 1。代码不读取逐次事件的精确起止。其说明也明确数据目录为空。这个后续项目可用来复核标签口径，没有为 ISRUC 新增逐秒人工边界或独立夜数。[固定提交的标签读取代码](https://github.com/wshuv-o/MM-Net/blob/ddf6929ba177a5996d0e1a078ff530a137fcc562/preprocessing/build_isruc_external.py#L130-L141) · [项目数据说明](https://github.com/wshuv-o/MM-Net/blob/ddf6929ba177a5996d0e1a078ff530a137fcc562/README.md)
