# MESA、MrOS 和 SHHS1 的气流导联与原始采样率

**MESA 的 `Flow` 是鼻压，MrOS 的 `Airflow` 是热敏。** 同样写作气流的通道，在这两个队列对应不同的采集方式。训练库的采集条件可按以下访视和通道归组。表内数值来自队列设备手册；作者的八队列工作簿另列统一处理的目标采样率。

| 队列 | 鼻压名称与原始采样率 | 热敏名称与原始采样率 | 设备依据 |
|---|---|---|---|
| MESA | `Flow`，32 Hz | `Aux_AC` 或 `Therm`，32 Hz | [MESA 设备清单](https://sleepdata.org/datasets/mesa/pages/equipment) |
| MrOS 首次睡眠访视 | `Cannula Flow`，64 Hz | `Airflow`，16 Hz | [MrOS 第一次访视](https://sleepdata.org/datasets/mros/pages/equipment-mros1.md) |
| MrOS 第二次睡眠访视 | `Cannula Flow`，64 Hz | `Airflow`，32 Hz | [MrOS 第二次访视](https://sleepdata.org/datasets/mros/pages/equipment-mros2.md) |
| SHHS1 | 该访视的标准配置中未列鼻压 | 口鼻热敏，呼吸信号 10 Hz。早期为 `Airflow`，更换探头后可见 `NEW AIR` 等别名 | [SHHS1 设备与各中心的命名差异](https://sleepdata.org/datasets/shhs/pages/08-equipment-shhs1.md) |

MrOS 两次访视的鼻导管采样率相同，热敏和胸腹努力由首次的 16 Hz 变为第二次的 32 Hz。SHHS1 更换热敏探头后，部分中心继续使用 `AIRFLOW` 名称，因此仅凭别名也不足以精确确定探头型号。现场配置和具体 EDF 仍决定逐夜可用性。这里提供采集条件依据；没有运行模型或将采样率差异归因为 ACC 下降。

### 公开材料和读取

Han 等公开的 v1.0.0 原始归档共 149,644 字节，含 6 份工作簿和配套代码，覆盖 ABC、APPLES（表头写 APPLE）、CFS、MESA、MrOS、SHHS、SOF、WSC。本次提取了 12 行原始通道别名与统一处理目标采样率。源表将热敏、鼻压、胸腹及一般气流的目标率设为 32 Hz，血氧为 1 Hz。原表中的空格保留为 null；不能据此判断该队列从未采集这一路。比如 SHHS 的氧饱和度在 `sao2` 行，单查 `spo2` 行会漏掉。胸腹带的和与血氧仪状态码分别保留为独立字段。[上游论文](https://doi.org/10.1371/journal.pone.0361116) · [未改动的作者 ZIP](../../../partially_compatible/HARMONIZED_PSG_SCHEMA_21090107/data/Harmonized-PSG-Schema-v1.0.0.zip) · [12 行完整映射](schema_channels.json)

两个名字相近的 GitHub 仓库分别有一份 60 行信号字典。与冻结的 Zenodo 版本相比，作者在 Zenodo 指向的仓库版本逐字节相同，另一版本仅第 1 行表头文字不同；59 行数据内容逐单元格相同。原件仅归档一次。归入部分符合中的适配材料，临床原始夜新增 0。[工作簿版本核对](workbook_version_checks.json) · [官方归档](https://doi.org/10.5281/zenodo.21090107)

```sh
python read_sensor_schema.py ../../../partially_compatible/HARMONIZED_PSG_SCHEMA_21090107/data/Harmonized-PSG-Schema-v1.0.0.zip schema_channels.json
```

读取代码需要 Python 和 openpyxl，并在打开工作簿前检查原始大小与发布者 MD5。
