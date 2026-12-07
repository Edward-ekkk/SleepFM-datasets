# Millimeter-wave vital sensing with clinical reference — VS dataset

**部分符合：固定抽取 3 人的静息与主动屏气条件，共 6 组配对记录、12 个 MAT，以及作者说明和参数工作簿；原件完整性、数值和读取器已核。**

[CORA 官方发布](https://doi.org/10.34810/DATA2962)，版本 1.3，CC0；Ruochen Wu、Laura Miró、Albert Aguasca 等，UPC / Hospital Germans Trias i Pujol。作者 [VS_DATASET](https://github.com/Rc-W024/VS_DATASET) 和早期 DOI 10.21227/wq68-sv85 指向相同来源，不重复计为新队列。

| 项目 | 实际取得和核查 |
|---|---|
| 全库和抽样 | 作者称 24 名健康人，由临床人员按静息和屏气协议采集；按 ID 排序首/中/末 VS01、VS13、VS24 |
| 雷达 | 自研 120 GHz FMCW；发布的 VitalSig 是胸部位移处理结果 mm，每条 40000 点，333.333 Hz；不是原始 ADC 回波 |
| 参考波形 | Mindray ECG 三导联 500 Hz、respiration 256 Hz、pleth 60 Hz；保留原始幅值，未按猜测缩放 |
| 时间轴 | 雷达有实际 t_frame（0.003–120 秒）；参考按作者 PlotVS.m 用 1/fs 到 N/fs 的名义时间，没有逐点时戳，跨设备偏移未独立认证 |
| 长度差异 | VS24_Resting 的 respiration 为 30600 点，即 119.53125 秒；其余五条呼吸均 30720 点、120 秒，不补齐尾部 |
| 数字指标 | HR 和 RR 是监护仪估值；BPS/BPM/BPD 是收缩压/平均压/舒张压，BPM 不是心率 |
| 单位缺项 | 作者工作簿称 ECG 为 mV、pleth 为 %；实测 ECG 幅值达数百且 pleth 有负数，物理标定未独立核验；pleth 不能当作 SpO2 |
| 标签 | Apnea 仅实验条件名，没有人工事件起止或睡眠分期；不能拿整段当临床阳性窗口 |

全部下载文件通过官方 MD5，原参数工作簿按 format=original 取得，和服务端转换的 tab 文件大小不同。六组完整数组无精确重复；参考波形与直接 MAT 读取逐点一致。原件可以支持雷达与参考波形研究，不能直接输入当前四通道 TimeBase；未核独立胸/腹带、实测气流和连续 SpO2。

本库获得 3 人、6 个短条件片段；不计整夜 PSG、人工事件监督窗口或新增严格训练夜。没有完成跨来源/完整训练集去重，也没有运行模型。

## 文件与读取

[原件清单及 SHA256](PAYLOADS.json)，data/ 保留作者参与者目录、README.txt 和 Subject Information.xlsx。

```python
from dataset.scripts.mmw_reference_native_reader import read_mmw_reference_pair
r = read_mmw_reference_pair(
    'dataset/partially_compatible/DC-99f0ff27f77f/data/VS01/VS01_Apnea.mat',
    'dataset/partially_compatible/DC-99f0ff27f77f/data/VS01/VS01_Apnea_Mindray.mat')
# 各路保留自身时轴、长度和幅值，不强制对齐。
```

[逐条审计](../../catalog/two_tier/round013/MMW_REFERENCE_native_audit.json) · [读取器](../../scripts/mmw_reference_native_reader.py) · [作者时间构造依据](../../catalog/two_tier/round013/MMW_author_plot_evidence.json) · [来源身份](metadata.json)

[2026年作者来源关联核查](../../catalog/two_tier/round029/VITALSENSE_SOURCE_IDENTITY.json)：论文DOI、IEEE入口与CORA为同一健康队列；新临床队列仍未发布。
