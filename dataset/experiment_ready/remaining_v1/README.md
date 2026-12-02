# 剩余全部已下载来源：实验准入与读取

核验日期：2026-11-30。本轮覆盖剩余 **10 个已下载来源、1,283 条记录或片段**，逐条结论见 [完整清单](inventory_records.jsonl)。这不是1,283名受试者，也不代表早期检索索引中的全部2,552个网页/仓库来源都已下载。

当前 TimeBase 新增 **49 条事件监督记录、96,114 个监督窗口**；共有 **90 条四通道信号记录、225,123 个推理窗口**。事件记录包含在90条之内。另设原生辅助读取器，辅助数据不计入当前四通道准入数。旧批次、模型、权重和训练划分保持原有版本，本轮没有训练模型。

|来源|已逐条核查|当前四导信号|当前事件监督|最终用途与限制|
|---|---:|---:|---:|---|
|OSASUD|30|30 / 76,685窗|30 / 76,685窗|卒中人群、鼻压力、原生1秒事件标签；无分期/TST|
|Robin neonatal|19|19 / 33,473窗|19 / 19,429窗|新生儿、鼻压力、作者协议时间轴；小于5秒事件保留且相交中心窗为unknown|
|Pediatric PSG|9|9 / 18,573窗|0|热敏信号；XDF标注到EDF导出时钟未证实，事件/睡眠HOLD|
|RichSleep|24|24 / 78,795窗|0|四导信号；气流传感器类型未确认，无呼吸事件真值；分期长度/起点HOLD|
|Apnea-ECG|70|8 / 17,597窗|0|8条热敏呼吸伴随记录；原生ECG/分钟标签另读，不生成10秒真值|
|MIT-BIH PSG|18|0|0|缺完整四导；17条原生分期/30秒代码可读，slp02b源头部校验和异常HOLD|
|APNIWAVE|1,011|0|0|5个雷达距离格，去掉2个完全重复别名后1,009片段；无人组ID|
|HuGCDN2014-OXI|83|0|0|RR/SpO2信号；相邻5分钟cell重叠4分钟，cell到分钟标签映射HOLD|
|GitHub wearable PPG|4|0|0|缺Flow/Thor/Abdo、硬件同步与数据许可未证实；原件不发布|
|GitHub Megawiz HST|15|0|0|缺Abdo、评分者与许可来源未证实；8个嵌入/外部容器为同信号|

“四导”仅指 `[Flow, SpO2, Thor, Abdo]`，不等于完整PSG具备EEG/EOG/EMG和可用睡眠分期。缺失通道不补零、不由其他模态合成。与MESA/MrOS相比，本批输入接口可以相容，原始带宽、气流类型、人群和事件定义仍有差异；没有声称AHI3A等价或允许自动混合训练。

|来源|原始四导采样率Hz，顺序Flow/SpO2/Thor/Abdo|显式domain|
|---|---|---|
|OSASUD|20 / 1 / 10 / 10|`adult_stroke_nasal_pressure_1s_labels`|
|Robin neonatal|200 / 2 / 50 / 50，按作者协议|`neonatal_nasal_pressure_author_clock`|
|Pediatric PSG|200 / 200（8例）或25（1例） / 200 / 200|`pediatric_thermal_signal_only`|
|RichSleep|200 / 200 / 200 / 200|`adult_unspecified_airflow_signal_only`|
|Apnea-ECG呼吸伴随|100 / 100 / 100 / 100|`adult_thermal_minute_label_source_signal_only`|

## 四通道窗口与标签

统一为float32 `[4,2560]`，32Hz、80秒上下文，目标中心 `[40,50)` 秒，步长10秒，首尾各去掉900秒。呼吸通道采用全记录polyphase重采样，原生坏样本影响的完整FIR支持范围均无效；SpO2使用原生零阶保持、百分数归一到[0,1]。呼吸通道的robust95统计只使用保留时间段中四导联合有效样本，调用规则与当前项目一致。全80秒必须有效才进入信号推理计划；标签不影响推理选窗。分数秒尾部明确裁掉，不填补伴随记录的缺失尾段。

OSASUD的专家标签是一秒区间 `[t,t+1)`，重复到32Hz只用于计算CURRENT中心连续5秒阳性规则，不能提高原始标注精度。[来源论文](https://doi.org/10.1038/s41597-022-01272-y)与[数据文件](https://springernature.figshare.com/articles/dataset/Main_dataset_file/19214289)分别作为协议与数据依据。

Robin的EDF头采样率与[作者读取代码](https://github.com/mackelab/neonatal_apnea_prediction/blob/main/src/neonatal_utils.py)采用值差10倍，本版显式采用作者采样率。TXT绝对时间减EDF记录起点得到相对时间，Decimal区间按半开区间投影到32Hz；这与作者代码的200Hz四舍五入/闭合端点实现不同，原生十进制起止仍保留于 [source_intervals](source_intervals)。只在ANALYSIS区间内接受监督；运动、伪迹、低质量和不足5秒的原生呼吸事件使相交目标unknown。短事件没有被删除，也没有被改成正常。没有套用成人10秒事件最短规则。[数据来源](https://zenodo.org/records/7711137)。

Pediatric血氧物理量×100由源montage确认。观察到的最大0.502秒SyncDelta不能当作已认证的总时钟误差上界；pediatric146缺失第二段也保留在原始核查记录。RichSleep提供[PSG及分期文件](https://data.mendeley.com/datasets/35dp3db8yj/1)，本次未取得呼吸事件真值且分期长度/起点问题未解决。[Apnea-ECG官方说明](https://physionet.org/content/apnea-ecg/1.0.0/)提供分钟标签和8条呼吸伴随，不能由分钟阳性臆造10秒事件起止。

本轮所有来源均没有准入的人工睡眠/TST参考。`manual_sleep_coverage()`明确拒绝调用；不能把监督窗口数、推理覆盖秒数或预测睡眠当作人工整夜TST/AHI分母。

## 下载、校验与直接读取

在仓库根目录运行。读取器依赖NumPy，重建与原生辅助读取另需 `dataset/requirements.txt` 中的依赖。Python应为3.11或更高版本。

```bash
git lfs install
git lfs pull --include="dataset/experiment_ready/remaining_v1/**"
python -m pip install -r dataset/requirements.txt
python dataset/experiment_ready/remaining_v1/verify.py
```

[payloads.jsonl](payloads.jsonl)记录229份相对数值信号、计划及标签表，共1,097,725,300字节；旧原生数据复用已有文件。仅下载LFS指针会导致校验失败。[admission.json](admission.json)绑定最终清单与证据SHA256，[READY_RECORDS.md](READY_RECORDS.md)列出90条四导候选的最终状态。

```python
from pathlib import Path
import sys
sys.path.insert(0, 'dataset')
from experiment_ready.remaining_v1.reader import RemainingWindowDataset

folder = Path('dataset/experiment_ready/remaining_v1')
ds = RemainingWindowDataset(
    folder / 'registry.jsonl', dataset_id='OSASUD',
    person_ids=['OSASUD:patient_1'], mode='supervised',
    domain='adult_stroke_nasal_pressure_1s_labels',
    reference='expert_native_1s_bins')
x, y = ds[0]  # float32 [4,2560], int64 scalar 0/1; unknown排除
meta = ds.metadata(0)
ds.close()

neo = RemainingWindowDataset(
    folder / 'registry.jsonl', dataset_id='neonatal_robin',
    person_ids=['neonatal_robin:robin001'], mode='supervised',
    domain='neonatal_nasal_pressure_author_clock',
    reference='native_intervals_excluding_sub5s_centers')
neo.close()

signal = RemainingWindowDataset(
    folder / 'inference_registry.jsonl', dataset_id='pediatric_psg9',
    person_ids=['pediatric_psg9:pediatric001'], mode='inference',
    domain='pediatric_thermal_signal_only')
x = signal[0]  # 推理不选标签reference
signal.close()
```

RichSleep和Apnea-ECG同样使用推理入口，domain见上表；人组ID以清单的 `person_group_id` 为准。每次显式传入已分配同一实验角色的人组，读取器不自动拆分、不把未验证的人组标识当作跨库独立身份。

## 原生辅助任务

[auxiliary_registry.jsonl](auxiliary_registry.jsonl)另列 **1,179条原生记录或片段**：70 ECG、17 MIT-BIH、1,009雷达片段、83 RR/血氧记录。其输出不是CURRENT四导输入；需要相应任务模型。辅助记录与上方四导记录有重叠，不相加为人数。

```bash
git lfs pull --include="dataset/raw/APNEA_ECG/**,dataset/raw/MITBIH_PSG/**,dataset/raw/APNIWAVE/**,dataset/raw/hugcdn2014_oxi/**"
python dataset/experiment_ready/remaining_v1/verify.py --include-native-auxiliary
```

```python
from experiment_ready.remaining_v1.auxiliary import NativeAuxiliaryReader
reader = NativeAuxiliaryReader()
ecg = reader.load('APNEA_ECG', 'a01')       # 原生100Hz ECG + minute_presence
psg = reader.load('MITBIH_PSG', 'slp01a')   # 原生通道 + stage5/epoch_event_tokens
radar = reader.load('APNIWAVE', 'segment_0000')  # [5,170]，17Hz，片段标签
oxi = reader.load('hugcdn2014_oxi', 'C1')   # RR/SpO2 cells，默认不返回标签
```

MIT保留原生标注采样点时间，不把首个0.004秒起点向下取整；R&K的3/4期仅在显式stage5输出中合为N3。30秒事件代码不转换为精确起止。slp02b四个头部校验和不符已再次重现，文件内容与既有下载哈希一致；本版拒绝默认读取该记录，不静默修复。

Apnea-ECG保留原竞赛learning/test角色以及保守泄漏分组。HuGCDN若显式传 `include_unaligned_labels=True`，仅返回供检查的未对齐原标签，仍禁止推断cell到分钟的配对。相邻滚动cell不可随机分到训练与测试。APNIWAVE不提供受试者ID，无法证明跨人泛化；其非商业/相同方式共享条件继续适用。两套GitHub来源保持HOLD，不发布其原件。

## 去重范围与实测

[去重报告](evidence/duplicate_report.json)对90条新四导候选之间、此前227条已审查记录，以及当前登记的MESA 1,874、MrOS第一访视2,738、第二访视930条，共5,542条信号进行了完整筛查。每条新记录从三个相隔的时间区段建立600秒模板；所有满足阈值的粗匹配峰均检查全部原生32Hz时延，无峰数截断或1Hz筛除。精确波形哈希及筛查均无新重复或未决候选，时移/增益/偏置阳性对照与负对照通过。

这只能排除本方法覆盖的重叠，不能证明任意短裁剪、非线性变换或同人不同夜独立。SHHS仅对52个新原EDF与已有8,020个原EDF哈希证据比较；**未完成SHHS全量波形筛查**，HDF/WFDB与EDF不同容器也不作文件哈希等价声明。

全来源复查重新计算622个下载文件SHA256，完整解码88条WFDB信号及标签、1,011雷达片段、249 MAT；90条候选四导由构建器重新解码。GitHub19条记录重新核对全部下载文件哈希并绑定此前完整QC，未声称再次解析了其全部信号。已确认APNIWAVE `0153=0327`、`0366=0606`，排除后两者；Apnea-ECG c05/c06为80秒偏移的同源ECG；MIT的a/b段与HST重复容器不作为独立人/夜。

[数学验证](evidence/actual_current_math_validation.json)逐记录比较全部归一化样本、225,123个输入窗口及96,114个已知监督目标；[CPU验证](evidence/actual_current_cpu_validation.json)使用项目实际84,082参数TimeBase，覆盖90条记录、180个推理探针与195个监督探针，并检查focal loss、域限制、HOLD拒绝及推理不读标签。随机初始化前向验证只证明数据接口可用，不证明准确率或域适应效果。[辅助验证](evidence/native_auxiliary_reader_validation.json)覆盖全部87条获准WFDB读取、雷达/血氧边界实例和拒绝规则。

重建代码为 [build_sources.py](build_sources.py)、[audit_inventory.py](audit_inventory.py)、[finalize.py](finalize.py)；需要完整采集工作区及本地受限去重证据。公开算术见 [dedup_algorithm.py](dedup_algorithm.py)。受保护队列的记录ID、路径和哈希明细仅保留于本地审计，公开报告提供汇总与证据摘要。来源署名和各自许可见 [ATTRIBUTION.md](../../ATTRIBUTION.md)，原件患者头不进入本批数值包。
