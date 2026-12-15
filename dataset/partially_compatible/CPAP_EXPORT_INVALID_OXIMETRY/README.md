# CPAP 治疗导出与无效血氧样例

## 原件下载

[气流和压力 EDF](<https://raw.githubusercontent.com/nicholasohjj/cpap/f48ce57eba20854f6800a63733356095fd348338/public/sample-data/20260712/20260713_005316_BRP.edf>) · [漏气及设备参数 EDF](<https://raw.githubusercontent.com/nicholasohjj/cpap/f48ce57eba20854f6800a63733356095fd348338/public/sample-data/20260712/20260713_005317_PLD.edf>) · [血氧和脉搏 EDF](<https://raw.githubusercontent.com/nicholasohjj/cpap/f48ce57eba20854f6800a63733356095fd348338/public/sample-data/20260712/20260713_005317_SAD.edf>) · [设备事件 EDF](<https://raw.githubusercontent.com/nicholasohjj/cpap/f48ce57eba20854f6800a63733356095fd348338/public/sample-data/20260712/20260713_005314_EVE.edf>) · [配套注释 EDF](<https://raw.githubusercontent.com/nicholasohjj/cpap/f48ce57eba20854f6800a63733356095fd348338/public/sample-data/20260712/20260713_005314_CSL.edf>)

项目的单次治疗导出样例包含 5 个 EDF 和 5 个 CRC 配套文件。气流和压力为 25 Hz，记录标称时长 4 小时 54 分。血氧标签存在，但 17,640 个样点均为同一个无效值，落在 (0, 100] 的样点为 0。文件无法说明是未连接探头还是采集故障。

## 时间与重复核对

5 个 EDF 的头部起点都比各自文件名晚 1 秒，不同文件的开始时间也有差异。读取时保留头部时间。与第 84 批治疗导出逐文件比对，10 份文件均无完全一致的 SHA-256。不能据此确认人员独立性。没有把样例当成临床整夜或真实掉线事件。

2026-12-15 从项目固定版本读取。未确认设备型号、原始采集方式或样例是否为合成数据。原件保留在原作者仓库，使用须遵循发布方条件。[复核脚本](../../catalog/two_tier/round086/check_edf.py)

## 实验用途

**部分符合。** 适合测试无效血氧识别。缺少胸带、腹带和有效血氧，5 条中枢性暂停为设备标记，未证实有人工复核。 本次新增严格准入 0 夜。

[发布方说明](<https://github.com/nicholasohjj/cpap/tree/f48ce57eba20854f6800a63733356095fd348338/public/sample-data/20260712/>) · [核查证据与开放范围](<../../catalog/two_tier/round086/cpap.json>) · [本批汇总](../../catalog/two_tier/round086/README.md) · [返回来源目录](../README.md)
