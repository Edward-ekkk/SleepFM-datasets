# 第 100 批 | 从论文附件找到 33 对 PSG 波形和呼吸事件文件

[第 101 批补充](../round101/README.md)找到直接引用本发布的原始预印本，并用 13 对文件检验了评分时间。以下保留首批 5 对的试读结果。

[Zenodo 公开原件](https://zenodo.org/records/7822289)登记为期刊论文，题名强调心电和脑电。旧队列第 1,605 项的通道与事件标记均未命中。按附件清单核查后，在两个 RAR 中找到了 **33 对 EDF 和 ProFusion XML**。其中 32 个信号文件没有扩展名。每对都有气流、血氧、胸带和腹带，3 对还明确列出鼻导管和热敏信号。

**本批严格新增 0 条，旧记录修复 0 条。** 发布者写明 32 人，文件有 16 对 CSA 和 17 对 OSA。[相关方法论文](https://doi.org/10.29109/gujsc.1837129)报告医师评分，缺少与这些文件的逐一对应。仍须确认成年身份、人工评分归属与覆盖、信号和评分的共同零点、队列内重复以及完整训练集去重。已将这批资料留在[部分符合目录](../../../partially_compatible/ZENODO_7822289_PSG/README.md)。

## 文件核查

- [39 个读取区段](ranges.json)共 34,950,469 字节，覆盖全部 XML、成员索引、EDF 头和开头样本。本次截点独立记录最先完成的五对试读，整包校验另行登记。两个原包总计 6,987,573,524 字节。
- [33 对结构记录](paired.json)按 EDF 头合计 226.09 小时。33 个信号前缀哈希和 33 个 XML 哈希分别互异。文件差异不足以证明受试者独立。30 对的备用通道只写 Airflow，暂不归为热敏。明确标出热敏的是 C15、O01、O10。
- XML 共 4,686 条暂停或低通气，另有 145 条血氧伪差记录。分期长度比波形多 29 秒，不能从这个差值确定起点。两条事件延伸到文件末尾之外，均在现有裁边之外。未补零或移动评分。

## 五对完整成员的试读

模型始终使用气流、血氧、胸带和腹带。表中使用鼻压或鼻导管。两次读取只替换气流，两个视图按同一条记录处理。覆盖率为通过信号检查的窗口占裁边后候选窗口的比例。暂定阳性假设 XML 与波形同时开始且评分完整。末列单列与血氧伪差相交的窗口，未从信号通过数扣除。

| 编号 | 候选窗口 | 信号通过 | 覆盖率 | 暂定阳性 | 涉及血氧伪差 |
|---|---:|---:|---:|---:|---:|
| C01 | 2,675 | 2,302 | 86.1% | 214 | 0 |
| C02 | 2,504 | 1,855 | 74.1% | 317 | 1 |
| O01 | 2,366 | 2,366 | 100.0% | 211 | 9 |
| O02 | 2,093 | 1,815 | 86.7% | 164 | 0 |
| O03 | 2,837 | 551 | 19.4% | 14 | 0 |

[五对试读结果](pilot.json)中有 3 对达到 80% 的信号窗口覆盖率。五对按文件可读顺序选取，不能推算全库通过率。没有运行模型评估或据此计算整夜 AHI。

## 其余公开材料

| 来源 | 实际核对结果 | 计数 |
|---|---|---|
| [OSASUD Parquet](../../../partially_compatible/KAGGLE_OSASUD_PARQUET/README.md) | [30 条与原版对照](osasud.json)中 120 路原始向量哈希、961,357 秒标签及异常标记、窗口统计全部相符 | 旧记录的另一种格式，新增 0 条 |
| [OSASUD 特征表](../../../partially_compatible/KAGGLE_OSASUD_CLASSIFICATION/README.md) | 80,918 个患者与时间组合中有 42,499 个关联多个类别。77,317 行含超出 0 至 100 范围的血氧字段 | 无法按这些字段恢复原始时间轴 |
| [Polysom](../../../partially_compatible/KAGGLE_YFRITE_POLYSOM/README.md) | 40 人、80 行脑电记录，40 行有 AHI | 缺逐事件标注和四路信号 |
| [Nox T3](../../../partially_compatible/DRYAD_BENCH_NOX1/README.md) | 取回 33,660 秒演示 EDF 和 6 张台架计时表 | 保留作设备对照，未取得人工事件 |
| [心率动力学与暂停预测](../../../partially_compatible/DRYAD_D45GS/README.md) | 取回作者说明，列出 Apnea-ECG 20 份和 UCDDB 10 份记录 | 复用旧队列，未重复下载派生包 |
| [SomnoNetz 工具](../../../partially_compatible/SOMNONETZ_EVENT_TOOL/README.md)和[事件筛选工具](../../../partially_compatible/DESAT_EVENT_FILTER_TOOL/README.md) | 公开方法代码 | 不增加记录 |

[文件校验清单](downloads.json) · [设备和表格检查](tables.json) · [搜索页与历史追溯](search.json)。本批新增 6 张来源卡，补齐 2 个旧来源的材料入口。查询命中数按平台分别去重，不能相加当作独立数据集数。

## 复核方法

在本目录运行。需 Python、NumPy、libarchive-c 及支持 RAR5 的 libarchive，完整四路读取还需本仓库 experiment_ready 的依赖。完整读取需将两份原件按发布方文件名放在同一目录。输出仅保留匿名编号与核查统计。

~~~sh
python inspect_psg.py --remote
python inspect_psg.py --archives /path/to/archives
python read_psg.py /path/to/archives
~~~

第一条按核对区段在线复查，第二条在本地复查相同区段。第三条先核对整包 MD5 再读取两种气流配置。另有 [OSASUD 比对程序](check_osasud.py)与[设备和表格核查程序](check_tables.py)。

[统计](SUMMARY.json) · [下一步](next.json) · [长期任务](../WORKLIST.md) · [198 个材料入口](../../cloud_archive/downloads/source_links.md)

[第 103 批进展](../round103/README.md) 完整读取请用第 103 批的 UnRAR 入口。libarchive 在 O17 上出现解码兼容问题。
