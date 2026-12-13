# OSV — Pattern Analysis of Oxygen Saturation Variability

## 原件下载

[010217A.dat 发布版血氧序列](<https://physionet.org/files/osv/1.0.0/010217A.dat>)

36条健康成人静坐的1 Hz 血氧，WFDB 和文本为同一记录的两种编码；已降采样并作伪迹处理，缺逐点替换掩码、原始呼吸波形及夜间事件。

[对应 WFDB 头](<https://physionet.org/files/osv/1.0.0/010217A.hea>) · [发布方说明](<https://physionet.org/content/osv/1.0.0/>) · [项目文件清单或核查记录](<PAYLOADS.json>)

<!-- task-usability-current -->
**用途排查（2026-12-07）：其他模态/监护时序：辅助研究或读取诊断。**

按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：36条发布版SpO2全点已核；8条原始文本含230个>100%点，无呼吸波形及临床事件

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

**部分符合：36名参与者的36条公开血氧记录已完整取得并逐点核查，约36.079小时。只有SpO2发布波形；WFDB和ASCII为同一记录的格式副本，不计成72条。**

[PhysioNet原始来源](https://physionet.org/content/osv/1.0.0/) · [原始论文](https://doi.org/10.3389/fphys.2017.00555) · [许可与引用](NOTICE.md)。Amar S. Bhogal、Ali R. Mani，UCL。健康成年人静坐采集，原实验包含血氧、脉搏及脐部呼吸带，但此公开库仅发布降采样到1Hz的SpO2，不能从实验设备描述推断其余信号也已取得。论文说明曾替换伪迹，并剔除伪迹超过5%的记录；没有公开逐点替换掩码，不能把发布版当作原始故障真值。

| 项目 | 实际核查 |
|---|---|
| 抽样与扩展 | 固定010217A、140317A、301116B先试读，再扩展到全部36条；文件对应关系由RECORDS及participants.csv核对 |
| 原件 | 36组hea/dat/txt，另有3个索引/参与者文件，共111文件；所有具有官方SHA256条目的文件均一致 |
| 时间轴 | 3587–3648点，按头部1Hz形成名义时轴；没有独立每点采集时间戳，不能据此检验原始硬件丢帧 |
| 解码 | 独立WFDB读取器与自有读取器的全部数字值一致、物理值一致；文本与WFDB最大差约0.00015412个百分点，全部在各自一个量化步以内。不是逐值完全相同，最初半量化步检验不通过的证据保留 |
| 超范围值 | 8条原始ASCII记录共230个值超过100%，最高100.6%；WFDB亦存在，不能用量化差异解释。原因未核实，不静默截断，也不将其认证为具体设备故障 |
| 数字端点 | WFDB的整型端点可能来自文件转换缩放，不等于血氧仪真实削顶；全部36条未见WFDB缺失哨兵 |
| 去重 | 完整ASCII数值哈希无整段重复；多格式归于一条。跨来源局部重叠、人员身份及完整训练集去重未完成 |

超范围记录为080217A、080217B、121216B、210217C、230117B、250117A、250117B、300117A。可用于血氧读取、单位转换及发布数据质量研究；没有气流、胸腹波形或人工呼吸事件，不能直接训练当前四通道模型或计算临床AHI。本次严格准入、临床监督窗口和推理为0。

```python
from dataset.scripts.osv_native_reader import read_osv
r = read_osv('010217A')  # 同目录必须有.hea及.dat
# 血氧物理值和原始整数都保留；不裁掉超范围值，不补造临床标签。
```

[公开原件](PAYLOADS.json) · [36条审计](../../catalog/two_tier/round021/OSV_native_audit.json) · [初始格式差异证据](../../catalog/two_tier/round021/OSV_initial_half_LSB_check.json) · [读取器](../../scripts/osv_native_reader.py) · [来源身份](metadata.json)
