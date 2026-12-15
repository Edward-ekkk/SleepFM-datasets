# rsleep 的鼻压四通道短段和独立 Noxturnal 事件表示例

## 原件下载

[原始两分钟 EDF](<https://raw.githubusercontent.com/boupetch/rsleep/c41da24c9a5544818a85706d7afbfab52ec01467/tests/testthat/data/subject1.edf>) · [事件表示例 1](<https://raw.githubusercontent.com/boupetch/rsleep/c41da24c9a5544818a85706d7afbfab52ec01467/tests/testthat/data/noxturnal_events_example_unicode.csv>) · [事件表示例 2](<https://raw.githubusercontent.com/boupetch/rsleep/c41da24c9a5544818a85706d7afbfab52ec01467/tests/testthat/data/noxturnal_events_example_unicode_2.csv>) · [事件表示例 3](<https://raw.githubusercontent.com/boupetch/rsleep/c41da24c9a5544818a85706d7afbfab52ec01467/tests/testthat/data/noxturnal_events_example_unicode_3.csv>)

## 采集和通道

连续 EDF+ 文件有 12 个 10 秒块。逐块时钟从 0 到 110 秒连续，无内嵌临床事件。选用 Nasal Pressure（鼻压，200 Hz）、Saturation（血氧，3 Hz）、Chest 和 Abdomen（胸腹带，各 25 Hz）。四路均有变化，在此短段均未到达文件声明的数值端点。另一路 Airflow 的单位也为 cmH2O，没有证据表明它是热敏气流。年龄、临床来源及受试者独立性未知。

## 事件表和时间轴

三份 UTF-16 文件依次包含 0、204、129 行暂停或低通气。起止字段为整秒，时长可以有小数。按完整日历时钟给起止各留一秒舍入余量，仍无任何一行落入这段 EDF。没有共同记录标识或技师评分证据。未用平移或删日期的方式拼接标签。原流程首尾各裁 15 分钟后可用监督窗口为 0。

## 读取和去重

测试文件部分电极名称含非 ASCII 字符，严格 EDF 读取器会报标签错误。[读取代码](read_example.py)按固定字节拆列，再解码列名。安装 NumPy、SciPy 和 requests，在本目录执行 `python read_example.py checked.json` 可验证来源并复算。调用 `read_example()` 得到按鼻压、血氧、胸带、腹带排序的 4 × 3840 数组，采样率 32 Hz，保留物理单位，血氧为百分数。仅作读取测试，未经整夜归一化或模型验证。

rsleep、sleepr、CRAN 的同名 EDF 和三表均已逐字节比对，12 项下载合为 4 个文件。与现有 6,675 个清单哈希无交集。未完成跨队列人员或训练集去重。只提供按提交固定的公开链接及校验，不另发原文件。使用前核对项目及样例的许可范围。

[各版本原件与校验值](sources.json) · [波形与事件结果](verification.json) · [文件去重范围](../../catalog/two_tier/round089/file_identity.json)

## 实验用途

**部分符合。** 四通道共 120 秒。三份事件表与 EDF 均无时钟重叠，不能用于事件监督。 本次新增严格准入 0 夜。

[发布方说明](<https://github.com/boupetch/rsleep/tree/c41da24c9a5544818a85706d7afbfab52ec01467/tests/testthat/data>) · [核查证据与开放范围](<../../catalog/two_tier/round089/discovery.json>) · [本批汇总](../../catalog/two_tier/round089/README.md) · [返回来源目录](../README.md)
