# APSAA · event2000_apsaa_b001

本批 **25条原始记录**，58,647个有效四通道输入窗口、57,746个已知事件监督窗口；阴性/阳性分别44,028/13,718。窗口和改编版本不另计为sample。

## 原始信号、时间轴与标签

来源为[作者官方APSAA发布](https://zenodo.org/records/14096541)和[数据论文](https://doi.org/10.1186/s13636-025-00410-9)。完整3,927,427,834字节档案已通过官方MD5及全部290文件的ZIP CRC；逐记录CSV、数值向量和标注文件均另有SHA256。四通道为Flow_EG、SpO2_EG、Thorax_EG、Abdomen_EG，原生采样率依次50、3、50、50Hz；Flow是鼻压力。

这是成人Embletta Gold呼吸多导，具备当前模型要求的四通道，但不含完整PSG的EEG分期参考。与MESA、MrOS的传感器、采样率、事件评分和人群域须分开记录；本批没有可用的人工睡眠/TST或临床AHI参考。来源身份以作者文件夹编号分组，不等同于独立核实的人数。

采用作者已同步的CSV样本0与人工Start_Time，不重新寻找时移。事件起点只有1秒精度，持续时间保留原生小数；不虚构亚秒起点。原始同步前的绝对时钟未提供。三路呼吸按完整滤波支持重采样，SpO2以原生百分比零阶保持；非有限值、无效血氧和滤波影响区间排除。源CSV未提供ADC饱和界限或设备ChannelFail标签，不能声称已验证这些未提供的信息。

本批25条原始记录的呼吸事件均处于共同信号时间轴内。其余7条末端边界记录使用独立批次核查，不在本批重复计数。

使用冻结实际TimeBase CURRENT：32Hz、float32 `[4,2560]`、80秒上下文、中心40–50秒、10秒步长，两端固定裁去900秒；呼吸使用robust95归一化，SpO2除以100。原生人工呼吸暂停/低通气为参考；中心10秒内连续5秒事件才为阳性。No Effort、短于5秒呼吸事件及不确定参考区间是unknown，读取器不将其送入监督损失。打鼾和血氧下降不自动替代呼吸事件标签。

## 验收与去重

所有原始重采样信号和标签掩码已独立重算；全部归一化样本、窗口起点和目标与冻结CURRENT比较一致。最终私有缓存读取器检查全部输入及监督窗口，并运行84,082参数模型的CPU前向和有限损失检查；未训练或加载权重。

已比较5,542条MESA/MrOS基线及1,598条公开记录/候选。三段600秒、多特征、全部候选峰的原生32Hz扫描和时移/反相/增益/偏置正对照通过，本批无待解决重复候选。完整SHHS波形未纳入；此筛查不证明任意短裁剪、非线性时间变形或不同夜同人不存在。见 `duplicate_review.json`。

## 缓存重建与读取

作者允许学术非商业研究，并限制第三方再分发；按该较窄条款执行。GitHub只发布清单、审查证据和读取/重建代码，原始和转换信号保留在私有缓存。以下重建流程已从官方原包在独立目录完整执行；本批全部75个信号、窗口计划、原始区间文件的SHA256与验收缓存一致。

实际通过验证的版本见 [tested_environment.json](tested_environment.json)。

准备官方 `APSAA.zip`，使用验证所用的Python环境及NumPy、SciPy、h5py、pyedflib、PyTorch依赖，在仓库根目录执行：

```sh
python dataset/experiment_ready/event2000_apsaa_b001/rebuild.py --archive /private/APSAA.zip --cache /private/event2000_apsaa_b001_cache
```

`/private/...`替换为本机仓库外的目录。重建不会下载或执行第三方模型代码；只运行本批附带、哈希绑定的冻结适配和CURRENT校验代码。需要新缓存目录；已有文件不会被无声覆盖。原始包与任一结果哈希不符时停止。

```python
import importlib.util, json
from pathlib import Path
root = Path("dataset").resolve()
batch = root / "experiment_ready/event2000_apsaa_b001"
spec = importlib.util.spec_from_file_location("apsaa_reader", batch / "reader.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
r = json.loads((batch / "registry.jsonl").read_text().splitlines()[0])
ds = module.Event2000WindowDataset(
    batch / "registry.jsonl", dataset_id="APSAA",
    person_ids=[r["person_group_id"]], mode="supervised",
    domain=r["required_domain"], reference=r["references"][0]["reference"],
    dataset_root=root, payload_root=Path("/private/event2000_apsaa_b001_cache"),
)
x, y = ds[0]  # float32[4,2560]与int64 0/1
ds.close()
```

不同域和参考须显式选择，训练划分须按来源人物组固定；没有自动分配或修改现有训练集。`publication_verification.json`与总索引记录正式发布验收状态。
