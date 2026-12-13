# TexHype — textile respiration sensor originals

## 原件下载

[作者 GitLab 数据包（ZIP）](<https://git.silicon-austria.com/api/v4/projects/701/repository/files/TexHype_Dataset_Final.zip/raw?ref=9ae19cc3a2fba6ccd9385b39fb8a1b7a8961eaa3>)

含 5 人的 10 份坐姿及站姿呼吸带记录。保留作者原始设备时钟。

[发布方说明](<https://git.silicon-austria.com/ELS/texhype_respiratory_rate_dataset>)

<!-- task-usability-current -->
**用途排查（2026-12-07）：其他模态/监护时序：辅助研究或读取诊断。**

10条原件中8条时钟可读、2条HOLD；可做纺织呼吸带和按钮标记诊断，79派生窗不计原始记录。

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

**部分符合：完整作者原件包已公开归档，5个参与者目录、10条坐姿/站姿记录。8条可以按原始时钟读取，2条存在未解决的时间格式问题；没有模型完整四路或临床呼吸事件。**

[作者机构 GitLab](https://git.silicon-austria.com/ELS/texhype_respiratory_rate_dataset) · [论文](https://doi.org/10.3390/electronics15081646) · [许可与引用](NOTICE.md)。Kenneth Egwu 等用胸部纺织应变传感器记录呼吸，受试者按按钮标记吸气峰。作者明确 CC-BY-4.0，原ZIP约1MB，固定到提交9ae19cc3a2fba6ccd9385b39fb8a1b7a8961eaa3。

| 核查项目 | 实际结果 |
|---|---|
| 完整性 | GitLab给出的SHA256、Git blob哈希和全部ZIP成员CRC均通过 |
| 原始格式 | ADC.TXT为数值与HH:MM:SS.mmm时间，Button.TXT保留按钮时间及原始空字符；包内实际目录不同于README概述 |
| 8条可解析记录 | 来自Subject1–4，单条约314–317秒；时间步长99–101ms，未发现超过150ms的间隔；首个ADC零值保留，不自动删除 |
| 2条待处理 | Subject0两种姿势在3303行开始出现多条记录粘连和“.1000”时间表示，分别42/41个异常行；读取器明确报错，不猜测修复或直接丢掉这些行 |
| 标签 | 按钮是参与者吸气峰标记，存在重复时间及不足0.5秒的相邻按压；不自动去抖，也不转换为apnea/hypopnea |
| 派生文件 | 已解析8条配套CSV共79行，每行300点+BPM；是约30秒的派生片段，不能重复计原始记录，尚未建立逐片段到原始时钟的对应关系 |
| 派生异常 | Subject1/Standing派生值约−470.92至330.58，未符合README所述0–1范围；保留该差异，不重新归一化掩盖 |
| 编号冲突 | Subject3目录的CSV名写Subject4，Subject4目录写Subject5；按原目录记录且显式标记，不额外生成参与者 |

8条成功解析记录的数值序列无精确重复；作者清理后的ADC文件在这8条上与原始值、时钟一致。原件已保留，但人员身份、派生窗口映射、跨来源及完整训练集去重仍未完成。

可用于纺织呼吸带采集、按钮标注噪声和读取异常研究。血氧、气流、独立胸腹四路、睡眠分期及临床事件缺失；新增严格训练夜、事件监督窗口及模型实验均为0。

```python
from dataset.scripts.texhype_native_reader import read_texhype_native
r = read_texhype_native('TexHype_Dataset_Final.zip', 'TexHype_Dataset_Final/Subject1/Sitting')
# 保留ADC计数和实际时钟；Subject0异常行会报错，不能静默进入训练。
```

[原件清单](PAYLOADS.json) · [逐记录检查及待处理项](../../catalog/two_tier/round017/TEXHYPE_native_audit.json) · [读取器](../../scripts/texhype_native_reader.py) · [来源身份](metadata.json)
