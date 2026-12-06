# 广泛收集恢复批次 001 · 2026-12-06

本轮实际下载并检查了 4 个既有来源，新增完全符合训练要求的原始夜为 **0**。其中 3 个此前因缺通道/标签而排除的来源按新目标恢复为部分用途；BIDMC 从线索提升为已取得原件。它们不是 4 个新发现的独立队列。

| 来源 | 本轮取得的单位 | 当前结果 | 可继续做什么 |
|---|---|---|---|
| [BIDMC](../../../partially_compatible/DC-6ec1703b13bd/README.md) | 53 段 8 分钟 ICU 记录，318 文件 | 原生波形校验通过；4 条呼吸点序列异常，1 条无有效 SpO2；没有 apnea/hypopnea 真值 | PPG/呼吸辅助任务与质量研究 |
| [BOAS](../../../partially_compatible/BOAS/README.md) | 3 整夜，15 文件 | 2 夜原生四路可读；1 夜血氧无效；人工标签仅分期 | 鼻压/热敏信号与断开条件研究 |
| [SIM_APNOEA](../../../partially_compatible/SIM_APNOEA/README.md) | 3 短试验，6 配对文件 | 无完整四路和睡眠事件真值；压力 CSV 时钟异常 | 保留诊断，停止扩量等待时钟依据 |
| [CPAP_CIRCUM](../../../partially_compatible/CPAP_CIRCUMFERENCE30/README.md) | 3 短试验，3 文件 | 缺 SpO2/事件真值，时钟异常 | 保留不同传感器诊断，停止扩量 |

上述 342 个主要文件共 733,304,666 字节，已重新计算 SHA256。附加许可、清单及 CSV 交叉检查文件在下载清单中单独列出；文件数、片段、试验和整夜不相加为“sample”。本轮没有模型训练/推理，没有旧 1,475 条池内修复，也没有新增事件监督窗口。

另外复核 3 个非 GitHub 发布入口：[官方清单和结果](non_github_source_manifest_search.json)。Mobile Sleep Lab 保留分期用途；Sleep Analysis 是既有队列衍生标记；LPSGM 的 ZIP 本体检查为软件发布。后两者不计独立原始数据，也不反复重下未改变的载荷。

## 去重和验证边界

BIDMC 53 段内未发现全通道定标波形精确重复；其 MIMIC-II 母队列不能重复计。BOAS 三夜作者 pid 不同，同夜鼻压/热敏及同步头带不计新增夜。所有新记录都没有取得“与完整训练集无重复”的证书，不能晋升完整类。

读取检查包括：53 条 WFDB 原生校验码、BOAS 有效四路的独立 MNE 对照、损坏数据拒绝、无效血氧拒绝/缺失保留、6 个异常时间 CSV 默认拒绝。见 [验证结果](READER_VERIFICATION.json) 和 [机器汇总](SUMMARY.json)。波形文件没有在公共 Git 仓库重复打包；本地缓存保留原件，用户可从公开官方地址重建。

## 复现

```bash
python dataset/scripts/download_partial_manifest.py --source BIDMC
python dataset/scripts/download_partial_manifest.py --source BOAS
python dataset/scripts/download_partial_manifest.py --source SIM_APNOEA
python dataset/scripts/download_partial_manifest.py --source CPAP_CIRCUM
python dataset/scripts/verify_partial_round001.py
```

读取与验证依赖 Python 和 NumPy；重新运行独立 MNE 对照的采集脚本还需 MNE。下载器以 [固定清单](DOWNLOAD_MANIFEST.json) 的大小和 SHA256 拒绝变动文件，不伪造缺失通道、时钟或事件。

[下一批持久化队列](../WORKLIST.json) · [完全符合](../../../fully_compatible/README.md) · [部分符合总目录](../../../partially_compatible/README.md)。
