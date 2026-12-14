# Nox 成人示例中的四通道与人工呼吸标记

**六个成人目录中，五组四通道波形文件各不相同，三组有能对齐四路实际波形的人工呼吸标记。** 本批新增一个厂商来源，严格新增 0 夜。另一条旧 Nox 来源在第 71 批已取得读取材料，本批仅纠正其目录登记类型。来源数、波形身份、人工标记数分别计算。 [逐源说明与官方入口](../../../partially_compatible/NOX_PG_SUPPORT_EXAMPLES/README.md)

支持站 8 个目录中，6 个由厂家标为成人，另 2 个标为儿童。六个成人目录的气流、血氧、胸带和腹带原件逐件读回，共 24 份，同时读回 6 个 SQLite 评分数据库。两个 PLM 目录的四通道文件 SHA-256 完全相同，其中 4 条人工标记（类型、起止与重数）也相同。其余文件与这组一起构成 5 组不同的四通道文件身份。这一结果不证明有 5 名不同的受试者。 与此前另外九个厂商压缩包的 488 个通道目录条目相比，新查的 24 个完整文件都没有相同的（大小，CRC32）组合。相异编码和裁剪后的同一人仍可能产生不同文件。[全件散列](nox_legacy_public.json) · [去重对照](nox_duplicate_summary.json)

| 波形组 | 跨版本不同人工标记 | 各未删除版本 | 四路均可读 |
|---|---:|---|---:|
| Adult PLM + Flow Limitation | 4 | 4, 4, 4 | 4 |
| Adult Bruxism 1 | 87 | 0, 42, 42, 42, 42, 51, 51, 78 | 87 |
| Adult Apneic + Flow Limitation | 3 | 1, 2 | 3 |

呼吸标记只取正式评分表中未删除、正时长、归为 manual 的暂停或低通气。同一波形组内跨多个历史评分版本，以（类型、开始、结束）辨认不同标记。94 条均落在四条原始信号实际覆盖的时段，且样本有限。血氧在 (0,100]%，三条呼吸波形在各标记内均有变化。这是局部可读性验证。研究未核实唯一的最终评分版本、全夜阴性标注、波形质量终审或与实际训练集的受试者独立性。**94 是历史标记行数，不能当作独立临床事件数、夜数或整夜 AHI 的分子。** Bruxism 1 的 87 条历史标记中有 31 条与之前的区间重叠，合并后覆盖 56 段；没有一个未删除评分版本包含全部 87 条。[逐版本核对](nox_versions.json) · [原始时钟与信号校验](nox_manual_alignment.json) · [格式和时钟依据](nox_clock_references.json)

鼻压原生采样为 200 Hz，胸腹带各 20 Hz，血氧约 3 Hz。Adult Bruxism 2 的血氧起点比该目录最早的波形晚约 44 分 37 秒，中间另有 53.41 秒的块间空档。这个目录只见自动呼吸标记。Adult Apneic + Flow Limitation 的鼻压文件含两段采样，中间相隔 67,648 秒。按采样块保留空档；不能将两次采集拼成一段连续的整夜输入。现有目录名没有提供可核实的同夜热敏通道。

### 复算

以下脚本只发布源站入口、汇总及散列。四通道与评分数据库从厂商链接读取。[厂商目录](https://support.noxmedical.com/hc/en-us/sections/201822583-PG-Demonstration-Recordings) · [厂商使用条件](https://noxmedical.com/legal-disclaimer/)

```sh
python read_legacy_nox.py current_inventory.json
python compare_nox.py current_inventory.json ../round071/nox_archives.json
python read_legacy_nox_events.py current_inventory.json current_alignment.json
```
