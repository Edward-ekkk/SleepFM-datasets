# 同夜双气流、雷达和腕式设备的公开数据边界

巴西研究在同夜记录了鼻压、热电偶、血氧和两条努力带，目前没有免申请原件。日本研究的两个队列使用同类腕式设备，但只有 234 人的医院组有人工呼吸事件。韩国雷达研究提供可下载的人工评分及腹部努力信号，公开 PSG 参考结构缺少气流、胸带和血氧。本批严格新增 0 夜。

| 新登记来源 | 来源说明 |
|---|---|
| [巴西圣保罗大学里贝朗普雷图双气流 PSG](../../../partially_compatible/USP_RIBEIRAO_PRETO_DUAL_FLOW/README.md) | 确认同夜鼻压、口鼻热电偶、独立胸腹带、指氧；研究报告原始数据由作者提供。 |
| [日本虎之门医院 PSG 与腕式设备队列](../../../partially_compatible/TORANOMON_PSG_WEARABLE_HOSPITAL/README.md) | 有 234 人各一夜，技师人工标注呼吸事件；原始 PSG 需作者和机构批准。 |
| [日本实验室志愿者 PSG 与腕式设备队列](../../../partially_compatible/JAPAN_VOLUNTEER_PSG_WEARABLE_318/README.md) | 318 夜有人工分期和觉醒评分，作者明确这组没有评分呼吸事件；原件获取受限。 |

**韩国数据有一份完整的公开原件可以直接下载。** ScienceDB V1 有 60 个 MAT，作者的 Figshare V1 镜像实际列出 34 个。34 个文件都与主站文件名、大小及作者 MD5 相符。两站的清单和 1 份完整样例已核对。样例保留了原始文件名和字节，大小 422,657,743 字节，已从 GitHub 无登录整件回读核验 SHA-256。两站清单的匹配属于文件层面的去重。 [数据集 README](../../../partially_compatible/RADAR_PSG60/README.md) · [60 个录制文件的入口](radar_downloads.json) · [GitHub 原件](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/psg-radar-reference-20261214/PolysomnographyDataset_912_d230426.mat) · [回执](release.json)

原件首个 MATLAB 结构中，腹带、分期、简化呼吸标签与补偿后的时钟长度相同，共 182,900 个点。读取代码支持本地原始 MAT 或作者官方下载地址，仅需读取包含该完整结构的前缀即可取得字段和标签分布。它保留了研究的简化标签，未将雷达或呼吸率填作模型输入。 [样例字段与时间轴](reference_schema.json) · [先读公开文件目录和版本](radar_downloads.json)

```sh
python read_radar_reference.py https://ndownloader.figshare.com/files/62900329
```

4,003 张来源卡中有 116 项已取得原件或适配材料。1,108 个历史质量候选仍需逐项满足终审要求，当前正式计数为 0/2,000。[临床来源原文及核验范围](clinical_sources.json)
