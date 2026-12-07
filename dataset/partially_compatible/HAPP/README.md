# HAPP — High-Altitude Pilot Physiological Monitoring Dataset

<!-- task-usability-current -->
**用途排查（2026-12-07）：其他模态/监护时序：辅助研究或读取诊断。**

20人发布版1Hz监护参数的缺测/格式分析；作者已填充，RR不是呼吸波形，无原始采集故障真值。

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

**部分符合：固定0609b、0626b、0728b三条先核，再取得全部20人的20个公开参数CSV，44.05小时。呼吸率不是呼吸波形，不能填入气流通道。**

[官方Figshare](https://doi.org/10.6084/m9.figshare.29947679.v1) · [论文](https://doi.org/10.1038/s41597-025-06508-1)。Chunyang Jia、Meng Yang、Chuangang Zhao等开展低压舱飞行模拟任务。论文报告招募30名健康男性，仅20人的有效记录入库；没有取得另外10人的原件，不能把他们计入。

作者使用TE-4000监护系统与Yanpai9500指夹模块，以及面罩内气体监测，生理参数1Hz。官方发布版在有接触缺失时使用前向填充，原始故障点掩码未发布。HAPP与Harespod是不同论文和发布集合，不能把相互引用当作同一数据版本；目前也没有完成二者人员级重叠排除。

| 项目 | 实际核查 |
|---|---|
| 字段 | 高度、时分秒、SpO2、心率、呼吸率、O2/N2/CO2/其他气体浓度；缺少呼吸、独立胸腹及气流波形 |
| 时间 | 每条6220–10436行，时分秒连续增加1秒，20条无逆序/存储间隙；上午小时允许单个数字。原字符串保留，不推造日期或时区 |
| 完整性 | 20个完整文件与官方MD5一致，并保存SHA256；两种解析的全部8个数值参数及时间一致，数值均有限 |
| 血氧范围 | 70–100%；连续存储时轴不能证明原始采集无掉线，因为作者已填补缺失 |
| 标签 | 高度与气体环境参数，不是人工apnea/hypopnea起止或睡眠分期 |
| 去重 | 20条完整数值数组无精确重复；固定三条属于这20条，未另计。尚未完成跨库裁剪、人员及训练集去重 |
| 许可 | Figshare许可字段为空，原件只保留在研究缓存；不以论文许可替代数据再分发许可 |

可用于不同氧环境下血氧数值及参数分布研究，不能认证原始掉线机制或直接用于当前四通道TimeBase。严格训练夜、临床监督窗口、新推理均为0。

```python
from dataset.scripts.happ_release_reader import read_happ
r = read_happ('0609b.csv')
# parameters['Respiratory rate']为呼吸率；不把它重命名成气流。
```

[本地原件清单](ORIGINALS_LOCAL_ONLY.json) · [20条审计](../../catalog/two_tier/round021/HAPP_native_audit.json) · [固定三条证据](../../catalog/two_tier/round021/HAPP_fixed_pilot_audit.json) · [读取器](../../scripts/happ_release_reader.py) · [来源身份](metadata.json)
