# AGH RGB / ToF respiratory recordings — 全部24会话

## 原件下载

[RGB 会话配套胸带参考 CSV](<https://agh.rodbuk.pl/api/access/datafile/18590>)

12 人、24 个会话，提供胸带以及 RGB 光流和 ToF 相机的数值导出；屏息标签由实验流程派生，缺整夜四通道与人工睡眠事件。

[对应 ToF 会话胸带 CSV](<https://agh.rodbuk.pl/api/access/datafile/18577>) · [发布方说明](<https://agh.rodbuk.pl/dataset.xhtml?persistentId=doi:10.58032/AGH/EGVPXQ>) · [项目文件清单或核查记录](<PAYLOADS.json>)

<!-- task-usability-current -->
**用途排查（2026-12-07）：其他模态/监护时序：辅助研究或读取诊断。**

按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：完整24会话/12人胸带与相机导出已核；派生屏息标注，无目标四路/人工睡眠事件，跨设备对齐未认证

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

**部分符合：12名成人、每人RGB和ToF各一次，共24次会话；72个信号CSV和5份说明/清单已全部取得并核查。主动屏息与算法标注不能当成人工睡眠事件，尚不能直接用于当前TimeBase监督训练。**

[AGH官方数据](https://doi.org/10.58032/AGH/EGVPXQ)，Molina Arias、Jasiówka、Ciężarek、Zyznawska，2026年发布。Neurobit Optima+ 4 BLE压阻胸带作为参考，MaixSense A075V记录RGB或ToF胸部运动。两种相机模式在不同会话采集；RGB的三种光流算法属于同一会话，不能增加记录或人员数。

先固定数字人员编号、模态顺序中的首/下中位/末三次会话S01-rgb、S06-tof、S12-tof，原值读取通过后扩展到完整发布。所有77份文件匹配官方MD5并保存SHA256；72个信号CSV的全部数值与独立CSV解析一致。

| 核查项 | 全量结果 |
|---|---|
| 胸带 | 原始电阻Resistance_kOhm、发布者滤波列、参考呼吸率；15.625Hz，Time_s从首样本起计。0.064秒轴完全规则，不据此宣称已检验硬件采样抖动 |
| 记录长度 | 胸带首末跨度278.464–376.768秒；24会话N×0.064秒合计7,660.544秒，约2.128小时，是原样本支持时长，不是质量合格或监督时长 |
| 相机 | RGB为三种算法计算的光流，不是视频原帧；ToF包含Distance_mm及滤波距离。原视频和图像未公开 |
| 相机时钟 | 保留TimeUnix_s和Elapsed_s；单次跨度约241.685–248.958秒，最大相邻间隔0.164秒，不能强制固定采样率 |
| 数值与去重 | 全部数值有限；完整数值表和同名原始信号列的整体哈希无精确重复。没有做裁剪/错位匹配、完整训练集或跨库人员去重 |
| 算法版本 | 同一次RGB会话三文件行数一致，但Unix时间可能差约1ms；保留各自时间，不据此增加会话，也不把同行自动认定为已认证同一帧 |
| 跨设备对齐 | 胸带相对轴和相机Unix轴不同；session_start无时区标记，长度也不同。未验证偏移，不能把两路起点直接对齐或跨设备套用屏息标签 |
| 标签 | 作者把主动屏息期间参考RR设为0，再用最长零段等规则重建协议阶段；IsApnea是设备自动输出，二者均非人工临床呼吸事件 |
| 标签端点 | 全24个屏息阶段的起止等于最长零RR段首、末样本时间。末点与半开区间右边界相差一个0.064秒采样；原值保留，不擅自改标签 |
| 缺项 | 无目标气流、独立腹带和SpO2，无人工睡眠分期与临床事件；不能计算整夜AHI ACC |

可用于胸带/深度传感器读取、呼吸运动及主动屏息研究。临床监督窗口不适用，严格准入、旧1475条修复和新TimeBase推理均为0。24会话、12人、72信号文件分别统计；不是72个独立sample。

```python
from dataset.scripts.agh_native_reader import read_signal, read_protocol
b = read_signal('data/RR_Belt_S06_Tof_20260505.csv')
c = read_signal('data/RR_Tof_S06_20260505.csv')
p = read_protocol('data/03_protocol-phases.csv', 'S06', 'tof')
# b和c保留各自时钟；p仅为胸带轴上的派生协议阶段。
```

原件按[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)保留，内容未改；上述作者、数据DOI及作者[原说明](data/00_readme.txt)共同提供归属信息。[原件清单](PAYLOADS.json) · [完整审计](../../catalog/two_tier/round029/AGH_full_native_audit.json) · [先行三会话审计](../../catalog/two_tier/round029/AGH_pilot_native_audit.json) · [读取器](../../scripts/agh_native_reader.py) · [来源身份](metadata.json)

[公开原件回读](../../catalog/two_tier/round029/PUBLIC_BODY_READBACK.json)：固定提交b0b55f5f的首、中、末会话三份完整代表文件通过SHA256核查。
