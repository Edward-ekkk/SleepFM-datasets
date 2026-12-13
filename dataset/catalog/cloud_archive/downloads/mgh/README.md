# MGH 官方原件逐夜下载

PhysioNet Challenge 2018 v1.0.0 的公开训练分区有 994 夜。每夜可分别下载原始波形、信号头和两种标注，共 3,976 件、143,964,006,337 字节。978 夜通过本项目的历史质量筛选。每页按原始记录编号排序。

- [tr03-0005 至 tr03-0940（100 夜）](nights-001-100.md)
- [tr03-0955 至 tr04-0631（100 夜）](nights-101-200.md)
- [tr04-0649 至 tr05-0596（100 夜）](nights-201-300.md)
- [tr05-0610 至 tr05-1570（100 夜）](nights-301-400.md)
- [tr05-1572 至 tr06-0812（100 夜）](nights-401-500.md)
- [tr06-0815 至 tr07-0752（100 夜）](nights-501-600.md)
- [tr07-0761 至 tr09-0568（100 夜）](nights-601-700.md)
- [tr09-0575 至 tr11-0516（100 夜）](nights-701-800.md)
- [tr11-0537 至 tr12-0619（100 夜）](nights-801-900.md)
- [tr12-0646 至 tr14-0291（94 夜）](nights-901-994.md)

批量下载可读取[逐夜 JSONL](official_downloads.jsonl)。每个文件都有 PhysioNet 和官方 S3 两个地址、字节数及 SHA-256。文件哈希已对齐发布方清单，尺寸来自 S3 公共对象清单。抽取 3 夜、4 种文件、两个端点，24 次匿名 HEAD 均返回了预期尺寸。[下载清单核验](verification.json) · [完整官方分区](https://physionet.org/content/challenge-2018/1.0.0/) · [官方哈希](https://physionet.org/files/challenge-2018/1.0.0/SHA256SUMS.txt)

例如，在 PowerShell 用 `Get-FileHash -Algorithm SHA256 -LiteralPath .\tr03-0005.mat` 核对下载文件。GitHub 内的 NPZ 与窗口表用于项目模型适配。[适配文件角色](../../../../partially_compatible/PHYSIONET_2018/PAYLOADS.json)
