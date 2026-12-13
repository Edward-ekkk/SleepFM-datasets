# CapnoBase IEEE TBME Respiratory Rate Benchmark

## 原件下载

[0009_8min.mat 原始 8 分钟病例](<https://borealisdata.ca/api/access/datafile/141719>)

42 个 8 分钟病例有二氧化碳、心电、脉搏波及呼吸率参考。部分标注有固定偏移或重复吸气。未提供四通道睡眠事件。

[发布方说明](<https://borealisdata.ca/citation?persistentId=doi:10.5683/SP2/NLB8IT>) · [项目文件清单或核查记录](<../../catalog/two_tier/round006/CAPNOBASE_download_manifest.json>)

<!-- task-usability-current -->
**用途排查（2026-12-07）：其他模态/监护时序：辅助研究或读取诊断。**

按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：42 例全量原件已核；参考轴偏移，0133 重复吸气及 5 个无穷大 RR，原件再托管待核

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

**部分符合：全部 42 个原始病例已下载并读取；参考时间轴存在固定偏移，一例还有重复吸气标注和无穷大 RR 参考。**

[Borealis 官方来源](https://doi.org/10.5683/SP2/NLB8IT)。发布者 Walter Karlen、J. Mark Ansermino、Guy A. Dumont。该来源是麻醉监护中的 CO2、ECG、PPG 呼吸频率基准，包含儿童与成人，不是整夜睡眠暂停数据库。

原站无需申请可下载，采用自定义使用条款；[官方条款与文件清单快照](../../catalog/two_tier/round005/CAPNOBASE_RR_source_manifest.json)允许研究、比较和结果验证，禁止尝试识别受试者。捕获条款未明确授予本库原件再托管权，因此原件保存在本地研究缓存，GitHub 提供读取代码、核查结果及官方直链；不声称原件已经上传本库。

| 项目 | 42 份原件核查结果 |
|---|---|
| 获取范围 | 先固定核查 3 例，再取得余下 39 例；官方 42 个 `_8min.mat` 全部下载、MD5 核对并读取 |
| 波形 | CO2、ECG、pleth 各 144,001 点，300 Hz，末样本时间 480 秒；保留首尾端点 |
| 标签 | 吸气/呼气位置、心搏位置、部分伪影位置；无睡眠分期或暂停/低通气事件真值 |
| 空数组 | MATLAB_empty 数组正确解为空，不能把内部 [0,0] 表示当成两个有效标注 |
| 时间疑点 | 全部 42 例发布 RR 横轴等于后一个吸气样本位置/300 + 16 秒，部分超出末样本；RR 数值与吸气间距计算一致 |
| 解释范围 | 16 秒是测得的数值关系，不等于已解释的生理延迟；不自动平移，样本索引起点仍待核 |
| 额外标签问题 | 0133_8min 有 5 个重复吸气间距，发布 RR 对应 5 个无穷大值；原值保留，不填成正常参考 |
| 去重 | 42 例整组波形未发现完全相同；完整训练集去重未完成 |
| 四通道/准入 | CO2 不能补足气流、SpO2、胸腹四路；新增严格训练夜、事件监督窗口均为 0 |

## 下载和读取

[已下载文件与官方链接](../../catalog/two_tier/round006/CAPNOBASE_download_manifest.json)记录每个文件发布 MD5 核对与 SHA256。将官方 MAT 下载至自己的研究目录后：

```python
from dataset.scripts.capnobase_native_reader import read_capnobase
r = read_capnobase('your_research_cache/0009_8min.mat')
# reference_series 保留发布横轴；不自动减去 16 秒，不制造暂停标签。
```

同站另一条目“8-minute (long)”出现重合病例编号。不同 DOI、不同文件 MD5 均不能证明人员独立，不将这两条目直接累加为独立队列。这里只核对原站去标识化发布编号，不作个人身份识别。

[逐例原件核查](../../catalog/two_tier/round006/CAPNOBASE_native_audit.json) · [来源版本对照](../../catalog/two_tier/round005/CAPNOBASE_long_vs_RR_identity.json) · [读取器](../../scripts/capnobase_native_reader.py) · [返回目录](../README.md)
