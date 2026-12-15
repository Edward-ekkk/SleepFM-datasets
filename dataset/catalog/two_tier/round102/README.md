# 第 102 批 | 论文附件中的独立标注和采集条件

**新增 4 张来源卡，补齐 3 个已有来源的原件入口。严格新增 0 条，旧记录修复 0 条。** 这批有单独的呼吸事件示例、完整的分期表和多设备血氧对照，未找到可核实为同一夜的四路波形加人工呼吸事件组合。

| 来源 | 已核证据 | 使用范围 |
|---|---|---|
| [Polyman](../../../partially_compatible/POLYMAN_ANNOTATION_DEMOS/README.md) | 两份 EDF+ 分别含 186 和 226 条暂停或低通气，另有 384 条血氧下降 | 只含标注，不能与其他来源的波形拼接。可测试事件读取 |
| [OSF 口鼻面罩](../../../partially_compatible/OSF_ORONASAL_MASK_OXIMETRY/README.md) | 两份实验工作簿。第一份在三种面罩条件下有两台 Nonin 和 EquiVital 的对照 | 可检查缺值与设备差异，没有整夜睡眠评分 |
| [移动睡眠实验室](../../../partially_compatible/DC-fea49ab2edd4/README.md) | 15 个编号各 4 夜，60 份 EDF 对应 66,876 个连续分期。两种场地各抽一份头部，均为 14 路 | 不含所需四路和事件时间表 |
| [YASA](../../../partially_compatible/DC-a046b0349e6b/README.md) | 抽查 23 路 EDF 配 964 段分期 | 分期读取示例，缺呼吸四路 |
| [失眠研究示例](../../../partially_compatible/INSOMNIA_HYPNODENSITY_EXAMPLE/README.md) | 42 路 EDF 和 916 段人工分期。表中相邻时间均隔 30 秒，分期比信号短 16,080 秒 | 缺呼吸四路，不能假设评分与波形起点相同 |
| [COPD 夜间通气](../../../partially_compatible/FIGSHARE_COPD_EPAP_17468507/README.md) | 两周 EPAP 及呼吸阻抗案例表图 | 设备资料，无逐点原始信号与事件对照 |
| [床垫传感器](../../../partially_compatible/FIGSHARE_MATTRESS_19729675/README.md) | 附件介绍压电传感器和呼吸率 | 保留采集说明，未把呼吸率当成气流波形 |

## 血氧缺值的证据

第一份面罩实验表的 EquiVital 血氧共有 7,920 个位置，其中 3,491 个有效、4,132 个空白、297 个为零。字段包含整列空白，设备状态日志和原始采样时钟未取得。空白和零值单独保留，未据此认定传感器实际掉线。两份 Nonin 平滑表之间有 6,480 个同时有效的数值对。表格按参与者代号、条件与时间索引核对，未混合不同版本或将单元格按样本数计入。

## 公开附件排查

- [上批队列](../round101/queue.json)中 381 个主请求已全部返回。364 项成功，6 项返回 404，11 项返回 410。这 17 项保留为未取到目录。另核对 196 个 Figshare 子条目，其中 21 个与主请求重复。共计 556 个不同入口，430 份非空文件清单列出 780 项文件。7 个 ZIP 另查了内部目录。压缩包清单只证明名称和大小，不能证明全部成员的信号内容。[请求、校验和文件类型](attachment_inventory.json)
- [OSF](osf.json)使用 23 组标题查询，按项目 ID 得到 102 项。进一步查看 7 个项目及一个方法子节点的公开文件目录。[Zenodo 专项复核](targeted_zenodo.json)另查 9 项，含已登记的示例及受限来源。没有把检索结果数相加作为独立研究数。
- [完整文件和区段回执](downloads.json)包括 8 个完整文件及 4 个 EDF 前缀，共 12,780,183 字节，不含另查 ZIP 的索引和检索元数据。保留发布方原件直链。附件中包含的外部可执行程序均未运行。土耳其 33 对文件另行核算，未加到本批计数。

## 复核方法

按 [downloads.json](downloads.json) 下载指定文件，保存原文件名或用清单键名。以 Python 3、openpyxl 和 xlrd 运行下列命令。对 EDF 只核对前 32 KiB，按文件头核算理论文件长度并与发布方列出的长度比对。其他文件核对完整 SHA-256。XLS 保留容器结构警告。分期列只能检查时间间隔和编码。

~~~sh
python check_materials.py /path/to/checked_files
~~~

[读取代码](check_materials.py) · [读取结果](checked.json) · [移动实验室 60 份原件索引](mobile_index.json) · [统计](SUMMARY.json) · [工作清单](../WORKLIST.md) · [205 个来源的下载索引](../../cloud_archive/downloads/source_links.md)
