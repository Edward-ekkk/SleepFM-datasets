# SONATA — paired medical and wearable device exports

## 原件下载

[SONATA.zip 音乐诱发生理数据](<https://zenodo.org/records/22641079/files/SONATA.zip?download=1>)

音乐条件下的多模态生理导出，已核 3 个参与者与曲目组合的 33 份 CSV。500 Hz 为作者重采样。没有整夜睡眠事件。 作者完整 ZIP 为 2,369,336,482 字节。官网直链与 API 均实际返回一致 ZIP 文件头。

[作者 API 备用下载](<https://zenodo.org/api/records/22641079/files/SONATA.zip/content?download=1>) · [已核对的呼吸 CSV 样例（1.25 MB 项目镜像）](<https://media.githubusercontent.com/media/Edward-ekkk/SleepFM-datasets/dc4f39130812850844a321ed7dcb3de301f90a40/dataset/partially_compatible/DC-6de02f22ce1c/data/1/Song1/Medicom/RESP_medicom_1_S1.csv>) · [发布方说明](<https://zenodo.org/records/22641079>) · [项目文件清单或核查记录](<PAYLOADS.json>)

<!-- task-usability-current -->
**用途排查（2026-12-07）：其他模态/监护时序：辅助研究或读取诊断。**

按已核原件开展部分模态读取、信号或采集条件诊断；具体参考/时钟限制：3 个固定人/曲目导出、33 个 CSV 已核；500 Hz 为作者重采样，PPG 缺失不等于硬件故障真值

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

**部分符合：固定抽取 3 个参与者/曲目、33 个配对信号 CSV 和 1 个参与者表；均为作者处理后的导出，不能直接用于当前 TimeBase 事件监督。**

[Zenodo 原始发布](https://zenodo.org/records/22641079)，DOI 10.5281/zenodo.22641079，v1.0，CC-BY-4.0。Alexia Suárez-Pérez、Pedro Álvarez、Raquel Bailón，Universidad de Zaragoza 等机构。

| 项目 | 采集与核查 |
|---|---|
| 全库背景 | 50 名健康成人、8 段情绪音乐任务；压缩目录实际有 400 个呼吸文件，不能说全库已经下载 |
| 固定抽样 | 按原 ID 数值和曲目排序，取首/中/末呼吸文件，再取同段全部设备；实际为 1/Song1、27/Song1、51/Song8，ID 不强行重编号 |
| 本次模态 | 每段 11 文件，含胸带呼吸、ECG、不同部位 PPG、EDA 和温度；Medicom、Empatica、Maxim、Polar 配对 |
| 呼吸传感器 | Medicom MTD ENCEPHALAN-EEGR-19/26 胸带，硬件 250 Hz；没有气流、SpO2、独立腹带 |
| 采样差异 | 原硬件 Medicom 250、Empatica 64、Maxim 256、Polar 55 Hz；作者统一 PCHIP 插值为 500 Hz，不能称为原生 500 Hz |
| 实际数组 | 33 个 CSV 均 60000 行、时间/数值两列，时间 0–119.998 秒；每段 11 路的发布时刻完全相同，时差约 0.002 秒 |
| 缺失 | 5 个 PPG 导出含非有限值，比例约 7.358%–20.833%；保留 NaN，不填零，不混成阴性事件 |

官方说明 PPG 已滤波并按作者算法剔除伪迹；这些导出适合研究处理后设备差异及缺失输入，不能据此认定原始设备真实掉线/削顶。发布时轴相同也不证明原始硬件零漂移。只有算法处理后的数值，没有人工睡眠呼吸事件或原始硬件波形。

## 获取、去重与计数

没有下载整个 2.37 GB ZIP。HTTP Range 支持完整成员获取，但站点不提供 ETag；本次以固定 Zenodo 版本、前后文件 ID/体积/官方 checksum 不变和全部所选成员 CRC 为依据，并保存逐文件 SHA256。**整包 MD5 未验证。** 初次工具将“缺 ETag”报成 entity changed，后续诊断已澄清，未观察到实际文件变化。

同一人/曲目的 11 个模态只算一组处理后导出。精确数值重复结果见审计；原生独立硬件记录新增、严格训练夜和临床监督窗口均为 0，完整训练集去重未完成。参与者工作簿仅完成容器 CRC，本轮没有把其每个临床字段宣称为已核。未运行 TimeBase。

## 文件与读取

所选完整文件在 data/，保留作者层级，Git LFS 保存内容。[清单与哈希](PAYLOADS.json)。

```python
from dataset.scripts.sonata_native_reader import read_sonata_csv
r = read_sonata_csv('dataset/partially_compatible/DC-6de02f22ce1c/data/1/Song1/Medicom/RESP_medicom_1_S1.csv')
# hardware_sampling_hz = 250；published_resampled_hz = 500。
# published_time_seconds 和缺失值原样返回。
```

[固定抽样](../../catalog/two_tier/round010/SONATA_pilot_selection.json) · [逐文件/配对审计](../../catalog/two_tier/round010/SONATA_native_audit.json) · [官方方法快照](../../catalog/two_tier/round010/SONATA_primary_page.html) · [来源身份](metadata.json)
