# Sleep PPG43：儿童 PPG 与口鼻压力片段

## 原件下载

[下载 sleepData.mat](<https://ndownloader.figshare.com/files/12209393>)

作者 MAT 含 43 个儿童片段及伪影标记，适合儿童 PPG 信号质量研究。

[发布方原始记录（可能需要浏览器打开）](<https://figshare.com/articles/dataset/sleepData_mat/6683807>)

<!-- task-usability-current -->
**用途排查（2026-12-07）：其他模态/监护时序：辅助研究或读取诊断。**

按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：43 个已持有儿童原始片段恢复；混合 artifact 不能作为暂停事件或纯采集故障真值

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

**部分符合：此前已取得的原始 MAT 已恢复到本库，43 个片段全部读取；这是原件恢复，不是新增 43 个成人睡眠夜。**

[Figshare 原始来源](https://doi.org/10.6084/m9.figshare.6683807.v2) · [论文](https://www.frontiersin.org/journals/physiology/articles/10.3389/fphys.2018.00948/full)。发布者 Parastoo Dehkordi。原始采集时保存的官方元数据为 CC-BY-4.0；当前 API 许可字段为空。本库复用已经持有、哈希相同的许可副本，保存[原始许可证据](../../catalog/two_tier/round005/SLEEP43_original_acquisition_provenance.json)，不将当前空字段描述为新授权。

论文报告 BC Children's Hospital 的 43 名儿童接受睡眠检查，使用 Embla Sandman S4500 PSG，并有额外 Phone Oximeter 采集。公开文件是选出的 PPG 与口鼻压力数组，未包含完整 PSG。原始研究采样设置与发布数组的采样率不同，读取器采用文件中的 10 Hz。

| 项目 | 文件核查结果 |
|---|---|
| 原件 | sleepData.mat，12,258,769 字节；发布 MD5 与本地 SHA256 核对通过 |
| 片段 | subject1–subject43；每段两路各 12,600 点，文件 fs=10 Hz，数组跨度 1,260 秒（21 分钟） |
| 描述差异 | 论文称约 20 分钟；保留实际数组和原采样率，不静默裁成 20 分钟 |
| 缺少输入 | 没有公开实测 SpO2、胸带、腹带，不能直接填入 TimeBase 四路输入 |
| 标签 | 有 PPG SQI、气流 artifact、呼吸频率参考；没有可区分的 apnea/hypopnea 起止真值 |
| artifact 的含义 | 论文把暂停、低通气也列入气流 artifact；18 个片段包含此标记，不能将它当成纯粹掉线标签或独立呼吸事件标签 |
| 窗口参考 | 每段 winRR 有 40 个值，但未核清逐值时间轴，读取器不补造窗口时间 |
| 去重 | 43 组完整 PPG+气流数组未发现完全相同；未完成完整训练集及局部重叠核查 |
| 准入 | 儿童短片段、缺通道与事件真值；新增严格训练夜、事件监督窗口均为 0 |

## 原件和读取

`data/sleepData.mat` 通过 Git LFS 保存实际文件；[文件清单](PAYLOADS.json)。适合 PPG/压力呼吸信息与信号质量的辅助研究；不能直接据此计算整夜 AHI。

```python
from dataset.scripts.sleep_ppg43_native_reader import read_sleep_ppg43
r = read_sleep_ppg43('dataset/partially_compatible/SLEEP_PPG43/data/sleepData.mat', 'subject1')
# 原始 artifact 保存在 airflow_mixed_artifact_mask；apnea_event_truth 为 None。
```

[43 段逐条核查](../../catalog/two_tier/round005/SLEEP43_native_audit.json) · [读取器](../../scripts/sleep_ppg43_native_reader.py) · [返回目录](../README.md)
