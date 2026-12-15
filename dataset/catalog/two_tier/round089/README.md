# 第 89 批 · 短段波形能否配对，以及缺口从哪里来

本批新增 1 组公开四通道读取测试材料。它只有 120 秒，同目录事件表没有与之重叠的标记。既有候选的复查确认了两种不同的信号损失机制。新增可做整夜事件监督的记录、既有记录修复和严格准入均为 0 夜。

## 17 个公开项目的文件检查

按设备和导出格式检索，检查了 17 个指定版本的完整文件树。相关性先看文件名和发布说明，只有候选文件做内容核验。[逐项结果及来源地址](discovery.json)

- [rsleep](../../../partially_compatible/RSLEEP_NOX_EXPORT_TESTS/README.md) 的鼻压、血氧、胸带和腹带均有实测变化。EDF 有 12 个连续 10 秒块，内嵌标注只有计时。三个事件表一共 333 行暂停或低通气，在整秒时间的舍入误差范围内仍然没有一行与波形重叠。年龄、评分者和同一人身份未知。仅保留为短段输入及独立标注格式测试。
- sleepr 和 CRAN 的同名文件与 rsleep 完全相同。12 件下载合为一个 EDF 和三份 CSV。在旧版 56 个来源清单及 LFS 总表的并集中，6,675 个哈希均不同于这四件。此处只去除文件内容完全相同的副本。[逐件入口](../../../partially_compatible/RSLEEP_NOX_EXPORT_TESTS/sources.json) · [读取和校验](../../../partially_compatible/RSLEEP_NOX_EXPORT_TESTS/read_example.py) · [历史文件比对](file_identity.json)
- [HMC 睡眠分期库](../../../partially_compatible/HMC/README.md) 的 NEMAR 版本指向已有 DOI，示例的 8 路无目标呼吸通道。其余软件、表格及示例项目未找到带人工事件起止的独立四路整夜原件。另复核了五个公开仓储检索结果，均能对应已有条目。

## 原先 573 个时移为何存在双方缺口

[第 88 批](../round088/README.md)按转换后的输入检查了五对记录。其中两对在波形同一时点出现双方均被屏蔽的情况，涉及 573 个不同时移。本批只复查这两对，不替换原始输入。

**意大利查询端。** 对照 30 个原采样率 HDF5 的清单哈希、大小和通道登记。另完整读取 patient_26 的去标识化 HDF5，与旧适配文件逐点核对。32,393 行的时钟每次前进一秒，事件表包含 9,376 个阻塞性暂停秒、2,693 个低通气秒和 20,324 个无事件秒。这些数字计秒，不计事件次数。20 Hz 鼻压和各 10 Hz 的两路努力带均无原生无效点，首尾两秒也是如此。转换器在滤波后固定屏蔽首尾各 64 个 32 Hz 采样点。血氧另有 4,109 个无效秒，不参与三路相似度检查。[原始数据来源](https://springernature.figshare.com/articles/dataset/Main_dataset_file/19214289) · [原转换规则](../../../experiment_ready/remaining_v1/build_sources.py) · [复算结果](native_osasud.json)

**荷兰参考端。** 从 PhysioNet 重新读取两份完整 EDF，核准整文件 SHA-256、四路原始整数序列散列、转换后的信号及掩码。对每对记录，取所有待查时移中与意大利末尾两秒相对的参考位置并集。下表只统计该并集内有损失的通道。量程端点按 EDF 标称数字上下限判定，不能单独据此判断传感器脱落。

| 文件与导联 | 原生频率 | 直接含端点的 32 Hz 位置 | 仅滤波邻域受影响 | 屏蔽位置 | 涉及时移 |
|---|---:|---:|---:|---:|---:|
| SN1_SleepStages 腹带 | 32 Hz | 21 | 0 | 21 | 211 |
| SN4_LimbMovements 鼻压 | 256 Hz | 94 | 155 | 249 | 362 |
| SN4_LimbMovements 胸带 | 32 Hz | 2 | 0 | 2 | 65 |
| SN4_LimbMovements 腹带 | 32 Hz | 167 | 0 | 167 | 337 |

SN4 三路的时移有重叠，合并后为 362 个。两对合计 211 + 362 = 573 个。两份参考来自睡眠分期和肢动任务，与另五夜呼吸评分任务分开。[PhysioNet](https://physionet.org/content/psg-ipa/1.0.0/) · [原转换规则](../../../experiment_ready/additional_v1/build_sources.py) · [逐通道实测结果](native_psgipa.json)

## 补充相似度检查

沿用原来的 600 秒比较窗口，保持荷兰参考端的无效样点未知。仅在额外的身份检查中取意大利原始实测序列的重采样输出，保留原转换器屏蔽前的数值。滤波在末尾涉及记录外的边界假定，分别以原来的零延拓、直线延拓和反射延拓计算，三者都能逐点复原已保留的所有呼吸输入。末尾的滤波输出没有写回训练文件。

对每个时移，用最后 64 个可能窗口的共同观测区间和并集，按[第 87 批的残差界](../round087/README.md)计算单路绝对相关系数的保守上界。两对共 1,890 个时移、120,960 种尾部起点及时移组合，没有达到 0.95 的上界。下表限定在原先共同缺测的 573 个时移。

| 对照 | 时移 | 原滤波边界 | 直线延拓 | 反射延拓 |
|---|---:|---:|---:|---:|
| patient_26 与 SN1_SleepStages | 211 | 0.421843 | 0.421845 | 0.421852 |
| patient_26 与 SN4_LimbMovements | 362 | 0.592907 | 0.592908 | 0.592907 |

这项结果只覆盖三种明确的滤波方式。按原训练掩码，双方同时有效的连续信号仍不足。两对继续保留原连续性未通过状态，不能证明受试者身份独立。训练主机本次连接被拒，实际训练输入的完整去重仍未完成。

## 复算

在本目录安装 NumPy、SciPy、h5py、pyedflib 和 requests，保留同仓库相邻批次及来源索引。两个脚本只写汇总，荷兰 EDF 在临时目录内读取，结束时自动清理。意大利脚本读取原采样率归档，无需载入作者的 pickle。

```sh
python native_osasud.py italy.json
python native_psgipa.py netherlands.json
python ../../../partially_compatible/RSLEEP_NOX_EXPORT_TESTS/read_example.py example.json
```

[批次汇总](SUMMARY.json) · [意大利程序](native_osasud.py) · [荷兰程序](native_psgipa.py) · [下载索引](../../cloud_archive/downloads/source_links.md)
