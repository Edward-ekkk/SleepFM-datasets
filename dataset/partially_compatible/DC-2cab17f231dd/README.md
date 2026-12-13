# RespDB 放疗胸壁运动数据库

## 原件下载

[open_access_rpm_signals_master.db 原始 SQLite 库](<https://www.fdr.uni-hamburg.de/api/files/08963015-66ee-428d-aa88-beda0869e74b/open_access_rpm_signals_master.db>)

2,511 条放疗胸壁运动记录，可用于研究单一呼吸运动信号。缺睡眠 PSG 四通道及人工呼吸事件。

[发布方说明](<https://www.fdr.uni-hamburg.de/record/17691>) · [项目文件清单或核查记录](<ORIGINALS_SOURCE_DOWNLOAD.json>)

## 下载与恢复

本次归档包含包含全部 2,511 条放疗胸壁运动记录的 SQLite 原件。文件名、字节数、SHA-256 和逐文件下载地址见[恢复清单](ORIGINALS_SOURCE_DOWNLOAD.json)。[GitHub Release](https://github.com/Edward-ekkk/SleepFM-datasets/releases/tag/originals-20261210-01)

在仓库根目录运行以下命令可将文件恢复到该来源的 `data/`。脚本逐文件核对大小和 SHA-256；GitHub 下载失败时会重试清单中的作者地址。

```shell
python dataset/scripts/fetch_source_originals.py dataset/partially_compatible/DC-2cab17f231dd --prefer-github
```

**部分符合。** 本地已从汉堡大学取得完整 SQLite 原件，并读取全部 2,511 条记录。该来源适合研究胸壁运动和采样时钟。Varian RPM 红外相机跟踪胸壁标记块，记录单轴位移、时间和照射束状态。患者在 4D CT、CBCT 或放疗剂量递送期间自由呼吸。四路睡眠 PSG 输入与人工呼吸暂停或低通气事件标注均缺失，新增 TimeBase 事件监督记录为 0。[汉堡大学数据发布](https://doi.org/10.25592/uhhfdm.17691) · [原始研究](https://doi.org/10.1002/mp.17038)

| 库内采集条件 | 记录数 | 由已保存时间戳估算的采样率 | 实测时钟情况 |
|---|---:|---:|---|
| 4D CT | 482 | 25 Hz | 125 条有超过本记录正步长中位数 1.5 倍的时间间隔 |
| CBCT | 251 | 15 Hz | 作者 README 给出 66 Hz，发布序列均约为 15 Hz，形成原因待核 |
| 剂量递送（LINAC） | 1,778 | 约 66.67 Hz | 389 条出现重复时间戳，未见倒序 |

共核验 **418 个库内人员 ID、19,488,229 个采样点**。官方 README 给出 2,510 条、419 人，数据库文件内实际读出 2,511 条、418 个 ID。2,510 条有作者划分，另有 1 条未分配且未标损。按作者客户端再排除 `is_corrupted=1` 后得到 2,502 条、416 人，训练、验证、测试分别为 1,262、514、726 条，三个集合的人员 ID 互不重复。库内八条作者标损记录对应八个 ID，原说明写的是三人，其中七人还有其他通过记录。编号 2125 的标损记录有 19 个重复时间戳，数据库没有提供逐条损坏原因。[作者原说明](documentation/source_README.md) · [作者查询代码](https://github.com/IPMI-ICNS-UKE/respiratory-signal-database/blob/main/resp_db/client.py)

完整记录之间没有发现字节完全相同的位移数组或时间、位移、束状态组合。裁剪副本、跨队列患者重合及临床睡眠表现仍未评估。[逐记录指标](../../catalog/two_tier/round033/RESPDB_record_metrics.jsonl) · [原生读取与拆分核查](../../catalog/two_tier/round033/RESPDB_native_audit.json)

原数据库为 613,515,264 字节，官方 MD5 和本地 SHA-256 已核验。汉堡大学提供原始数据库，GitHub Release 提供同一文件。发布平台元数据列 CC BY 4.0，作者 README 同时链接 MIT，两项来源说明均予保留。[下载原数据库](https://www.fdr.uni-hamburg.de/api/files/08963015-66ee-428d-aa88-beda0869e74b/open_access_rpm_signals_master.db) · [文件大小、SHA-256 与官方 MD5](ORIGINALS_SOURCE_DOWNLOAD.json)

在仓库根目录运行以下命令，把官方下载的数据库路径传给脚本。依赖为 Python 3.11 或更高版本及 NumPy。全库命令可指定单独输出目录。

```shell
python dataset/scripts/audit_respdb.py /path/to/open_access_rpm_signals_master.db --out /path/to/audit
```

也可以从 Python 中按整数信号 ID 读一条原始记录。

```python
from dataset.scripts.respdb_rpm_reader import read_respdb_signal

trace = read_respdb_signal("/path/to/open_access_rpm_signals_master.db", 1)
time_s, displacement, beam = trace["time"], trace["amplitude"], trace["beam_on"]
```

读取器使用只读 SQLite，检查两种已核实的序列化布局后直接取数值缓冲区。遇到其他布局会报错。返回发布版的样本值及索引，保留重复时间戳。原论文客户端另外提供束开启区间裁剪、重采样和基线平移，选择这些处理会改变输入。[读取器](../../scripts/respdb_rpm_reader.py) · [全库复核程序](../../scripts/audit_respdb.py)
